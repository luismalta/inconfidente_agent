"""Agente Raw (arm S0 da escada): modelo cru, SEM pipeline DIN.

Uma única chamada — pergunta + schema → SQL — para medir o piso absoluto.
`S1 - S0` isola o efeito do pipeline DIN. Respeita `context_mode` (default do S0:
`ddl_only`, mesmo schema do S1, para a comparação S1-S0 isolar só o pipeline).
"""

import re

from langgraph.graph import StateGraph, START, END

from inconfidente_agent.agents.agent_interface import AgentInterface
from inconfidente_agent.state import State
from inconfidente_agent.external_knowledge import DOMAIN_CONTEXT
from inconfidente_agent.tools.postgres import get_schemas_info

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_SQL_RE = re.compile(r"SQL:\s*(.+)", re.DOTALL | re.IGNORECASE)
_SELECT_RE = re.compile(r"\b(SELECT\b.*|WITH\b.*)", re.DOTALL | re.IGNORECASE)
_FENCE_RE = re.compile(r"^```(?:sql)?\s*|\s*```$", re.IGNORECASE)

_SYSTEM = """You are an expert in PostgreSQL. Given the database schema below, \
write a single PostgreSQL query that answers the user's question. Return only \
the query, prefixed with `SQL:`.

## Database schema:
{schemas_info}"""


def _parse_sql(text: str) -> str:
    body = _THINK_RE.sub("", text or "").strip()
    match = _SQL_RE.search(body) or _SELECT_RE.search(body)
    sql = match.group(1).strip() if match else body
    return _FENCE_RE.sub("", sql).strip()


class Raw(AgentInterface):
    """S0: uma chamada, sem schema-linking/classificação/correção."""

    def _build_graph(self) -> StateGraph:
        graph_builder = StateGraph(State)
        graph_builder.add_node("generate", self.generate)
        graph_builder.add_edge(START, "generate")
        graph_builder.add_edge("generate", END)
        return graph_builder

    def _context(self) -> str:
        if self.context_mode == "enxuto":
            return DOMAIN_CONTEXT
        if self.context_mode == "full":
            return get_schemas_info.invoke({}) + "\n" + DOMAIN_CONTEXT
        # default S0: ddl_only (mesmo schema do S1)
        return get_schemas_info.invoke({})

    def generate(self, state: State):
        state["question"] = state["messages"][0].content
        system = _SYSTEM.replace("{schemas_info}", self._context())
        response = self.llm.invoke(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": f"Q: {state['question']}\nSQL:"},
            ]
        )
        state["query"] = _parse_sql(response.content)
        self.state = state
        return state
