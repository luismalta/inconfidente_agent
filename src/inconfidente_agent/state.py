from typing import Annotated
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


class State(TypedDict):
    question: str
    messages: Annotated[list, add_messages]
    schemas_info: any
    query: str
    result: any
    error: bool
    error_message: str
    correction_attempts: int
    schema_linking_output: str
    question_category: str