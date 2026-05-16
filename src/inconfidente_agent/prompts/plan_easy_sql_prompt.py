from langchain_core.prompts import ChatPromptTemplate


##############################
#     Plan Easy SQL Prompt   #
##############################

plan_easy_sql_system_message = """
# Use the schema links to generate the SQL queries for each of the questions.

{schemas_info}

Q: "Gostaria de saber qual é a receita total orçada por tipo de conta em 2025 para Tiradentes."
Schema_links: [fato_orcamento_receita.tipo_de_conta, fato_orcamento_receita.valor, fato_orcamento_receita.municipio, fato_orcamento_receita.exercicio, 'Tiradentes', 2025]
SQL: SELECT tipo_de_conta, SUM(valor) AS total FROM fato_orcamento_receita WHERE municipio = 'Tiradentes' AND exercicio = 2025 GROUP BY tipo_de_conta ORDER BY total DESC, tipo_de_conta ASC

Q: "Quantas movimentações financeiras foram registradas em Resende Costa em 2025?"
Schema_links: [fato_lancamento.*, fato_lancamento.municipio, fato_lancamento.exercicio, 'Resende Costa', 2025]
SQL: SELECT COUNT(*) AS total_lancamentos FROM fato_lancamento WHERE municipio = 'Resende Costa' AND exercicio = 2025

Q: "Classifique cada ficha orçamentária de Prados em 2025 como 'superávit' (saldo_atual > 0), 'zerada' (saldo_atual = 0) ou 'déficit' (saldo_atual < 0). Mostre a ficha, o valor atualizado, o saldo e a classificação."
Schema_links: [fato_orcamento_despesa.ficha, fato_orcamento_despesa.valor_atualizado, fato_orcamento_despesa.saldo_atual, fato_orcamento_despesa.municipio, fato_orcamento_despesa.exercicio, 'Prados', 2025]
SQL: SELECT ficha, valor_atualizado, saldo_atual, CASE WHEN saldo_atual > 0 THEN 'superávit' WHEN saldo_atual = 0 THEN 'zerada' ELSE 'déficit' END AS classificacao FROM fato_orcamento_despesa WHERE municipio = 'Prados' AND exercicio = 2025 ORDER BY saldo_atual ASC, ficha ASC
"""
plan_easy_sql_prompt_template = ChatPromptTemplate(
    [("system", plan_easy_sql_system_message), ("user", "Q: {input} Schema_links: {schema_linking_output} SQL:")]
)
