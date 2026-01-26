from pydantic import BaseModel, Field


class ClassificationResponse(BaseModel):
    """
    Represents the classification of a SQL query.
    """
    label: str = Field(..., description="The classification label of the SQL query")