from typing import Annotated
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages
from langchain_core.prompts import ChatPromptTemplate


from inconfidente_agent.agents.legacy_agents.agent_interface import AgentInterface
from inconfidente_agent.tools.postgres import execute_sql, get_schemas_info, get_available_cities

plan_system_message = """Você é um especialista em PostgreSQL e análise de dados municipais brasileiros.
Sua tarefa é converter perguntas em linguagem natural para consultas SQL precisas e eficientes.
Exemplos de linhas das tabelas: {rows_samples}
Exemplo de SQLs e respostas: {qa_samples}
Schema do banco: {schemas_info}
Cidades disponíveis: {cities}

Dê como resposta apenas o SQL gerado, sem explicações adicionais.
"""
plan_prompt_template = ChatPromptTemplate(
    [("system", plan_system_message), ("user", "Com base nas informações do banco de dados, crie um SQL para a seguinte pergunta: {input}")]
)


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


class FewShotAgent(AgentInterface):
    
    def _get_row_samples(self) -> dict:
        return {
            "detalhes_despesa": execute_sql.invoke({'query': 'SELECT * FROM detalhes_despesa LIMIT 5'}),
            "fatura_despesa": execute_sql.invoke({'query': 'SELECT * FROM fatura_despesa LIMIT 5'}),
            "item_despesa": execute_sql.invoke({'query': 'SELECT * FROM item_despesa LIMIT 5'}),
            "receita": execute_sql.invoke({'query': 'SELECT * FROM receita LIMIT 5'})
        }
    
    def _get_qa_samples(self) -> list:
        return [
            {
            "id": "N1",
            "input": "Quais os 5 municípios com maior valor médio de despesa por beneficiário?",
            "gold_sql": "SELECT \n    municipio,\n    COUNT(DISTINCT beneficiario) as qtd_beneficiarios,\n    SUM(valor) as valor_total,\n    ROUND(SUM(valor) / COUNT(DISTINCT beneficiario), 2) as valor_medio_por_beneficiario\nFROM public.detalhes_despesa\nGROUP BY municipio\nHAVING COUNT(DISTINCT beneficiario) > 10\nORDER BY valor_medio_por_beneficiario DESC\nLIMIT 5;"
            },
            {
            "id": "N2",
            "input": "Para cada subfunção, mostre o total de despesas nos meses de verão (janeiro, fevereiro e março) comparado com o resto do ano em 2025.",
            "gold_sql": "SELECT \n    subfuncao,\n    SUM(CASE WHEN EXTRACT(MONTH FROM data_empenho) IN (1, 2, 3) THEN valor ELSE 0 END) as valor_verao,\n    SUM(CASE WHEN EXTRACT(MONTH FROM data_empenho) NOT IN (1, 2, 3) THEN valor ELSE 0 END) as valor_resto_ano,\n    SUM(valor) as valor_total,\n    ROUND(\n        100.0 * SUM(CASE WHEN EXTRACT(MONTH FROM data_empenho) IN (1, 2, 3) THEN valor ELSE 0 END) / \n        NULLIF(SUM(valor), 0), \n        2\n    ) as percentual_verao\nFROM public.detalhes_despesa\nWHERE ano = '2025' AND data_empenho IS NOT NULL\nGROUP BY subfuncao\nHAVING SUM(valor) > 100000\nORDER BY valor_total DESC;"
            },
            {
            "id": "N3",
            "input": "Liste as despesas com valor superior a 100 mil reais que tiveram mais de 30 dias entre empenho e pagamento, agrupadas por tipo de despesa.",
            "gold_sql": "SELECT \n    tipo,\n    COUNT(*) as quantidade_despesas,\n    SUM(valor) as valor_total,\n    ROUND(AVG(data_pagamento - data_empenho), 2) as media_dias,\n    MIN(data_pagamento - data_empenho) as min_dias,\n    MAX(data_pagamento - data_empenho) as max_dias\nFROM public.detalhes_despesa\nWHERE valor > 100000\n    AND data_empenho IS NOT NULL\n    AND data_pagamento IS NOT NULL\n    AND (data_pagamento - data_empenho) > 30\nGROUP BY tipo\nORDER BY valor_total DESC;"
            }
        ]

    def _run_core(self, llm: any, state: State):

        response = llm.invoke(
            plan_prompt_template.invoke({
                "input": state["messages"],
                "schemas_info": get_schemas_info.invoke({}),
                "cities": get_available_cities.invoke({}),
                "rows_samples": self._get_row_samples(),
                "qa_samples": self._get_qa_samples()
            })
        )

        return response