from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from polyscribe_persistence.db.session import get_db
from polyscribe_persistence.db.models.job import TranslationJob
from polyscribe_persistence.services.job_service import JobService
from polyscribe_backend.libs.queue.broadcaster import ProgressBroadcaster
from polyscribe_infra.security.auth_handler import get_current_user

router = APIRouter()

class ChunkUpdate(BaseModel):
    chunk_index: int
    new_text: str

@router.get("/jobs/{job_id}/chunks")
async def get_job_chunks(job_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Retrieves the list of translated chunks for a job.
    In Phase 3, we stored checkpoint_state JSON which contains 'completed_chunks'.
    """
    job = db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Assuming user access control check here
    
    state = job.checkpoint_state or {}
    chunks = state.get("completed_chunks", [])
    
    # Return formatted for UI
    return {
        "job_id": job_id,
        "total_chunks": len(chunks),
        "chunks": [{"index": i, "text": text} for i, text in enumerate(chunks)]
    }

@router.put("/jobs/{job_id}/chunks/{chunk_index}")
async def update_chunk(
    job_id: str, 
    chunk_index: int, 
    update: ChunkUpdate, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Human-in-the-Loop: User manually fixes a bad translation.
    """
    job = db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # 1. Update State
    state = dict(job.checkpoint_state) # Copy
    chunks = state.get("completed_chunks", [])
    
    if chunk_index >= len(chunks):
        raise HTTPException(status_code=400, detail="Chunk index out of range")
        
    chunks[chunk_index] = update.new_text
    state["completed_chunks"] = chunks
    
    # 2. Persist
    job.checkpoint_state = state
    db.commit()
    
    # 3. Broadcast Update (So other viewers see it)
    ProgressBroadcaster(sync_mode=False).publish_progress(
        job_id, 
        job.progress_percent, 
        f"Chunk {chunk_index + 1} manually updated by user."
    )
    
    return {"status": "updated"}