from pydantic import BaseModel, Field

class TranslationOutput(BaseModel):
    """The standardized output for the translation workflow."""
    final_text: str = Field(..., description="The fully translated, edited, and polished text content.")
    quality_score: int = Field(..., description="A score from 0-100 rating the quality.")
    critical_errors: list[str] = Field(default=[], description="List of specific critical errors found, if any.")
    suggested_improvements: str = Field(default="", description="Brief feedback on how to improve.")