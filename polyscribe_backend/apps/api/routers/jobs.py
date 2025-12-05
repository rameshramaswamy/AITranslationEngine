import uuid
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Depends, Header, status
from fastapi_limiter.depends import RateLimiter
from polyscribe_backend.libs.storage.s3_client import StorageClient
from polyscribe_backend.libs.queue.broadcaster import ProgressBroadcaster
from polyscribe_backend.apps.worker.tasks import process_translation_job
from polyscribe_backend.config.settings import settings
from polyscribe_persistence.services.job_service import JobService
from polyscribe_persistence.db.session import get_db
from sqlalchemy.orm import Session
from polyscribe_infra.security.auth_handler import get_current_user


router = APIRouter()
storage = StorageClient()
logger = logging.getLogger("api_jobs")

# --- SECURITY DEPENDENCY ---
async def verify_api_key(x_api_key: str = Header(...)):
    """Validates the API Key present in the header."""
    if x_api_key != settings.API_AUTH_TOKEN.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )

# --- ENDPOINTS ---

@router.post(
    "/upload-url", 
    dependencies=[Depends(get_current_user), Depends(RateLimiter(times=10, seconds=60))]
)
async def generate_upload_url(filename: str, file_type: str, user: dict = Depends(get_current_user)):
    """
    [OPTIMIZATION] Generates a Presigned S3 URL.
    Allows the frontend to upload large files directly to S3/MinIO, 
    bypassing the API server's bandwidth limits.
    """
    job_id = str(uuid.uuid4())
    
    # Sanitize extension
    ext = filename.split(".")[-1] if "." in filename else "bin"
    s3_key = f"inputs/{user['external_id']}/{job_id}.{ext}"
    
    # Generate the signed URL and form fields
    presigned_data = storage.generate_presigned_upload(s3_key)
    
    if not presigned_data:
        raise HTTPException(status_code=500, detail="Could not generate secure upload URL")

    return {
        "job_id": job_id,
        "s3_key": s3_key,
        "upload_url": presigned_data["url"],
        "fields": presigned_data["fields"],
        "message": "Upload file to 'upload_url' using 'fields', then call /start/{job_id}"
    }

@router.post(
    "/start/{job_id}", 
    dependencies=[Depends(verify_api_key)]
)
async def start_processing(
    job_id: str, 
    s3_key: str, 
    source_lang: str = "English", 
    target_lang: str = "Spanish"
):
    """
    Triggers the background worker AFTER the client has successfully 
    uploaded the file to S3 via the Presigned URL.
    """
    # Enqueue task to Celery
    task = process_translation_job.apply_async(
        args=[job_id, s3_key, source_lang, target_lang],
        queue=settings.TASK_QUEUE_NAME,
        task_id=job_id
    )
    
    return {
        "job_id": job_id, 
        "task_id": task.id,
        "status": "QUEUED",
        "ws_url": f"/api/v1/jobs/{job_id}/ws"
    }

@router.websocket("/{job_id}/ws")
async def job_progress_websocket(websocket: WebSocket, job_id: str):
    """
    [OPTIMIZATION] Real-time WebSocket.
    Streams progress updates (Redis Pub/Sub) to the client.
    """
    await websocket.accept()
    broadcaster = ProgressBroadcaster(sync_mode=False)
    
    try:
        # Subscribe to Redis channel for this specific job
        async for message in broadcaster.subscribe(job_id):
            await websocket.send_text(message)
            
    except WebSocketDisconnect:
        logger.info(f"Client disconnected from WS for job {job_id}")
    except Exception as e:
        logger.error(f"WebSocket Error: {e}")
        await websocket.close()

@router.post(
    "/start/{job_id}", 
    dependencies=[Depends(verify_api_key)]
)
async def start_processing(
    job_id: str, 
    s3_key: str, 
    source_lang: str = "English", 
    target_lang: str = "Spanish",
    db: Session = Depends(get_db) # Inject DB Session
):
    """
    1. Creates Job Record in SQL.
    2. Triggers Background Worker.
    """
    
    # 1. Persist to DB
    service = JobService(db)
    try:
        service.create_job(job_id, s3_key, source_lang, target_lang)
    except Exception as e:
        logger.error(f"DB Error: {e}")
        raise HTTPException(status_code=500, detail="Database write failed")

    # 2. Enqueue Task
    task = process_translation_job.apply_async(
        args=[job_id, s3_key, source_lang, target_lang],
        queue=settings.TASK_QUEUE_NAME,
        task_id=job_id
    )
    
    return {
        "job_id": job_id, 
        "status": "QUEUED",
        "db_record": "Created"
    }