import os
from celery.utils.log import get_task_logger
from polyscribe_backend.libs.queue.celery_app import celery_app
from polyscribe_backend.libs.storage.s3_client import StorageClient
from polyscribe_backend.libs.queue.broadcaster import ProgressBroadcaster

# PHASE 1 ENGINE
from polyscribe_engine.workflow.pipeline import TranslationPipeline

# PHASE 3 PERSISTENCE
from polyscribe_persistence.services.job_service import JobService
from polyscribe_persistence.rag.glossary_manager import GlossaryManager

logger = get_task_logger(__name__)
_pipeline_cache = {}

def get_cached_pipeline(source: str, target: str) -> TranslationPipeline:
    key = f"{source}-{target}"
    if key not in _pipeline_cache:
        _pipeline_cache[key] = TranslationPipeline(source_lang=source, target_lang=target)
    return _pipeline_cache[key]

@celery_app.task(bind=True, name="process_translation_job", max_retries=3)
def process_translation_job(self, job_id: str, s3_key: str, source_lang: str, target_lang: str):
    
    # Initialize Services
    broadcaster = ProgressBroadcaster(sync_mode=True)
    storage = StorageClient()
    job_service = JobService() # Creates its own DB session
    glossary_manager = GlossaryManager()

    logger.info(f"[{job_id}] Processing Started.")
    
    # Update DB: Processing
    job_service.start_job(job_id)
    broadcaster.publish_progress(job_id, 1, "Job Started...")

    local_input = f"/tmp/{job_id}_input.pdf" # simplification
    local_output = f"/tmp/{job_id}_out.txt"

    try:
        # 1. Download
        storage.download_file(s3_key, local_input)
        
        # 2. GLOSSARY EXTRACTION (The "Pre-read")
        broadcaster.publish_progress(job_id, 5, "Scanning document for Glossary terms...")
        
        # We need text for extraction. Let's load it quickly via the engine's loader
        # (Assuming pipeline has a helper or we instantiate loader directly)
        from polyscribe_engine.document.loader import DocumentLoader
        raw_text = DocumentLoader().load(local_input)
        
        # Run Extraction Agent -> Vector DB
        glossary_manager.extract_and_store(job_id, raw_text)
        broadcaster.publish_progress(job_id, 10, "Glossary built. Starting translation...")

        # 3. DEFINE CALLBACKS
        
        # A. Progress Callback (Updates Redis + SQL)
        def on_progress(percent: int, message: str):
            broadcaster.publish_progress(job_id, percent, message)
            # Only update SQL every 10% to save DB writes
            if percent % 10 == 0:
                job_service.update_progress(job_id, percent)

        # B. RAG Context Retriever (Called for every chunk)
        def on_retrieve_context(chunk_text: str) -> str:
            # Search Vector DB for terms relevant to this specific paragraph
            return glossary_manager.get_relevant_context(job_id, chunk_text)

        # 4. EXECUTE PIPELINE
        pipeline = get_cached_pipeline(source_lang, target_lang)
        
        result_text = pipeline.run(
            local_input, 
            progress_callback=on_progress,
            context_retriever=on_retrieve_context # <--- RAG Injection
        )

        # 5. UPLOAD & FINISH
        with open(local_output, "w", encoding="utf-8") as f:
            f.write(result_text)

        output_key = f"outputs/{job_id}_translated.txt"
        storage.upload_file(open(local_output, "rb"), output_key)
        
        job_service.complete_job(job_id, output_key)
        broadcaster.publish_progress(job_id, 100, "COMPLETED")
        
        return {"status": "COMPLETED", "job_id": job_id}

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[{job_id}] Failed: {error_msg}")
        job_service.fail_job(job_id, error_msg)
        broadcaster.publish_progress(job_id, -1, f"Error: {error_msg}")
        raise self.retry(exc=e)