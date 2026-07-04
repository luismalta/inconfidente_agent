"""Din com ablação de estágios (Fase 1, D4).

Subclasse do ``Din`` que liga/desliga estágios do pipeline via flags, para medir
a contribuição marginal de cada um sobre o ``S2full`` (não-treinado, contexto
full). Reescreve só o ``_build_graph`` — os nós (schema_linking, rotas,
self/error-correction) são reusados do ``Din``. Flags (kwargs, default False):

  - ablate_classification : remove a classificação/roteamento; usa rota FIXA
    ``nested_route`` (a mais expressiva, cobre easy/medium/hard).
  - ablate_self_correction: a SQL da rota vai direto ao execute (sem revisão).
  - ablate_error_correction: sem retry em erro de DB (execute -> END).

O ``Din`` de produção fica intocado (comparação pareada limpa).
"""

from langgraph.graph import StateGraph, START, END

from inconfidente_agent.agents.din_agent import Din
from inconfidente_agent.state import State


class DinAblation(Din):
    def __init__(self, *args, **kwargs):
        self.ablate = {
            "classification": kwargs.pop("ablate_classification", False),
            "self_correction": kwargs.pop("ablate_self_correction", False),
            "error_correction": kwargs.pop("ablate_error_correction", False),
        }
        super().__init__(*args, **kwargs)

    def _build_graph(self) -> StateGraph:
        gb = StateGraph(State)
        gb.add_node("schema_linking", self.schema_linking)
        gb.add_node("execute_sql", self.execute_sql)
        gb.add_edge(START, "schema_linking")

        # --- geração / roteamento ---
        if self.ablate["classification"]:
            # sem classificação: rota fixa (nested = mais geral)
            gb.add_node("nested_route", self.nested_route)
            gb.add_edge("schema_linking", "nested_route")
            routes = ["nested_route"]
        else:
            gb.add_node("question_classification", self.question_classification)
            gb.add_node("easy_route", self.easy_route)
            gb.add_node("non_nested_route", self.non_nested_route)
            gb.add_node("nested_route", self.nested_route)
            gb.add_edge("schema_linking", "question_classification")
            gb.add_conditional_edges(
                "question_classification",
                self.select_classification_route,
                ["easy_route", "non_nested_route", "nested_route", END],
            )
            routes = ["easy_route", "non_nested_route", "nested_route"]

        # --- self_correction ---
        if self.ablate["self_correction"]:
            for r in routes:
                gb.add_edge(r, "execute_sql")
        else:
            gb.add_node("self_correction", self.self_correction)
            for r in routes:
                gb.add_edge(r, "self_correction")
            gb.add_edge("self_correction", "execute_sql")

        # --- error_correction ---
        if self.ablate["error_correction"]:
            gb.add_edge("execute_sql", END)
        else:
            gb.add_node("error_correction", self.error_correction)
            gb.add_conditional_edges(
                "execute_sql",
                self.should_run_error_correction,
                ["error_correction", END],
            )
            gb.add_edge("error_correction", "execute_sql")

        return gb
