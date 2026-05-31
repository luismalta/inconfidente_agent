"""Variante do agente DIN para o modelo Qwen3-14B *finetunado*.

O modelo finetunado (ver ../../inconfidente-finetuning) foi treinado para emitir
o formato DIN em **texto puro** (`<think>...</think>` + `Label: "..."` ou
`SQL: ...`), e não suporta tool calling. Por isso o `Din` original, que usa
`with_structured_output(...)` (function calling) nos passos de classificação e
geração de SQL, falha com este modelo.

`DinFinetuned` herda todo o grafo do `Din` e sobrescreve apenas os passos que
usavam saída estruturada, trocando por `self.llm.invoke()` + parsing de texto
dos marcadores `Label:` e `SQL:`. O passo `schema_linking` já é texto no `Din`,
então é reaproveitado sem mudança.
"""

import re

from inconfidente_agent.agents.din_agent import Din
from inconfidente_agent.state import State
from inconfidente_agent.prompts import (
    query_classification_prompt_template,
    plan_easy_sql_prompt_template,
    non_nested_route_prompt_template,
    nested_route_prompt_template,
    self_correction_prompt_template,
    error_correction_prompt_template,
)

# Marcadores do formato DIN no texto gerado pelo modelo finetunado.
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_LABEL_RE = re.compile(r"Label:\s*[\"']?\s*([A-Za-z][A-Za-z\-]*)", re.IGNORECASE)
_SQL_RE = re.compile(r"SQL:\s*(.+)", re.DOTALL | re.IGNORECASE)
_SELECT_RE = re.compile(r"\b(SELECT\b.*)", re.DOTALL | re.IGNORECASE)
_FENCE_RE = re.compile(r"^```(?:sql)?\s*|\s*```$", re.IGNORECASE)


def _strip_think(text: str) -> str:
    """Remove o bloco de raciocínio <think>...</think>."""
    return _THINK_RE.sub("", text or "").strip()


def _parse_label(text: str) -> str:
    """Extrai o rótulo de classificação (EASY / NON-NESTED / NESTED)."""
    body = _strip_think(text)
    match = _LABEL_RE.search(body)
    if match:
        return match.group(1)
    # Fallback: procura a palavra-chave solta no texto.
    for label in ("NON-NESTED", "NESTED", "EASY"):
        if re.search(rf"\b{label}\b", body, re.IGNORECASE):
            return label
    return body


def _parse_sql(text: str) -> str:
    """Extrai a query SQL após o marcador `SQL:` (ou um SELECT solto)."""
    body = _strip_think(text)
    match = _SQL_RE.search(body) or _SELECT_RE.search(body)
    sql = match.group(1).strip() if match else body
    return _FENCE_RE.sub("", sql).strip()


class DinFinetuned(Din):
    """DIN com parsing de texto, para o modelo finetunado (sem tool calling)."""

    def question_classification(self, state: State):
        response = self.llm.invoke(
            query_classification_prompt_template.invoke({
                "schemas_info": state["schemas_info"],
                "schema_linking_output": state["schema_linking_output"],
                "input": state["question"],
            })
        )
        state["question_category"] = _parse_label(response.content).lower().strip()
        self.state = state
        return state

    def easy_route(self, state: State):
        response = self.llm.invoke(
            plan_easy_sql_prompt_template.invoke({
                "input": state["messages"],
                "schemas_info": state["schemas_info"],
                "schema_linking_output": state["schema_linking_output"],
            })
        )
        state["query"] = _parse_sql(response.content)
        self.state = state
        return state

    def non_nested_route(self, state: State):
        response = self.llm.invoke(
            non_nested_route_prompt_template.invoke({
                "input": state["messages"],
                "schema_linking_output": state["schema_linking_output"],
                "schemas_info": state["schemas_info"],
            })
        )
        state["query"] = _parse_sql(response.content)
        self.state = state
        return state

    def nested_route(self, state: State):
        response = self.llm.invoke(
            nested_route_prompt_template.invoke({
                "input": state["messages"],
                "schema_linking_output": state["schema_linking_output"],
                "schemas_info": state["schemas_info"],
            })
        )
        state["query"] = _parse_sql(response.content)
        self.state = state
        return state

    def self_correction(self, state: State):
        response = self.llm.invoke(
            self_correction_prompt_template.invoke({
                "sql": state["query"],
                "schemas_info": state["schemas_info"],
                "input": state["messages"],
            })
        )
        state["query"] = _parse_sql(response.content)
        self.state = state
        return state

    def error_correction(self, state: State):
        current_attempt = state.get("correction_attempts", 0)
        state["correction_attempts"] = current_attempt + 1

        response = self.llm.invoke(
            error_correction_prompt_template.invoke({
                "original_sql": state["query"],
                "error_message": state["error_message"],
                "schemas_info": state["schemas_info"],
            })
        )
        state["query"] = _parse_sql(response.content)
        state["error"] = False
        state["error_message"] = ""
        self.state = state
        return state
