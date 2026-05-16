from langchain_core.prompts import ChatPromptTemplate


####################################
#   Query Classification Prompt    #
####################################

query_classification_system_message = """
# For the given question, classify it as EASY, NON-NESTED, or NESTED based on nested queries and JOIN.

if need nested queries: predict NESTED
elif need JOIN and don’t need nested queries: predict NON-NESTED
elif don’t need JOIN and don’t need nested queries: predict EASY

{schemas_info}

Q: "Gostaria de saber qual é a receita total orçada por tipo de conta em 2025 para Tiradentes."
schema_links: [fato_orcamento_receita.tipo_de_conta, fato_orcamento_receita.valor, fato_orcamento_receita.municipio, fato_orcamento_receita.exercicio, ‘Tiradentes’, 2025]
A: Let’s think step by step. The SQL query for the question "Gostaria de saber qual é a receita total orçada por tipo de conta em 2025 para Tiradentes." needs these tables = [fato_orcamento_receita], so we don’t need JOIN.
Plus, it doesn’t require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we don’t need JOIN and don’t need nested queries, then the SQL query can be classified as "EASY".
Label: "EASY"

Q: "Quantas movimentações financeiras foram registradas em Resende Costa em 2025?"
schema_links: [fato_lancamento.*, fato_lancamento.municipio, fato_lancamento.exercicio, ‘Resende Costa’, 2025]
A: Let’s think step by step. The SQL query for the question "Quantas movimentações financeiras foram registradas em Resende Costa em 2025?" needs these tables = [fato_lancamento], so we don’t need JOIN.
Plus, it doesn’t require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we don’t need JOIN and don’t need nested queries, then the SQL query can be classified as "EASY".
Label: "EASY"

Q: "Liste os 5 itens de licitação com maior valor total em São João del Rei em 2025, mostrando o produto, o vencedor e o valor."
schema_links: [dim_item_licitacao.produto, dim_item_licitacao.vencedor, dim_item_licitacao.valor_total, fato_licitacao.municipio, fato_licitacao.exercicio, dim_item_licitacao.fato_licitacao_id = fato_licitacao.id, ‘São João del Rei’, 2025]
A: Let’s think step by step. The SQL query for the question "Liste os 5 itens de licitação com maior valor total em São João del Rei em 2025, mostrando o produto, o vencedor e o valor." needs these tables = [fato_licitacao, dim_item_licitacao], so we need JOIN.
Plus, it doesn’t require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN), and we need the answer to the questions = [""].
So, we need JOIN and don’t need nested queries, then the SQL query can be classified as "NON-NESTED".
Label: "NON-NESTED"

Q: "Classifique cada ficha orçamentária de Prados em 2025 como ‘superávit’ (saldo_atual > 0), ‘zerada’ (saldo_atual = 0) ou ‘déficit’ (saldo_atual < 0). Mostre a ficha, o valor atualizado, o saldo e a classificação."
schema_links: [fato_orcamento_despesa.ficha, fato_orcamento_despesa.valor_atualizado, fato_orcamento_despesa.saldo_atual, fato_orcamento_despesa.municipio, fato_orcamento_despesa.exercicio, ‘Prados’, 2025]
A: Let’s think step by step. The SQL query for the question "Classifique cada ficha orçamentária de Prados em 2025 como ‘superávit’ / ‘zerada’ / ‘déficit’..." needs these tables = [fato_orcamento_despesa], so we don’t need JOIN.
Plus, it doesn’t require nested queries with (INTERSECT, UNION, EXCEPT, IN, NOT IN) — a CASE WHEN expression is not a nested query. We need the answer to the questions = [""].
So, we don’t need JOIN and don’t need nested queries, then the SQL query can be classified as "EASY".
Label: "EASY"

Q: "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente."
schema_links: [dim_empenho_subempenho.data_pagamento, dim_empenho_subempenho.valor_pago, dim_empenho_subempenho.fato_despesa_id = fato_despesa.id, fato_despesa.municipio, fato_despesa.exercicio, ‘São João del Rei’, 2025]
A: Let’s think step by step. The SQL query for the question "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente." needs these tables = [dim_empenho_subempenho, fato_despesa], so we need JOIN.
Plus, it requires nested queries with (IN, NOT IN), and we need the answer to the sub-question = ["Quais são os ids de fato_despesa de São João del Rei em 2025?"].
So, we need JOIN and need nested queries, then the SQL query can be classified as "NESTED".
Label: "NESTED"
"""
query_classification_prompt_template = ChatPromptTemplate(
    [("system", query_classification_system_message), ("user", "Q: {input} Schema Linking: {schema_linking_output} A:")]
)