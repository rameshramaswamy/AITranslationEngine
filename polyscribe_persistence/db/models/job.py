import datetime
from sqlalchemy import Column, DateTime, String, Integer, ForeignKey, Text, JSON, Enum as SAEnum
from sqlalchemy.orm import relationship
import enum
from polyscribe_persistence.db.base import Base, TimestampMixin

class JobStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class TranslationJob(Base, TimestampMixin):
    __tablename__ = "jobs"

    id = Column(String, primary_key=True) # UUID from Phase 2
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Metadata
    source_lang = Column(String, nullable=False)
    target_lang = Column(String, nullable=False)
    file_name = Column(String)
    
    # Storage Paths
    s3_input_key = Column(String)
    s3_output_key = Column(String)
    
    # State Management (Phase 3 Persistence)
    status = Column(SAEnum(JobStatus), default=JobStatus.QUEUED)
    progress_percent = Column(Integer, default=0)
    
    # Checkpoint Data (JSON)
    # Stores: {"completed_chunks": 5, "last_context": "..."}
    checkpoint_state = Column(JSON, default={})
    
    # Cost Tracking
    cost_usd = Column(Integer, default=0) # Stored in cents (e.g., 100 = $1.00)
    
    user = relationship("User", backref="jobs")
    last_heartbeat = Column(DateTime, default=datetime.utcnow) 