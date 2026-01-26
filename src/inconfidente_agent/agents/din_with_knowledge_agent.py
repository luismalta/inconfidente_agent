from typing import Annotated
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langchain_core.prompts import ChatPromptTemplate

from inconfidente_agent.agents.agent_interface import AgentInterface
from inconfidente_agent.tools.postgres import execute_sql, get_schemas_info, get_available_cities
from inconfidente_agent.agents.external_knowledge import tables_descripion, cities_description


##############################
#   Schema linking Prompt    #
##############################

schema_linking_system_message = """
Find the schema_links for generating SQL queries to the question based on the database schema
and Foreign keys.

{schemas_info}
{tables_description}
{cities_description}

Q: "Quais os 5 municípios com maior valor médio de despesa por beneficiário?"
A: Let's think step by step. In the question "Quais os 5 municípios com maior valor médio de despesa por beneficiário?", we are asked:
"municípios com maior valor médio de despesa por beneficiário" so we need column = [detalhes_despesa.municipio]
"valor médio de despesa" so we need column = [detalhes_despesa.valor]
"por beneficiário" so we need column = [detalhes_despesa.beneficiario]
"os 5 municípios" indicates we need to limit results
Based on the columns and tables, we need these Foreign_keys = [].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = [10,5]. So the Schema_links are:
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,10,5]

Q: "Para cada subfunção, mostre o total de despesas nos meses de verão (janeiro, fevereiro e março) comparado com o resto do ano em 2025."
A: Let's think step by step. In the question "Para cada subfunção, mostre o total de despesas nos meses de verão (janeiro, fevereiro e março) comparado com o resto do ano em 2025.", we are asked:
"para cada subfunção" so we need column = [detalhes_despesa.subfuncao]
"total de despesas" so we need column = [detalhes_despesa.valor]
"nos meses de verão (janeiro, fevereiro e março)" so we need column = [detalhes_despesa.data_empenho]
"em 2025" so we need column = [detalhes_despesa.ano]
Based on the columns and tables, we need these Foreign_keys = [].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = ['2025',1,2,3,100000]. So the Schema_links are:
Schema_links: [detalhes_despesa.subfuncao,detalhes_despesa.valor,detalhes_despesa.data_empenho,detalhes_despesa.ano,'2025',1,2,3,100000]

Q: "Liste as despesas com valor superior a 100 mil reais que tiveram mais de 30 dias entre empenho e pagamento, agrupadas por tipo de despesa."
A: Let's think step by step. In the question "Liste as despesas com valor superior a 100 mil reais que tiveram mais de 30 dias entre empenho e pagamento, agrupadas por tipo de despesa.", we are asked:
"despesas" indicates we work with the detalhes_despesa table
"valor superior a 100 mil reais" so we need column = [detalhes_despesa.valor]
"mais de 30 dias entre empenho e pagamento" so we need column = [detalhes_despesa.data_empenho,detalhes_despesa.data_pagamento]
"agrupadas por tipo de despesa" so we need column = [detalhes_despesa.tipo]
Based on the columns and tables, we need these Foreign_keys = [].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = [100000,30]. So the Schema_links are:
Schema_links: [detalhes_despesa.tipo,detalhes_despesa.valor,detalhes_despesa.data_empenho,detalhes_despesa.data_pagamento,100000,30]
"""
schema_linking_prompt_template = ChatPromptTemplate(
    [("system", schema_linking_system_message), ("user", "Q: {input} A:")]
)

####################################
#   Query Classification Prompt    #
####################################

query_classification_system_message = """
# For the given question, classify it as EASY, NON-NESTED, or NESTED based on nested queries
and JOIN.

if need nested queries: predict NESTED
elif need JOIN and don’t need nested queries: predict NON-NESTED
elif don’t need JOIN and don’t need nested queries: predict EASY

{schemas_info}

Q: "Liste as despesas do município de Tiradentes com valor superior a 50 mil reais."
schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,Tiradentes,50000]
A: Let's think step by step. The SQL query for the question "Liste as despesas do município de Tiradentes com valor superior a 50 mil reais." needs these tables = [detalhes_despesa], so we don't need JOIN.
Plus, it doesn't require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we don't need JOIN and don't need nested queries, then the SQL query can be classified as "EASY".
Label: "EASY"

Q: "Quais os nomes dos beneficiários que receberam pagamentos de despesas do tipo 'Ordinária' ordenados pelo valor total recebido?"
schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.tipo,detalhes_despesa.valor,Ordinária]
A: Let's think step by step. The SQL query for the question "Quais os nomes dos beneficiários que receberam pagamentos de despesas do tipo 'Ordinária' ordenados pelo valor total recebido?" needs these tables = [detalhes_despesa], so we don't need JOIN.
Plus, it doesn't require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we don't need JOIN and don't need nested queries, then the SQL query can be classified as "EASY".
Label: "EASY"

Q: "Para cada despesa, mostre o número da despesa, valor total e a quantidade de itens associados."
schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.numero,detalhes_despesa.valor,item_despesa.item]
A: Let's think step by step. The SQL query for the question "Para cada despesa, mostre o número da despesa, valor total e a quantidade de itens associados." needs these tables = [detalhes_despesa,item_despesa], so we need JOIN.
Plus, it doesn't need nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we need JOIN and don't need nested queries, then the SQL query can be classified as "NON-NESTED".
Label: "NON-NESTED"

Q: "Quantas despesas não possuem notas fiscais associadas?"
schema_links: [detalhes_despesa.*,detalhes_despesa.numero = fatura_despesa.numero_despesa,detalhes_despesa.ano = fatura_despesa.ano_despesa,detalhes_despesa.municipio = fatura_despesa.municipio]
A: Let's think step by step. The SQL query for the question "Quantas despesas não possuem notas fiscais associadas?" needs these tables = [detalhes_despesa,fatura_despesa], so we need JOIN.
Plus, it requires nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = ["Quais despesas possuem notas fiscais?"].
So, we need JOIN and need nested queries, then the SQL query can be classified as "NESTED".
Label: "NESTED"

Q: "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023."
schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,2024,2023]
A: Let's think step by step. The SQL query for the question "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023." needs these tables = [detalhes_despesa], so we don't need JOIN.
Plus, it requires nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = ["Encontre os municípios que tiveram despesas em 2023"].
So, we don't need JOIN and need nested queries, then the SQL query can be classified as "NESTED".
Label: "NESTED"

Q: "Qual o município que teve o maior valor total de receitas?"
schema_links: [receita.municipio,receita.valor]
A: Let's think step by step. The SQL query for the question "Qual o município que teve o maior valor total de receitas?" needs these tables = [receita], so we don't need JOIN.
Plus, it doesn't require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we don't need JOIN and don't need nested queries, then the SQL query can be classified as "EASY".
Label: "EASY"

Q: "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas."
schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor]
A: Let's think step by step. The SQL query for the question "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas." needs these tables = [detalhes_despesa], so we don't need JOIN.
Plus, it requires nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = ["Qual é a média de valor de todas as despesas?"].
So, we don't need JOIN and need nested queries, then the SQL query can be classified as "NESTED".
Label: "NESTED"

Q: "Mostre o nome do beneficiário e o valor total das despesas para aqueles que possuem itens com quantidade superior a 100 unidades."
schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,item_despesa.quantidade,100]
A: Let's think step by step. The SQL query for the question "Mostre o nome do beneficiário e o valor total das despesas para aqueles que possuem itens com quantidade superior a 100 unidades." needs these tables = [detalhes_despesa,item_despesa], so we need JOIN.
Plus, it doesn't need nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we need JOIN and don't need nested queries, then the SQL query can be classified as "NON-NESTED".
Label: "NON-NESTED"

Q: "Para cada município, mostre o total de despesas e o total de receitas."
schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,receita.municipio,receita.valor]
A: Let's think step by step. The SQL query for the question "Para cada município, mostre o total de despesas e o total de receitas." needs these tables = [detalhes_despesa,receita], so we need JOIN.
Plus, it doesn't need nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we need JOIN and don't need nested queries, then the SQL query can be classified as "NON-NESTED".
Label: "NON-NESTED"

Q: "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024."
schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,2023,2024]
A: Let's think step by step. The SQL query for the question "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024." needs these tables = [detalhes_despesa], so we don't need JOIN.
Plus, it requires nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = ["Encontre os beneficiários que aparecem em despesas de 2024"].
So, we don't need JOIN and need nested queries, then the SQL query can be classified as "NESTED".
Label: "NESTED"
"""
query_classification_prompt_template = ChatPromptTemplate(
    [("system", query_classification_system_message), ("user", "Q: {input} Schema Linking: {schema_linking_output} A:")]
)

##############################
#     Plan Easy SQL Prompt   #
##############################

plan_easy_sql_system_message = """
# Use the schema links to generate the SQL queries for each of the questions.

{schemas_info}
{tables_description}
{cities_description}

Q: "Liste as despesas do município de Tiradentes com valor superior a 50 mil reais."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,Tiradentes,50000]
SQL: SELECT * FROM detalhes_despesa WHERE municipio = 'Tiradentes' AND valor > 50000

Q: "Quais os nomes dos beneficiários que receberam pagamentos de despesas do tipo 'Ordinária' ordenados pelo valor total recebido?"
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.tipo,detalhes_despesa.valor,Ordinária]
SQL: SELECT beneficiario FROM detalhes_despesa WHERE tipo = 'Ordinária' ORDER BY valor DESC

Q: "Para cada despesa, mostre o número da despesa, valor total e a quantidade de itens associados."
Schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.numero,detalhes_despesa.valor,item_despesa.item]
SQL: SELECT d.numero, d.valor, COUNT(i.item) FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio GROUP BY d.numero, d.valor

Q: "Quantas despesas não possuem notas fiscais associadas?"
Schema_links: [detalhes_despesa.*,detalhes_despesa.numero = fatura_despesa.numero_despesa,detalhes_despesa.ano = fatura_despesa.ano_despesa,detalhes_despesa.municipio = fatura_despesa.municipio]
SQL: SELECT COUNT(*) FROM detalhes_despesa d WHERE NOT EXISTS (SELECT 1 FROM fatura_despesa f WHERE d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio)

Q: "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,2024,2023]
SQL: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2024 EXCEPT SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2023

Q: "Qual o município que teve o maior valor total de receitas?"
Schema_links: [receita.municipio,receita.valor]
SQL: SELECT municipio FROM receita GROUP BY municipio ORDER BY SUM(valor) DESC LIMIT 1

Q: "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor]
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE valor > (SELECT AVG(valor) FROM detalhes_despesa)

Q: "Mostre o nome do beneficiário e o valor total das despesas para aqueles que possuem itens com quantidade superior a 100 unidades."
Schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,item_despesa.quantidade,100]
SQL: SELECT d.beneficiario, SUM(d.valor) FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio WHERE i.quantidade > 100 GROUP BY d.beneficiario

Q: "Para cada município, mostre o total de despesas e o total de receitas."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,receita.municipio,receita.valor]
SQL: SELECT d.municipio, SUM(d.valor) AS total_despesas, SUM(r.valor) AS total_receitas FROM detalhes_despesa d JOIN receita r ON d.municipio = r.municipio GROUP BY d.municipio

Q: "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,2023,2024]
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2023 INTERSECT SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2024

"""
plan_easy_sql_prompt_template = ChatPromptTemplate(
    [("system", plan_easy_sql_system_message), ("user", "Q: {input} Schema_links: {schema_linking_output} SQL:")]
)

##############################
#   Error Correction Prompt  #
##############################

error_correction_system_message = """Você é um especialista em PostgreSQL e análise de dados municipais brasileiros.
Sua tarefa é corrigir consultas SQL que retornaram erros, com base na mensagem de erro fornecida.
Use o schema do banco: {schemas_info}
{tables_description}
{cities_description}
Dê como resposta apenas o SQL corrigido, sem explicações adicionais.
"""
error_correction_prompt_template = ChatPromptTemplate(
    [("system", error_correction_system_message), ("user", "A consulta SQL original foi: {original_sql}\nA mensagem de erro retornada foi: {error_message}\nCom base nisso, corrija a consulta SQL.")]
)

###############################
#       Non-nested            #
###############################
non_nested_route_system_message = """
# Use the schema links and Intermediate_representation to generate the SQL queries for each of the questions.

{schemas_info}
{tables_description}
{cities_description}

Q: "Liste as despesas do município de Tiradentes com valor superior a 50 mil reais."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,tiradentes,50000]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.* from detalhes_despesa where detalhes_despesa.municipio = "tiradentes" and detalhes_despesa.valor > 50000
SQL: SELECT * FROM detalhes_despesa WHERE municipio = 'tiradentes' AND valor > 50000

Q: "Quais os nomes dos beneficiários que receberam pagamentos de despesas do tipo 'Ordinária' ordenados pelo valor total recebido?"
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.tipo,detalhes_despesa.valor,Ordinária]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.beneficiario from detalhes_despesa where detalhes_despesa.tipo = "Ordinária" order by detalhes_despesa.valor desc
SQL: SELECT beneficiario FROM detalhes_despesa WHERE tipo = 'Ordinária' ORDER BY valor DESC

Q: "Para cada despesa, mostre o número da despesa, valor total e a quantidade de itens associados."
Schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.numero,detalhes_despesa.valor,item_despesa.item]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,item_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.numero , detalhes_despesa.valor , count( item_despesa.item ) from detalhes_despesa group by item_despesa.numero_despesa
SQL: SELECT d.numero, d.valor, COUNT(i.item) FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio GROUP BY d.numero, d.valor

Q: "Quantas despesas não possuem notas fiscais associadas?"
Schema_links: [detalhes_despesa.*,detalhes_despesa.numero = fatura_despesa.numero_despesa,detalhes_despesa.ano = fatura_despesa.ano_despesa,detalhes_despesa.municipio = fatura_despesa.municipio]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,fatura_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select count( detalhes_despesa.* ) from detalhes_despesa where not exists ( select fatura_despesa.* from fatura_despesa where detalhes_despesa.numero = fatura_despesa.numero_despesa and detalhes_despesa.ano = fatura_despesa.ano_despesa and detalhes_despesa.municipio = fatura_despesa.municipio )
SQL: SELECT COUNT(*) FROM detalhes_despesa d WHERE NOT EXISTS (SELECT 1 FROM fatura_despesa f WHERE d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio)

Q: "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,2024,2023]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select distinct detalhes_despesa.municipio from detalhes_despesa where detalhes_despesa.ano = 2024 except select distinct detalhes_despesa.municipio from detalhes_despesa where detalhes_despesa.ano = 2023
SQL: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2024 EXCEPT SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2023

Q: "Qual o município que teve o maior valor total de receitas?"
Schema_links: [receita.municipio,receita.valor]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select receita.municipio from receita order by sum( receita.valor ) desc limit 1
SQL: SELECT municipio FROM receita GROUP BY municipio ORDER BY SUM(valor) DESC LIMIT 1

Q: "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select distinct detalhes_despesa.beneficiario from detalhes_despesa where @.@ > avg( detalhes_despesa.valor )
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE valor > (SELECT AVG(valor) FROM detalhes_despesa)

Q: "Mostre o nome do beneficiário e o valor total das despesas para aqueles que possuem itens com quantidade superior a 100 unidades."
Schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,item_despesa.quantidade,100]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,item_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.beneficiario , sum( detalhes_despesa.valor ) from detalhes_despesa where item_despesa.quantidade > 100 group by detalhes_despesa.beneficiario
SQL: SELECT d.beneficiario, SUM(d.valor) FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio WHERE i.quantidade > 100 GROUP BY d.beneficiario

Q: "Para cada município, mostre o total de despesas e o total de receitas."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,receita.municipio,receita.valor]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,receita].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.municipio , sum( detalhes_despesa.valor ) , sum( receita.valor ) from detalhes_despesa group by receita.municipio
SQL: SELECT d.municipio, SUM(d.valor) AS total_despesas, SUM(r.valor) AS total_receitas FROM detalhes_despesa d JOIN receita r ON d.municipio = r.municipio GROUP BY d.municipio

Q: "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,2023,2024]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select distinct detalhes_despesa.beneficiario from detalhes_despesa where detalhes_despesa.ano = 2023 intersect select distinct detalhes_despesa.beneficiario from detalhes_despesa where detalhes_despesa.ano = 2024
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2023 INTERSECT SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2024

"""
non_nested_route_prompt_template = ChatPromptTemplate(
    [("system", non_nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)

###############################
#       Nested Prompt         #
###############################
nested_route_system_message = """
# Use the intermediate representation and the schema links to generate the SQL queries for each of the questions.

{schemas_info}
{tables_description}
{cities_description}

Q: "Quantas despesas não possuem notas fiscais associadas?"
Schema_links: [detalhes_despesa.*,detalhes_despesa.numero = fatura_despesa.numero_despesa,detalhes_despesa.ano = fatura_despesa.ano_despesa,detalhes_despesa.municipio = fatura_despesa.municipio]
A: Let's think step by step. "Quantas despesas não possuem notas fiscais associadas?" can be solved by knowing the answer to the following sub-question "Quais despesas possuem notas fiscais?".
The SQL query for the sub-question "Quais despesas possuem notas fiscais?" is SELECT numero_despesa, ano_despesa, municipio FROM fatura_despesa
So, the answer to the question "Quantas despesas não possuem notas fiscais associadas?" is =
Intermediate_representation: select count( detalhes_despesa.* ) from detalhes_despesa where not exists ( fatura_despesa.* )
SQL: SELECT COUNT(*) FROM detalhes_despesa d WHERE NOT EXISTS (SELECT 1 FROM fatura_despesa f WHERE d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio)

Q: "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,2024,2023]
A: Let's think step by step. "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023." can be solved by knowing the answer to the following sub-question "Encontre os municípios que tiveram despesas em 2023".
The SQL query for the sub-question "Encontre os municípios que tiveram despesas em 2023" is SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2023
So, the answer to the question "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023." is =
Intermediate_representation: select distinct detalhes_despesa.municipio from detalhes_despesa where detalhes_despesa.ano = 2024 and detalhes_despesa.municipio not in detalhes_despesa.ano = 2023
SQL: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2024 EXCEPT SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = 2023

Q: "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor]
A: Let's think step by step. "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas." can be solved by knowing the answer to the following sub-question "Qual é a média de valor de todas as despesas?".
The SQL query for the sub-question "Qual é a média de valor de todas as despesas?" is SELECT AVG(valor) FROM detalhes_despesa
So, the answer to the question "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas." is =
Intermediate_representation: select distinct detalhes_despesa.beneficiario from detalhes_despesa where @.@ > avg( detalhes_despesa.valor )
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE valor > (SELECT AVG(valor) FROM detalhes_despesa)

Q: "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,2023,2024]
A: Let's think step by step. "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024." can be solved by knowing the answer to the following sub-question "Encontre os beneficiários que aparecem em despesas de 2024".
The SQL query for the sub-question "Encontre os beneficiários que aparecem em despesas de 2024" is SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2024
So, the answer to the question "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024." is =
Intermediate_representation: select distinct detalhes_despesa.beneficiario from detalhes_despesa where detalhes_despesa.ano = 2023 and detalhes_despesa.beneficiario in detalhes_despesa.ano = 2024
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2023 INTERSECT SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = 2024
"""

nested_route_prompt_template = ChatPromptTemplate(
    [("system", nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)

###############################
#   Self Correction Prompt    #
###############################
self_correction_system_message = """
{schemas_info}
{tables_description}
{cities_description}
#### Fix bugs in the bellow SQL for the given question.
###{input}
### Buggy SQL
{sql}
### Fixed SQL
"""
self_correction_prompt_template = ChatPromptTemplate(
    [("system", self_correction_system_message), ("")]
)

class QueryResponse(BaseModel):
    """
    Represents a football player with their details.
    """
    sql_query: str = Field(..., description="The SQL query to retrieve the user information")

class ClassificationResponse(BaseModel):
    """
    Represents the classification of a SQL query.
    """
    label: str = Field(..., description="The classification label of the SQL query")


class State(TypedDict):
    question: str
    messages: Annotated[list, add_messages]
    schemas_info: any
    query: str
    result: any
    error: bool
    error_message: str
    current_attempt: int
    schema_linking_output: str
    question_category: str


class DinKnowledge(AgentInterface):

    MAX_CORRECTION_ATTEMPTS = 3
    
    def _build_graph(self) -> StateGraph:

        graph_builder = StateGraph(State)

        graph_builder.add_node("schema_linking", self.schema_linking)
        graph_builder.add_node("question_classification", self.question_classification)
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
            ["easy_route", "non_nested_route", "nested_route", END]
        )
        graph_builder.add_edge("easy_route", "self_correction")
        graph_builder.add_edge("non_nested_route", "self_correction")
        graph_builder.add_edge("nested_route", "self_correction")
        graph_builder.add_edge("self_correction", "execute_sql")

        graph_builder.add_conditional_edges(
            "execute_sql",
            self.should_run_error_correction,
            ["error_correction", END]
        )

        graph_builder.add_edge("error_correction", "execute_sql")

        return graph_builder

    def schema_linking(self, state: State):

        state["question"] = state['messages'][0].content

        schema_info = get_schemas_info.invoke({})

        response = self.llm.invoke(
            schema_linking_prompt_template.invoke({
                "input": state["question"],
                "schemas_info": schema_info,
                "tables_description": tables_descripion,
                "cities_description": cities_description

            })
        )
        
        state["schema_linking_output"] = response.content
        state["schemas_info"] = schema_info

        self.state = state
        return state
    
    def question_classification(self, state: State):

        llm_structured = self.llm.with_structured_output(ClassificationResponse)

        response = llm_structured.invoke(
            query_classification_prompt_template.invoke({
                "schemas_info": state["schemas_info"],
                "schema_linking_output": state["schema_linking_output"],
                "input": state["question"],
            })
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
        result = execute_sql.invoke({'query': state["query"]})
        if "error" in result:
            state["error"] = True
            state["error_message"] = result["error"]
        state["result"] = result

        self.state = state
        return state

    def easy_route(self, state: State):
        response = self.llm_structured.invoke(
            plan_easy_sql_prompt_template.invoke({
                "input": state["messages"],
                "schemas_info": state["schemas_info"],
                "schema_linking_output": state["schema_linking_output"],
                "tables_description": tables_descripion,
                "cities_description": cities_description
            })
        )

        state["query"] = response.sql_query

        self.state = state
        return state
    
    def non_nested_route(self, state: State):
        response = self.llm_structured.invoke(
            non_nested_route_prompt_template.invoke({
                "input": state["messages"],
                "schema_linking_output": state["schema_linking_output"],
                "schemas_info": state["schemas_info"],
                "tables_description": tables_descripion,
                "cities_description": cities_description
            })
        )

        state["query"] = response.sql_query

        self.state = state
        return state

    def nested_route(self, state: State):
        response = self.llm_structured.invoke(
            nested_route_prompt_template.invoke({
                "input": state["messages"],
                "schema_linking_output": state["schema_linking_output"],
                "schemas_info": state["schemas_info"],
                "tables_description": tables_descripion,
                "cities_description": cities_description
            })
        )

        state["query"] = response.sql_query

        self.state = state
        return state

    def self_correction(self, state: State):
        response = self.llm_structured.invoke(
            self_correction_prompt_template.invoke({
                "sql": state["query"],
                "schemas_info": state["schemas_info"],
                "input": state["messages"],
                "tables_description": tables_descripion,
                "cities_description": cities_description
            })
        )

        state["query"] = response.sql_query

        self.state = state
        return state
    
    def error_correction(self, state: State):
        current_attempt = state.get("correction_attempts", 0)
        state["correction_attempts"] = current_attempt + 1

        response = self.llm_structured.invoke(
            error_correction_prompt_template.invoke({
                "original_sql": state["query"],
                "error_message": state["error_message"],
                "schemas_info": state["schemas_info"],
                "tables_description": tables_descripion,
                "cities_description": cities_description,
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
    
    def _run_core(self, llm: any, state: State):
        pass
        


# agent = DinKnowledge()
# question = "Para cada despesa, mostre o valor total, a quantidade de itens e a quantidade de notas fiscais associadas."
# question = "Quais os 5 municípios com maior valor médio de despesa por beneficiário?"
# question = "Qual o valor total de despensa do municipios de tirandentes no ano de 2024?"
# question = "Classifique as despesas em 'Baixo' (menor que 1000), 'Médio' (entre 1000 e 10000) e 'Alto' (maior que 10000) e conte quantas existem em cada categoria."
# question = "Identifique os beneficiários que representam 80% do valor total de despesas (Princípio de Pareto)."
# agent.run_workflow(question)

# agent.print_graph("din_agent_graph.txt")