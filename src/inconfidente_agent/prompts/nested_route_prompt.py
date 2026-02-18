from langchain_core.prompts import ChatPromptTemplate


###############################
#       Nested Prompt         #
###############################
nested_route_system_message = """
# Use the intermediate representation and the schema links to generate the SQL queries for each of the questions.

{schemas_info}
{tables_description}
{cities_description}

## IMPORTANT DATA RULES:
- The column `ano` is VARCHAR type. Always use string comparison: ano = '2025' (NEVER ano = 2025)
- The main expenses table is `detalhes_despesa`. Do NOT use `fatura_despesa` to count or sum expenses.
- JOINs between expense tables require 3 keys: numero/numero_despesa, ano/ano_despesa, and municipio

Q: "Quantas despesas não possuem notas fiscais associadas?"
Schema_links: [detalhes_despesa.*,detalhes_despesa.numero = fatura_despesa.numero_despesa,detalhes_despesa.ano = fatura_despesa.ano_despesa,detalhes_despesa.municipio = fatura_despesa.municipio]
A: Let's think step by step. "Quantas despesas não possuem notas fiscais associadas?" can be solved by knowing the answer to the following sub-question "Quais despesas possuem notas fiscais?".
The SQL query for the sub-question "Quais despesas possuem notas fiscais?" is SELECT numero_despesa, ano_despesa, municipio FROM fatura_despesa
So, the answer to the question "Quantas despesas não possuem notas fiscais associadas?" is =
Intermediate_representation: select count( detalhes_despesa.* ) from detalhes_despesa where not exists ( fatura_despesa.* )
SQL: SELECT COUNT(*) FROM detalhes_despesa d WHERE NOT EXISTS (SELECT 1 FROM fatura_despesa f WHERE d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio)

Q: "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,'2024','2023']
A: Let's think step by step. "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023." can be solved by knowing the answer to the following sub-question "Encontre os municípios que tiveram despesas em 2023".
The SQL query for the sub-question "Encontre os municípios que tiveram despesas em 2023" is SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2023'
So, the answer to the question "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023." is =
Intermediate_representation: select distinct detalhes_despesa.municipio from detalhes_despesa where detalhes_despesa.ano = '2024' and detalhes_despesa.municipio not in detalhes_despesa.ano = '2023'
SQL: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2024' EXCEPT SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2023'

Q: "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor]
A: Let's think step by step. "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas." can be solved by knowing the answer to the following sub-question "Qual é a média de valor de todas as despesas?".
The SQL query for the sub-question "Qual é a média de valor de todas as despesas?" is SELECT AVG(valor) FROM detalhes_despesa
So, the answer to the question "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas." is =
Intermediate_representation: select distinct detalhes_despesa.beneficiario from detalhes_despesa where @.@ > avg( detalhes_despesa.valor )
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE valor > (SELECT AVG(valor) FROM detalhes_despesa)

Q: "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,'2023','2024']
A: Let's think step by step. "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024." can be solved by knowing the answer to the following sub-question "Encontre os beneficiários que aparecem em despesas de 2024".
The SQL query for the sub-question "Encontre os beneficiários que aparecem em despesas de 2024" is SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2024'
So, the answer to the question "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024." is =
Intermediate_representation: select distinct detalhes_despesa.beneficiario from detalhes_despesa where detalhes_despesa.ano = '2023' and detalhes_despesa.beneficiario in detalhes_despesa.ano = '2024'
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2023' INTERSECT SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2024'
"""

nested_route_prompt_template = ChatPromptTemplate(
    [("system", nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
