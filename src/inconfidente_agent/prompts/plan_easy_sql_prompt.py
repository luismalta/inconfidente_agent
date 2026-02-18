from langchain_core.prompts import ChatPromptTemplate


##############################
#     Plan Easy SQL Prompt   #
##############################

plan_easy_sql_system_message = """
# Use the schema links to generate the SQL queries for each of the questions.

{schemas_info}
{tables_description}
{cities_description}

## IMPORTANT DATA RULES:
- The column `ano` is VARCHAR type. Always use string comparison: ano = '2025' (NEVER ano = 2025)
- The main expenses table is `detalhes_despesa`. Do NOT use `fatura_despesa` to count or sum expenses.
- JOINs between expense tables require 3 keys: numero/numero_despesa, ano/ano_despesa, and municipio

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
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,'2024','2023']
SQL: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2024' EXCEPT SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2023'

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
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,'2023','2024']
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2023' INTERSECT SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2024'

"""
plan_easy_sql_prompt_template = ChatPromptTemplate(
    [("system", plan_easy_sql_system_message), ("user", "Q: {input} Schema_links: {schema_linking_output} SQL:")]
)