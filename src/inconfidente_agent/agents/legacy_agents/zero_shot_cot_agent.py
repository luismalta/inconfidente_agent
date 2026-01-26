from typing import Annotated
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages
from langchain_core.prompts import ChatPromptTemplate

from inconfidente_agent.agents.legacy_agents.agent_interface import AgentInterface
from inconfidente_agent.tools.postgres import get_schemas_info, get_available_cities

plan_system_message = """Você é um especialista em PostgreSQL e análise de dados municipais brasileiros.
Sua tarefa é converter perguntas em linguagem natural para consultas SQL precisas e eficientes.
Schema do banco: {schemas_info}
Cidades disponíveis: {cities}

Dê como resposta apenas o SQL gerado, sem explicações adicionais.
Vamos pensar passo a passo para chegar no objetivo.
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


class ZeroShotCoTAgent(AgentInterface):

    def _run_core(self, llm: any, state: State):

        response = llm.invoke(
            plan_prompt_template.invoke({
                "input": state["messages"],
                "schemas_info": get_schemas_info.invoke({}),
                "cities": get_available_cities.invoke({}),
            })
        )

        return response