from typing import Annotated
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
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


error_correction_system_message = """Você é um especialista em PostgreSQL e análise de dados municipais brasileiros.
Sua tarefa é corrigir consultas SQL que retornaram erros, com base na mensagem de erro fornecida.
Use o schema do banco: {schemas_info}
Cidades disponíveis: {cities}
Dê como resposta apenas o SQL corrigido, sem explicações adicionais.
"""
error_correction_prompt_template = ChatPromptTemplate(
    [("system", error_correction_system_message), ("user", "A consulta SQL original foi: {original_sql}\nA mensagem de erro retornada foi: {error_message}\nCom base nisso, corrija a consulta SQL.")]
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
    error: bool
    error_message: str
    current_attempt: int


class FewShotCoTAgentSelfCorrection(AgentInterface):

    MAX_CORRECTION_ATTEMPTS = 3
    
    def _get_row_samples(self) -> dict:
        return {
            "expense_details": execute_sql.invoke({'query': 'SELECT * FROM detalhes_despesa LIMIT 5'}),
            "expense_invoices": execute_sql.invoke({'query': 'SELECT * FROM fatura_despesa LIMIT 5'}),
            "expense_itens": execute_sql.invoke({'query': 'SELECT * FROM item_despesa LIMIT 5'}),
            "revenues": execute_sql.invoke({'query': 'SELECT * FROM receita LIMIT 5'})
        }
    
    def _get_qa_samples(self) -> list:
        return [
            {
            "id": "N1",
            "input": "Quais os 5 municípios com maior valor médio de despesa por beneficiário?",
            "chain_of_thought": "Deixe-me pensar... Preciso encontrar um valor médio, então vou precisar dividir o total de despesas pela quantidade de beneficiários. Ok, a tabela expense_details tem as colunas municipio, beneficiario e valor. Perfeito! Agora, como vou calcular isso? Vou precisar agrupar por município para ter os totais de cada um. Para cada município, preciso somar todos os valores (SUM) e contar quantos beneficiários únicos existem (COUNT DISTINCT). Ah, e o valor médio será essa divisão. Hmm, mas alguns municípios podem ter poucos beneficiários, o que pode distorcer a média... melhor filtrar apenas municípios com pelo menos 10 beneficiários usando HAVING. Por fim, ordeno pelo valor médio em ordem decrescente e pego apenas os 5 primeiros com LIMIT.",
            "gold_sql": "SELECT \n    municipio,\n    COUNT(DISTINCT beneficiario) as qtd_beneficiarios,\n    SUM(valor) as valor_total,\n    ROUND(SUM(valor) / COUNT(DISTINCT beneficiario), 2) as valor_medio_por_beneficiario\nFROM public.expense_details\nGROUP BY municipio\nHAVING COUNT(DISTINCT beneficiario) > 10\nORDER BY valor_medio_por_beneficiario DESC\nLIMIT 5;"
            },
            {
            "id": "N2",
            "input": "Para cada subfunção, mostre o total de despesas nos meses de verão (janeiro, fevereiro e março) comparado com o resto do ano em 2025.",
            "chain_of_thought": "Interessante... preciso comparar dois períodos diferentes do ano. Vamos ver, verão no Brasil seria janeiro, fevereiro e março. A tabela tem data_empenho, então posso extrair o mês dessa data. Como faço para separar os valores? Ah, posso usar CASE WHEN! Se o mês estiver em (1, 2, 3), somo no valor_verao, senão somo no valor_resto_ano. Preciso fazer isso usando SUM(CASE...) para cada período. Seria útil também mostrar o percentual que o verão representa, então vou calcular isso dividindo o valor do verão pelo total. Cuidado com divisão por zero! Uso NULLIF para isso. Ah, e a pergunta é sobre 2025, então preciso filtrar WHERE ano = '2025'. Como a data pode ser nula, melhor garantir que data_empenho IS NOT NULL. Vou agrupar por subfuncao e, para não poluir com valores pequenos, filtro apenas subfunções com total > 100000. Ordeno por valor total para ver as mais relevantes primeiro.",
            "gold_sql": "SELECT \n    subfuncao,\n    SUM(CASE WHEN EXTRACT(MONTH FROM data_empenho) IN (1, 2, 3) THEN valor ELSE 0 END) as valor_verao,\n    SUM(CASE WHEN EXTRACT(MONTH FROM data_empenho) NOT IN (1, 2, 3) THEN valor ELSE 0 END) as valor_resto_ano,\n    SUM(valor) as valor_total,\n    ROUND(\n        100.0 * SUM(CASE WHEN EXTRACT(MONTH FROM data_empenho) IN (1, 2, 3) THEN valor ELSE 0 END) / \n        NULLIF(SUM(valor), 0), \n        2\n    ) as percentual_verao\nFROM public.expense_details\nWHERE ano = '2025' AND data_empenho IS NOT NULL\nGROUP BY subfuncao\nHAVING SUM(valor) > 100000\nORDER BY valor_total DESC;"
            },
            {
            "id": "N3",
            "input": "Liste as despesas com valor superior a 100 mil reais que tiveram mais de 30 dias entre empenho e pagamento, agrupadas por tipo de despesa.",
            "chain_of_thought": "Vamos lá... preciso identificar despesas que demoraram muito para serem pagas. A diferença entre datas em PostgreSQL é simples: data_pagamento - data_empenho me dá o número de dias. Primeiro, vou filtrar apenas valores acima de 100000. Depois, preciso garantir que ambas as datas existem, senão a subtração não funciona - então data_empenho IS NOT NULL e data_pagamento IS NOT NULL. Filtro também onde a diferença é maior que 30 dias. A pergunta pede agrupado por tipo, então GROUP BY tipo. Que informações seriam úteis aqui? Quantidade de despesas (COUNT), valor total (SUM), e já que estou analisando tempo, seria bom saber a média de dias, o mínimo e o máximo. Uso AVG para média, MIN e MAX para os extremos. A média fica melhor arredondada com 2 casas decimais. Por fim, ordeno por valor total para ver quais tipos têm maior impacto financeiro.",
            "gold_sql": "SELECT \n    tipo,\n    COUNT(*) as quantidade_despesas,\n    SUM(valor) as valor_total,\n    ROUND(AVG(data_pagamento - data_empenho), 2) as media_dias,\n    MIN(data_pagamento - data_empenho) as min_dias,\n    MAX(data_pagamento - data_empenho) as max_dias\nFROM public.expense_details\nWHERE valor > 100000\n    AND data_empenho IS NOT NULL\n    AND data_pagamento IS NOT NULL\n    AND (data_pagamento - data_empenho) > 30\nGROUP BY tipo\nORDER BY valor_total DESC;"
            }
        ]

    def _build_graph(self) -> StateGraph:

        graph_builder = StateGraph(State)

        graph_builder.add_node("plan_sql", self.plan_sql)
        graph_builder.add_node("execute_sql", self.execute_sql)
        graph_builder.add_node("error_correction", self.error_correction)

        graph_builder.add_edge(START, "plan_sql")
        graph_builder.add_edge("plan_sql", "execute_sql")
        graph_builder.add_conditional_edges(
            "execute_sql",
            self.should_run_error_correction,
            ["error_correction", END]
        )
        graph_builder.add_edge("error_correction", "execute_sql")

        return graph_builder

    def plan_sql(self, state: State):

        response = self.llm_structured.invoke(
            plan_prompt_template.invoke({
                "input": state["messages"],
                "schemas_info": get_schemas_info.invoke({}),
                "cities": get_available_cities.invoke({}),
                "rows_samples": self._get_row_samples(),
                "qa_samples": self._get_qa_samples()
            })
        )

        state["query"] = response.sql_query

        self.state = state
        return state
    
    def _run_core(self, llm: any, state: State):
        pass
    
    def execute_sql(self, state: State):
        result = execute_sql.invoke({'query': state["query"]})
        if "error" in result:
            state["error"] = True
            state["error_message"] = result["error"]
        state["result"] = result

        self.state = state
        return state
    
    def error_correction(self, state: State):
        current_attempt = state.get("correction_attempts", 0)
        state["correction_attempts"] = current_attempt + 1

        response = self.llm_structured.invoke(
            error_correction_prompt_template.invoke({
                "original_sql": state["query"],
                "error_message": state["error_message"],
                "schemas_info": get_schemas_info.invoke({}),
                "cities": get_available_cities.invoke({})
            })
        )

        state["query"] = response.sql_query
        state["error"] = False
        state["error_message"] = ""

        self.state = state
        return state
    
    def should_run_error_correction(self, state: State):
        if state.get("error", False):
            return "error_correction"
        return END
        


# agent = FewShotCoTAgentSelfCorrection()
# question = "Para cada despesa, mostre o valor total, a quantidade de itens e a quantidade de notas fiscais associadas."
# state = {
#     "messages": [{"role": "user", "content": question}],
#     "structured_response": True
# }

# agent.run_workflow(question)