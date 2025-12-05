from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from polyscribe_persistence.db.models.job import TranslationJob, JobStatus
from polyscribe_persistence.db.session import SessionLocal
from polyscribe_persistence.vector.store import VectorMemory
import logging

logger = logging.getLogger(__name__)

class JobService:
    def __init__(self, db: Session = None):
        self.db = db if db else SessionLocal()
        self._local_session = False if db else True
        self.vector_store = VectorMemory()

    def __del__(self):
        if self._local_session:
            self.db.close()

    def create_job(self, job_id: str, s3_key: str, source: str, target: str) -> TranslationJob:
        job = TranslationJob(
            id=job_id,
            source_lang=source,
            target_lang=target,
            s3_input_key=s3_key,
            status=JobStatus.QUEUED,
            created_at=datetime.utcnow()
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        logger.info(f"Job {job_id} created in DB.")
        return job

    def start_job(self, job_id: str):
        job = self.db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
        if job:
            job.status = JobStatus.PROCESSING
            job.updated_at = datetime.utcnow()
            self.db.commit()

    def update_progress(self, job_id: str, percent: int, checkpoint_data: dict = None):
        """Updates percentage and saves 'Resume State' (checkpoint)."""
        job = self.db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
        if job:
            job.progress_percent = percent
            if checkpoint_data:
                job.checkpoint_state = checkpoint_data
            job.updated_at = datetime.utcnow()
            self.db.commit()

    def complete_job(self, job_id: str, s3_output_key: str):
        try:
            job = self.db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
            if job:
                job.status = JobStatus.COMPLETED
                job.progress_percent = 100
                job.s3_output_key = s3_output_key
                job.updated_at = datetime.utcnow()
                self.db.commit()
                
                # Enterprise Policy: Decide whether to keep vector memory for future books in series
                # or delete it to save space. We keep it for now.
        except SQLAlchemyError:
            self.db.rollback()

    def fail_job(self, job_id: str, error_msg: str):
        """Marks job as failed and performs cleanup."""
        try:
            job = self.db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
            if job:
                job.status = JobStatus.FAILED
                job.checkpoint_state = {"error": error_msg}
                job.updated_at = datetime.utcnow()
                self.db.commit()
                logger.error(f"Job {job_id} marked FAILED.")
                
                # Cleanup potential vector garbage if it failed early
                # self.vector_store.delete_job_memory(job_id) # Optional policy
        except SQLAlchemyError:
            self.db.rollback()

    def heartbeat(self, job_id: str):
        """[OPTIMIZATION] Worker calls this every minute."""
        job = self.db.query(TranslationJob).filter(TranslationJob.id == job_id).first()
        if job:
            job.last_heartbeat = datetime.utcnow()
            self.db.commit()

    def cleanup_zombies(self, timeout_minutes: int = 15):
        """
        [OPTIMIZATION] Finds jobs stuck in PROCESSING for too long and marks them FAILED.
        This prevents the system from thinking it's busy when it's actually crashed.
        """
        cutoff = datetime.utcnow() - timedelta(minutes=timeout_minutes)
        
        zombies = self.db.query(TranslationJob).filter(
            TranslationJob.status == JobStatus.PROCESSING,
            TranslationJob.last_heartbeat < cutoff
        ).all()
        
        for job in zombies:
            job.status = JobStatus.FAILED
            job.checkpoint_state = {"error": "Detected Zombie Job (Worker Crash)"}
            logger.error(f"Reaped Zombie Job: {job.id}")
        
        if zombies:
            self.db.commit()

    def deduct_credits(self, user_id: int, estimated_cost: int) -> bool:
        """
        [OPTIMIZATION] atomic deduction of credits using SELECT FOR UPDATE.
        Prevents race conditions if user starts 5 jobs at once.
        """
        try:
            # 1. Lock the user row
            user = self.db.query(User).filter(User.id == user_id).with_for_update().first()
            
            if not user:
                return False

            # 2. Check logic
            if user.current_token_usage + estimated_cost > user.monthly_token_limit:
                logger.warning(f"User {user_id} exceeded quota.")
                return False
            
            # 3. Update
            user.current_token_usage += estimated_cost
            self.db.commit()
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Billing Error: {e}")
            return False