from abc import ABC

from langgraph.graph import StateGraph, START, END

from langchain.agents.structured_output import ToolStrategy
from langchain.chat_models import init_chat_model
from langchain_ollama import ChatOllama
from langchain_anthropic import ChatAnthropic

from inconfidente_agent.state import State
from inconfidente_agent.response_parsers import (
    QueryResponseParser,
    ClassificationResponseParser
)

class AgentInterface(ABC):

    def __init__(self, provider: str = "ollama", model: str = "qwen3:14b", temperature: float = 0.7, **kwargs):
        if provider == "ollama":
            self.llm = self._build_ollama_llm(
                model, temperature, **kwargs
            )
        elif provider == "openai":
            self.llm = self._build_openai_llm(
                model, temperature, **self._drop_disabled_top_k(kwargs)
            )
        elif provider == "anthropic":
            self.llm = self._build_anthropic_llm(
                model, temperature, **self._drop_disabled_top_k(kwargs)
            )
        self.graph = self._build_graph().compile()
        self.state: State = State()

    @staticmethod
    def _drop_disabled_top_k(kwargs: dict) -> dict:
        """Omit ``top_k`` when it is set to "disabled" (<= 0).

        ``top_k=0`` is the llama.cpp/Ollama convention for *no top-k limit*,
        but the LM Studio OpenAI/Anthropic-compatible endpoints reject it with
        HTTP 400 ("request.top_k: Number must be greater than 0"), which kills
        the whole model run. Dropping the key lets the server apply no top-k
        limit instead of erroring, preserving the config author's intent."""
        top_k = kwargs.get("top_k")
        if top_k is not None and top_k <= 0:
            return {k: v for k, v in kwargs.items() if k != "top_k"}
        return kwargs

    def _build_ollama_llm(self, model: str, temperature: float, **kwargs):
        return ChatOllama(
            model=model,
            temperature=temperature,
            **kwargs
        )
    def _build_anthropic_llm(self, model: str, temperature: float, **kwargs):
        return ChatAnthropic(
            base_url=kwargs.get("base_url", "http://localhost:1234"),
            model=model,
            temperature=temperature,
            api_key="not-needed",
            **kwargs
        )
    

    def _build_openai_llm(self, model: str, temperature: float, num_ctx: int, **kwargs):
        return init_chat_model(
            model_provider="openai",
            base_url=kwargs.get("base_url", "http://localhost:1234/v1"),
            model=model,
            temperature=temperature,
            api_key="not-needed",
            **kwargs
        )

    def _build_graph(self) -> StateGraph:
        raise NotImplementedError("Subclasses must implement _build_graph method")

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
