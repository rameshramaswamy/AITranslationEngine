import os
from langsmith import Client
from langsmith.run_helpers import traceable
from polyscribe_backend.config.settings import settings
import logging

logger = logging.getLogger(__name__)

class ObservabilityService:
    def __init__(self):
        # LangSmith requires ENV variables: LANGCHAIN_TRACING_V2=true, LANGCHAIN_API_KEY=...
        self.enabled = os.getenv("LANGCHAIN_TRACING_V2") == "true"
        if self.enabled:
            self.client = Client()
            logger.info("Observability (LangSmith) Enabled.")
        else:
            self.client = None
            logger.info("Observability Disabled.")

    def get_job_trace_url(self, job_id: str) -> str:
        """
        Returns a link to the LangSmith trace for a specific Job ID.
        Useful for the Admin Dashboard.
        """
        if not self.enabled:
            return "#"
        
        # In LangSmith, we can filter runs by metadata
        # URL format depends on project ID, this is a generic generator
        project_name = os.getenv("LANGCHAIN_PROJECT", "default")
        return f"https://smith.langchain.com/o/me/projects/p/{project_name}?filter=eq(metadata.job_id, {job_id})"

# Global Instance
monitor = ObservabilityService()

# Decorator to wrap Engine methods
def instrument_agent(func):
    if os.getenv("LANGCHAIN_TRACING_V2") == "true":
        return traceable(run_type="chain")(func)
    return func