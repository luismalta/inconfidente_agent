from typing import Literal

from langchain.messages import ToolMessage
from langgraph.graph import START, END, StateGraph

from langchain_core.messages import SystemMessage

from inconfidente_agent.agents.agent_interface import AgentInterface
from inconfidente_agent.state import State
from inconfidente_agent.tools.postgres import (
    execute_sql, get_schemas_info,
    get_available_cities
)

tools = [ execute_sql, get_schemas_info, get_available_cities]
tools_by_name = {tool.name: tool for tool in tools}


class ReactAgent(AgentInterface):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.llm_with_tools = self.llm.bind_tools(tools)
    
    def _build_graph(self) -> StateGraph:

        graph_builder = StateGraph(State)

        graph_builder.add_node("llm_call", self.llm_call)
        graph_builder.add_node("tool_node", self.tool_node)

        graph_builder.add_edge(START, "llm_call")
        graph_builder.add_conditional_edges(
            "llm_call",
            self.should_continue,
            ["tool_node", END],
        )
        graph_builder.add_edge("tool_node", "llm_call")

        return graph_builder


    def llm_call(self, state: State):
        sys_msg = SystemMessage(content="""Você é um assistente especializado em criar consultas SQL para um banco PostgreSQL de despesas e receitas municipais de Minas Gerais.

## Regras obrigatórias:
1. SEMPRE use a ferramenta get_schemas_info PRIMEIRO para obter o schema do banco antes de gerar SQL
2. A coluna `ano` é do tipo VARCHAR. SEMPRE compare como string: WHERE ano = '2025' (NUNCA use WHERE ano = 2025 ou CAST)
3. A tabela principal de despesas é `detalhes_despesa`. NÃO use `fatura_despesa` ou `item_despesa` para contar ou somar despesas, a menos que a pergunta peça especificamente notas fiscais ou itens
4. JOINs entre tabelas de despesa devem usar 3 chaves: numero/numero_despesa, ano/ano_despesa, e municipio
5. Não adicione colunas extras que não foram pedidas na pergunta
6. Use get_available_cities para verificar os nomes exatos dos municípios quando a pergunta mencionar cidades

## Tabelas disponíveis:
- detalhes_despesa: dados principais de despesas (numero, ano, tipo, valor, beneficiario, municipio, funcao, etc.)
- item_despesa: itens individuais de cada despesa
- fatura_despesa: notas fiscais associadas às despesas
- receita: dados de receitas municipais

## Chaves de JOIN entre tabelas de despesa:
- detalhes_despesa.numero = item_despesa.numero_despesa
- detalhes_despesa.ano = item_despesa.ano_despesa
- detalhes_despesa.municipio = item_despesa.municipio
- (mesmo padrão para fatura_despesa)
""")
        self.state["messages"] = state["messages"]
        return {"messages": [self.llm_with_tools.invoke([sys_msg] + state["messages"])]}
    
    def tool_node(self, state: State):
        """Performs the tool call"""

        result = []
        for tool_call in state["messages"][-1].tool_calls:
            tool = tools_by_name[tool_call["name"]]
            observation = tool.invoke(tool_call["args"])
            result.append(ToolMessage(content=observation, tool_call_id=tool_call["id"]))
        response = {"messages": result}
        
        if tool_call["name"] == "execute_sql":
            self.state["result"] = observation
            self.state["query"] = tool_call["args"]["query"]
        

        return response
    
    def should_continue(self, state: State) -> Literal["tool_node", END]:

        messages = state["messages"]
        last_message = messages[-1]

        # If the LLM makes a tool call, then perform an action
        if last_message.tool_calls:
            return "tool_node"

        # Otherwise, we stop (reply to the user)
        return END


# agent = ReactAgent()
# question = "Para cada despesa, mostre o valor total, a quantidade de itens e a quantidade de notas fiscais associadas."
# question = "Quais os 5 municípios com maior valor médio de despesa por beneficiário?"
# question = "Qual o valor total de despensa do municipios de tirandentes no ano de 2024?"
# question = "Classifique as despesas em 'Baixo' (menor que 1000), 'Médio' (entre 1000 e 10000) e 'Alto' (maior que 10000) e conte quantas existem em cada categoria."
# question = "Identifique os beneficiários que representam 80% do valor total de despesas (Princípio de Pareto)."
# a = agent.run_workflow(question)