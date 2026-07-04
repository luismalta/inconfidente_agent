from pydantic import BaseModel, Field


class ClassificationResponseParser(BaseModel):
    """
    Represents the classification of a SQL query.
    """
    label: str = Field(..., description="The classification label of the SQL query")


class ClassificationResponseParserCoT(BaseModel):
    """
    Variante com raciocínio, usada SÓ na captura de traços do professor.
    """
    reasoning: str = Field(..., description="Why the question is EASY, NON-NESTED or NESTED")
    label: str = Field(..., description="The classification label of the SQL query")