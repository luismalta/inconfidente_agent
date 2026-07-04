from langgraph.graph import StateGraph, START, END

from inconfidente_agent.agents.agent_interface import AgentInterface
from inconfidente_agent.state import State
from inconfidente_agent.external_knowledge import DOMAIN_CONTEXT
from inconfidente_agent.tools.postgres import execute_sql, get_schemas_info
from inconfidente_agent.response_parsers import (
    QueryResponseParser,
    ClassificationResponseParser,
)
from inconfidente_agent.prompts import (
    schema_linking_prompt_template,
    query_classification_prompt_template,
    plan_easy_sql_prompt_template,
    non_nested_route_prompt_template,
    nested_route_prompt_template,
    self_correction_prompt_template,
    error_correction_prompt_template,
)


class Din(AgentInterface):
    MAX_CORRECTION_ATTEMPTS = 3

    def _build_graph(self) -> StateGraph:
        graph_builder = StateGraph(State)

        graph_builder.add_node("schema_linking", self.schema_linking)
        graph_builder.add_node(
            "question_classification", self.question_classification
        )
        graph_builder.add_node("easy_route", self.easy_route)
        graph_builder.add_node("non_nested_route", self.non_nested_route)
        graph_builder.add_node("nested_route", self.nested_route)
        graph_builder.add_node("execute_sql", self.execute_sql)
        graph_builder.add_node("self_correction", self.self_correction)
        graph_builder.add_node("error_correction", self.error_correction)

        graph_builder.add_edge(START, "schema_linking")
        graph_builder.add_edge("schema_linking", "question_classification")
        graph_builder.add_conditional_edges(
            "question_classification",
            self.select_classification_route,
            ["easy_route", "non_nested_route", "nested_route", END],
        )
        graph_builder.add_edge("easy_route", "self_correction")
        graph_builder.add_edge("non_nested_route", "self_correction")
        graph_builder.add_edge("nested_route", "self_correction")
        graph_builder.add_edge("self_correction", "execute_sql")

        graph_builder.add_conditional_edges(
            "execute_sql",
            self.should_run_error_correction,
            ["error_correction", END],
        )

        graph_builder.add_edge("error_correction", "execute_sql")

        return graph_builder

    def schema_linking(self, state: State):
        state["question"] = state["messages"][0].content

        # O DDL não tem foreign keys nem semântica de domínio; anexamos o
        # DOMAIN_CONTEXT uma vez aqui para que todas as etapas downstream
        # (classification, rotas, self/error-correction) o herdem via
        # schemas_info. No modo "enxuto" (Fase 1) usamos só o DOMAIN_CONTEXT,
        # sem DDL — idêntico ao contexto do treino dos arms de FT (paridade T3).
        if self.context_mode == "enxuto":
            schema_info = DOMAIN_CONTEXT
        elif self.context_mode == "ddl_only":
            # só o schema cru (DDL), sem domínio — arm S1 (isola o pipeline;
            # S2full - S1 mede o efeito do DOMAIN_CONTEXT).
            schema_info = get_schemas_info.invoke({})
        else:
            schema_info = get_schemas_info.invoke({}) + "\n" + DOMAIN_CONTEXT

        response = self.llm.invoke(
            schema_linking_prompt_template.invoke(
                {
                    "input": state["question"],
                    "schemas_info": schema_info,
                }
            )
        )

        state["schema_linking_output"] = response.content
        state["schemas_info"] = schema_info

        self.state = state
        return state

    def question_classification(self, state: State):
        response = self.llm.with_structured_output(
            ClassificationResponseParser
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

        self.state = state
        return state

    def select_classification_route(self, state: State):
        question_category = state.get("question_category", False)

        if question_category == "easy":
            return "easy_route"
        elif question_category == "non-nested":
            return "non_nested_route"
        elif question_category == "nested":
            return "nested_route"
        else:
            return END

    def execute_sql(self, state: State):
        result = execute_sql.invoke({"query": state["query"]})
        if "error" in result:
            state["error"] = True
            state["error_message"] = result["error"]
        state["result"] = result

        self.state = state
        return state

    def easy_route(self, state: State):
        response = self.llm.with_structured_output(QueryResponseParser).invoke(
            plan_easy_sql_prompt_template.invoke(
                {
                    "input": state["messages"],
                    "schemas_info": state["schemas_info"],
                    "schema_linking_output": state["schema_linking_output"],
                }
            )
        )

        state["query"] = response.sql_query

        self.state = state
        return state

    def non_nested_route(self, state: State):
        response = self.llm.with_structured_output(QueryResponseParser).invoke(
            non_nested_route_prompt_template.invoke(
                {
                    "input": state["messages"],
                    "schema_linking_output": state["schema_linking_output"],
                    "schemas_info": state["schemas_info"],
                }
            )
        )

        state["query"] = response.sql_query

        self.state = state
        return state

    def nested_route(self, state: State):
        response = self.llm.with_structured_output(QueryResponseParser).invoke(
            nested_route_prompt_template.invoke(
                {
                    "input": state["messages"],
                    "schema_linking_output": state["schema_linking_output"],
                    "schemas_info": state["schemas_info"],
                }
            )
        )

        state["query"] = response.sql_query

        self.state = state
        return state

    def self_correction(self, state: State):
        response = self.llm.with_structured_output(QueryResponseParser).invoke(
            self_correction_prompt_template.invoke(
                {
                    "sql": state["query"],
                    "schemas_info": state["schemas_info"],
                    # a pergunta limpa (state["messages"] injetava o repr da
                    # lista de mensagens no {input} do system — paridade T3).
                    "input": state["question"],
                }
            )
        )

        state["query"] = response.sql_query

        self.state = state
        return state

    def error_correction(self, state: State):
        current_attempt = state.get("correction_attempts", 0)
        state["correction_attempts"] = current_attempt + 1

        response = self.llm.with_structured_output(QueryResponseParser).invoke(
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

        self.state = state
        return state

    def should_run_error_correction(self, state: State):
        if (
            state.get("error", False)
            and state.get("correction_attempts", 0)
            < self.MAX_CORRECTION_ATTEMPTS
        ):
            return "error_correction"
        return END

    def _run_core(self, llm: any, state: State):
        pass
