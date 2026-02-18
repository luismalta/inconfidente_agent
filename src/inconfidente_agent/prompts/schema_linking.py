from langchain_core.prompts import ChatPromptTemplate


##############################
#   Schema linking Prompt    #
##############################

schema_linking_system_message = """
Find the schema_links for generating SQL queries to the question based on the database schema
and Foreign keys.

{schemas_info}
{tables_description}
{cities_description}

## IMPORTANT DATA RULES:
- The column `ano` is VARCHAR type. Always use string comparison: ano = '2025' (NEVER ano = 2025)
- The main expenses table is `detalhes_despesa`. Do NOT use `fatura_despesa` to count or sum expenses.
- JOINs between expense tables require 3 keys: numero/numero_despesa, ano/ano_despesa, and municipio
- City names in the database use readable form (e.g., 'Tiradentes', 'São Tiago', 'Santa Cruz de Minas')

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
