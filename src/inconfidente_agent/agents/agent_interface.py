from abc import ABC

from langgraph.graph import StateGraph, START, END

from langchain.agents.structured_output import ToolStrategy
from langchain.chat_models import init_chat_model

from inconfidente_agent.state import State
from inconfidente_agent.response_parsers import (
    QueryResponseParser,
    ClassificationResponseParser
)

class AgentInterface(ABC):

    def __init__(self, model: str = "qwen3:14b", temperature: float = 0.1, num_predict: int = 2048, num_ctx: int = 4096):
        self.llm = self._build_llm(model, temperature, num_predict, num_ctx)
        self.llm_structured = self.llm.with_structured_output(QueryResponse)
        self.graph = self._build_graph().compile()
        self.state: State = State()

    def _build_llm(self, model: str, temperature: float, num_predict: int, num_ctx: int):
        return init_chat_model(
            model_provider="ollama",
            model=model,
            temperature=temperature,
            num_predict=num_predict,
            num_ctx=num_ctx,
        )

    def _build_graph(self) -> StateGraph:

        pass

        graph_builder = StateGraph(State)

        graph_builder.add_node("run_core", self.run_core)
        graph_builder.add_node("execute_planning", self.execute_planning)
        graph_builder.add_edge(START, "run_core")
        graph_builder.add_edge("run_core", "execute_planning")
        graph_builder.add_edge("execute_planning", END)

        return graph_builder

    def print_graph(self, file_path: str):
        try:
            self.graph.get_graph().print_ascii()
        except Exception as e:
            print(f"Failed to print graph: {e}")

    def run_workflow(self, user_input: str) -> dict:
        stream = self.graph.stream(
            {"messages": [{"role": "user", "content": user_input}]}
        )
        for event in stream:
            for value in event.values():
                print(value)
                # pass

        return self.state
