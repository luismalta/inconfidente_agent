from langchain_core.prompts import ChatPromptTemplate


##############################
#     Plan Easy SQL Prompt   #
##############################

plan_easy_sql_system_message = """
# Use the schema links to generate the SQL queries for each of the questions.
# EASY queries use a single table, no JOINs, no subqueries, no set operations.

{schemas_info}
{tables_description}
{cities_description}

## IMPORTANT DATA RULES:
- The column `ano` is VARCHAR type. Always use string comparison: ano = '2025' (NEVER ano = 2025)
- The main expenses table is `detalhes_despesa`. Do NOT use `fatura_despesa` to count or sum expenses.
- The `funcao` column values start with a code (e.g., '10 - SAÚDE'). Use LIKE '10%' to filter by function.
- The `tipo` column values are: 'EE - Empenho Estimativo', 'EG - Empenho Global', 'EO - Empenho Ordinário', 'OP - Ordem de Pagamento'. Use LIKE 'EO%' to filter.

Q: "Liste as despesas do município de Tiradentes com valor superior a 50 mil reais."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,Tiradentes,50000]
SQL: SELECT * FROM detalhes_despesa WHERE municipio = 'Tiradentes' AND valor > 50000

Q: "Quais os nomes dos beneficiários que receberam pagamentos de despesas do tipo Ordinário ordenados pelo valor total recebido?"
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.tipo,detalhes_despesa.valor]
SQL: SELECT beneficiario, SUM(valor) as total FROM detalhes_despesa WHERE tipo LIKE 'EO%' GROUP BY beneficiario ORDER BY total DESC

Q: "Qual o município que teve o maior valor total de receitas?"
Schema_links: [receita.municipio,receita.valor]
SQL: SELECT municipio FROM receita GROUP BY municipio ORDER BY SUM(valor) DESC LIMIT 1

Q: "Quantas despesas foram registradas no ano de 2025?"
Schema_links: [detalhes_despesa.ano,'2025']
SQL: SELECT COUNT(*) FROM detalhes_despesa WHERE ano = '2025'

Q: "Qual o valor médio dos itens de despesa de São Tiago?"
Schema_links: [item_despesa.total,item_despesa.municipio,'São Tiago']
SQL: SELECT AVG(total) FROM item_despesa WHERE municipio = 'São Tiago'

Q: "Quantas despesas foram pagas no município de Prados?"
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.data_pagamento,'Prados']
SQL: SELECT COUNT(*) FROM detalhes_despesa WHERE municipio = 'Prados' AND data_pagamento IS NOT NULL

Q: "Qual o total de despesas na função de educação por município em 2025? Mostre os 5 maiores."
Schema_links: [detalhes_despesa.funcao,detalhes_despesa.municipio,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
SQL: SELECT municipio, SUM(valor) as total FROM detalhes_despesa WHERE ano = '2025' AND funcao LIKE '12%' GROUP BY municipio ORDER BY total DESC LIMIT 5

Q: "Classifique as despesas em 'Baixo' (menor que 1000), 'Médio' (entre 1000 e 10000) e 'Alto' (maior que 10000) e conte quantas existem em cada categoria."
Schema_links: [detalhes_despesa.valor,1000,10000]
SQL: SELECT CASE WHEN valor < 1000 THEN 'Baixo' WHEN valor BETWEEN 1000 AND 10000 THEN 'Médio' ELSE 'Alto' END as categoria, COUNT(*) as quantidade, SUM(valor) as valor_total FROM detalhes_despesa GROUP BY categoria ORDER BY valor_total DESC

"""
plan_easy_sql_prompt_template = ChatPromptTemplate(
    [("system", plan_easy_sql_system_message), ("user", "Q: {input} Schema_links: {schema_linking_output} SQL:")]
)
