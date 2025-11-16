from typing import Annotated
from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain.chat_models import init_chat_model

import inconfidente_agent.agents.prompts as prompts

class QueryResponse(BaseModel):
    """
    Represents a football player with their details.
    """
    sql_query: str = Field(..., description="The SQL query to retrieve the player's information")


class State(TypedDict):
    messages: Annotated[list, add_messages]
    schemas_info: any
    query: str
    result: any


class AgentInterface(ABC):
    def __init__(self, model: str = "qwen3:14b", temperature: float = 0.1):
        self.llm = self._build_llm(model, temperature)
        self.llm_structured = self.llm.with_structured_output(QueryResponse)
        self.graph = self._build_graph()

    def _build_llm(self, model: str, temperature: float):
        return init_chat_model(
            model_provider="ollama", model=model, temperature=temperature)

    def _build_graph(self) -> StateGraph:

        graph_builder = StateGraph(State)

        graph_builder.add_node("run_core", self.run_core)
        graph_builder.add_node("execute_planning", self.execute_planning)
        graph_builder.add_edge(START, "run_core")
        graph_builder.add_edge("run_core", "execute_planning")
        graph_builder.add_edge("execute_planning", END)

        return graph_builder.compile()
    
    @abstractmethod
    def _run_core(self, llm: any, state: State):
        return NotImplementedError

    def execute_planning(self, state: State):
        response = self.llm.invoke(
            prompts.execute_planning_prompt_template.invoke(
                {"input": state["messages"]}
            )
        )
        state["messages"] = [response]
        return state
    

    def print_graph(self, file_path: str):
        try:
            self.graph.get_graph().print_ascii()
        except Exception as e:
            print(f"Failed to print graph: {e}")

    def run_core(self, state: State):

        llm = self.llm

        if state.get("structured_response", None):
            llm = self.llm_structured

        response = self._run_core(llm, state)

        if state.get("structured_response", None):
            return response

        state["messages"] = [response]
        return state

    def run_workflow(self, user_input: str) -> dict:
        metadata = {
            "query": None,
            "result": None,
        }
        stream = self.graph.stream(
            {"messages": [{"role": "user", "content": user_input}]}
        )
        for event in stream:
            for value in event.values():
                metadata["query"] = value.get("query", "")
                metadata["result"] = value.get("result", None)

        return metadata
