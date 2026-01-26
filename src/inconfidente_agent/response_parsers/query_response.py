from pydantic import BaseModel, Field


class QueryResponse(BaseModel):
    """
    Represents a football player with their details.
    """
    sql_query: str = Field(..., description="The SQL query to retrieve the user information")