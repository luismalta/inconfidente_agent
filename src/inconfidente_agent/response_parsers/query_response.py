from pydantic import BaseModel, Field


class QueryResponse(BaseModel):
    """
    Represents a SQL query response from the agent.
    """
    sql_query: str = Field(..., description="The SQL query to retrieve the requested data")