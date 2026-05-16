from pydantic import BaseModel, Field


class ClassificationResponseParser(BaseModel):
    """
    Represents the classification of a SQL query.
    """
    label: str = Field(..., description="The classification label of the SQL query")