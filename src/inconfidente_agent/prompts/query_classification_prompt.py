from langchain_core.prompts import ChatPromptTemplate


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