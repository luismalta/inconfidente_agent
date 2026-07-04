from pydantic import BaseModel, Field


class QueryResponseParser(BaseModel):
    """
    Represents a SQL query response from the agent.
    """
    sql_query: str = Field(..., description="Only the SQL query generated to retrieve the requested data")


class QueryResponseParserCoT(BaseModel):
    """
    Variante com raciocínio explícito, usada SÓ na captura de traços do
    professor (destilação). O campo ``reasoning`` vem antes de ``sql_query``
    para o modelo raciocinar antes de emitir o SQL. Não é usado em produção.
    """
    reasoning: str = Field(..., description="Step-by-step reasoning to build the SQL, before the query")
    sql_query: str = Field(..., description="Only the SQL query generated to retrieve the requested data")