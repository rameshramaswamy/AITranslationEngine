class PolyScribeError(Exception):
    """Base exception for the application."""
    pass

class DocumentLoadError(PolyScribeError):
    """Failed to load or parse the input document."""
    pass

class AgentExecutionError(PolyScribeError):
    """CrewAI failed to execute or returned malformed data."""
    pass

class QualityThresholdError(PolyScribeError):
    """Translation quality below acceptable limits after retries."""
    pass