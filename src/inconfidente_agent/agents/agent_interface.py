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
        # context_mode controla o que entra em {schemas_info}: "full" = DDL +
        # DOMAIN_CONTEXT (default, comportamento histórico); "enxuto" = só o
        # DOMAIN_CONTEXT (sem DDL), para os arms S2enx/S3/S4 da Fase 1. Pop antes
        # de repassar kwargs ao builder do LLM, que rejeitaria a chave.
        self.context_mode = kwargs.pop("context_mode", "full")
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
        # real_api=True (REF-comm): fala com a API REAL da Anthropic (chave em
        # ANTHROPIC_API_KEY), não o LM Studio local. thinking={"type":"adaptive"}
        # liga o raciocínio adaptativo (custo: tokens de thinking são cobrados
        # como output). Gated: nenhum config existente seta real_api, então o
        # caminho local (REF-open, evals) fica intocado.
        real_api = kwargs.pop("real_api", False)
        thinking = kwargs.pop("thinking", None)

        if real_api:
            import os

            params = {
                "model": model,
                "anthropic_api_key": os.environ["ANTHROPIC_API_KEY"],
            }
            # Sampling params na API real:
            #   - top_p + temperature JUNTOS -> 400 em todo Claude 4+.
            #   - Opus 4.7/4.8 e Fable rejeitam temperature/top_p/top_k por completo.
            # Regra segura: dropar top_p/top_k sempre; manter só temperature, e
            # apenas nos modelos que a aceitam (Sonnet). Opus/Fable: nada.
            kwargs.pop("top_p", None)
            kwargs.pop("top_k", None)
            rejects_sampling = any(
                m in model for m in ("opus-4-8", "opus-4-7", "fable")
            )
            if not rejects_sampling:
                params["temperature"] = temperature
            if thinking is not None:
                params["thinking"] = thinking
            params.update(kwargs)  # max_tokens, betas, etc.
            return ChatAnthropic(**params)

        # caminho histórico: LM Studio local (OpenAI/Anthropic-compatible)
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
