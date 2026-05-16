from pydantic import BaseModel, Field


class QueryResponseParser(BaseModel):
    """
    Represents a SQL query response from the agent.
    """
    sql_query: str = Field(..., description="Only the SQL query generated to retrieve the requested data")