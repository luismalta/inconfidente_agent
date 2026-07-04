"""Agente de CAPTURA de traços do professor para destilação (Fase 1).

Subclasse do ``Din`` que registra o raciocínio real do professor (ex.: Qwen3-30B)
em cada estágio do pipeline DIN-SQL, num buffer de instância
(``self._trace_buffer``) — o ``State`` do LangGraph não tem canal ``trace`` e o
descartaria entre nós; o buffer de instância contorna isso sem alterar o schema
compartilhado. Usa parsers com campo ``reasoning`` (CoT) nos estágios
estruturados. O ``Din`` de produção e o ``DinFinetuned`` da avaliação ficam
INTOCADOS → a comparação S3-distill × S3-full permanece limpa.

``run_workflow`` devolve o ``state`` final com ``state["trace"]`` = buffer:
chaves de estágio (``schema_linking``, ``question_classification``, ``<route>``,
``self_correction``, ``error_correction``[lista]) com ``reasoning`` + saída.
"""

from inconfidente_agent.agents.din_agent import Din
from inconfidente_agent.state import State
from inconfidente_agent.response_parsers.query_response import (
    QueryResponseParserCoT,
)
from inconfidente_agent.response_parsers.classification_response import (
    ClassificationResponseParserCoT,
)
from inconfidente_agent.prompts import (
    query_classification_prompt_template,
    plan_easy_sql_prompt_template,
    non_nested_route_prompt_template,
    nested_route_prompt_template,
    self_correction_prompt_template,
    error_correction_prompt_template,
)


class DinTeacherCapture(Din):
    def run_workflow(self, user_input: str) -> dict:
        self._trace_buffer: dict = {}
        state = super().run_workflow(user_input)
        state["trace"] = self._trace_buffer
        return state

    def _buf(self) -> dict:
        if not hasattr(self, "_trace_buffer"):
            self._trace_buffer = {}
        return self._trace_buffer

    def schema_linking(self, state: State):
        state = super().schema_linking(state)
        self._buf()["schema_linking"] = state["schema_linking_output"]
        return state

    def question_classification(self, state: State):
        response = self.llm.with_structured_output(
            ClassificationResponseParserCoT
        ).invoke(
            query_classification_prompt_template.invoke(
                {
                    "schemas_info": state["schemas_info"],
                    "schema_linking_output": state["schema_linking_output"],
                    "input": state["question"],
                }
            )
        )
        state["question_category"] = response.label.lower().strip()
        self._buf()["question_classification"] = {
            "reasoning": response.reasoning,
            "label": response.label,
        }
        self.state = state
        return state

    def _route(self, state: State, prompt, stage_name: str):
        response = self.llm.with_structured_output(
            QueryResponseParserCoT
        ).invoke(prompt)
        state["query"] = response.sql_query
        self._buf()[stage_name] = {
            "reasoning": response.reasoning,
            "sql": response.sql_query,
        }
        self.state = state
        return state

    def easy_route(self, state: State):
        return self._route(
            state,
            plan_easy_sql_prompt_template.invoke(
                {
                    "input": state["messages"],
                    "schemas_info": state["schemas_info"],
                    "schema_linking_output": state["schema_linking_output"],
                }
            ),
            "easy_route",
        )

    def non_nested_route(self, state: State):
        return self._route(
            state,
            non_nested_route_prompt_template.invoke(
                {
                    "input": state["messages"],
                    "schema_linking_output": state["schema_linking_output"],
                    "schemas_info": state["schemas_info"],
                }
            ),
            "non_nested_route",
        )

    def nested_route(self, state: State):
        return self._route(
            state,
            nested_route_prompt_template.invoke(
                {
                    "input": state["messages"],
                    "schema_linking_output": state["schema_linking_output"],
                    "schemas_info": state["schemas_info"],
                }
            ),
            "nested_route",
        )

    def self_correction(self, state: State):
        response = self.llm.with_structured_output(
            QueryResponseParserCoT
        ).invoke(
            self_correction_prompt_template.invoke(
                {
                    "sql": state["query"],
                    "schemas_info": state["schemas_info"],
                    "input": state["question"],
                }
            )
        )
        state["query"] = response.sql_query
        self._buf()["self_correction"] = {
            "reasoning": response.reasoning,
            "sql": response.sql_query,
        }
        self.state = state
        return state

    def error_correction(self, state: State):
        current_attempt = state.get("correction_attempts", 0)
        state["correction_attempts"] = current_attempt + 1
        response = self.llm.with_structured_output(
            QueryResponseParserCoT
        ).invoke(
            error_correction_prompt_template.invoke(
                {
                    "original_sql": state["query"],
                    "error_message": state["error_message"],
                    "schemas_info": state["schemas_info"],
                }
            )
        )
        state["query"] = response.sql_query
        state["error"] = False
        state["error_message"] = ""
        self._buf().setdefault("error_correction", []).append(
            {"reasoning": response.reasoning, "sql": response.sql_query}
        )
        self.state = state
        return state
