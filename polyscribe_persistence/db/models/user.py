from sqlalchemy import Column, String, Integer, Boolean
from polyscribe_persistence.db.base import Base, TimestampMixin

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    api_key_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    organization_id = Column(String, index=True) # For enterprise multi-tenancy
    
    # Quota Management
    monthly_token_limit = Column(Integer, default=1_000_000)
    current_token_usage = Column(Integer, default=0)