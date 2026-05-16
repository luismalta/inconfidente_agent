from langchain_core.prompts import ChatPromptTemplate


###############################
#       Nested Prompt         #
###############################
nested_route_system_message = """
# Use the intermediate representation and the schema links to generate the SQL queries for each of the questions.
# NESTED queries require subqueries, CTEs (WITH clause), window functions, or set operations (EXCEPT, INTERSECT, UNION).

{schemas_info}

Q: "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente."
Schema_links: [dim_empenho_subempenho.data_pagamento, dim_empenho_subempenho.valor_pago, dim_empenho_subempenho.fato_despesa_id = fato_despesa.id, fato_despesa.municipio, fato_despesa.exercicio, 'São João del Rei', 2025]
A: Let's think step by step. "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente." can be solved by knowing the answer to the following sub-question "What is the total amount paid per month for São João del Rei in 2025?".
The SQL query for the sub-question "What is the total amount paid per month for São João del Rei in 2025?" is
SELECT EXTRACT(MONTH FROM data_pagamento)::int AS mes, SUM(valor_pago) AS total_pago FROM dim_empenho_subempenho WHERE fato_despesa_id IN (SELECT id FROM fato_despesa WHERE municipio = 'São João del Rei' AND exercicio = 2025) AND data_pagamento IS NOT NULL GROUP BY mes
So, the answer to the question "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente." is =
Intermediate_representation: with mensal as (select extract(month from data_pagamento)::int as mes, sum(valor_pago) as total_pago from dim_empenho_subempenho where fato_despesa_id in (select id from fato_despesa where municipio = 'São João del Rei' and exercicio = 2025) and data_pagamento is not null group by mes) select mes, total_pago, lag(total_pago) over (order by mes) as mes_anterior, total_pago - lag(total_pago) over (order by mes) as variacao from mensal order by mes asc
SQL: WITH mensal AS (SELECT EXTRACT(MONTH FROM data_pagamento)::int AS mes, SUM(valor_pago) AS total_pago FROM dim_empenho_subempenho WHERE fato_despesa_id IN (SELECT id FROM fato_despesa WHERE municipio = 'São João del Rei' AND exercicio = 2025) AND data_pagamento IS NOT NULL GROUP BY mes) SELECT mes, total_pago, LAG(total_pago) OVER (ORDER BY mes) AS mes_anterior, total_pago - LAG(total_pago) OVER (ORDER BY mes) AS variacao FROM mensal ORDER BY mes ASC
"""

nested_route_prompt_template = ChatPromptTemplate(
    [("system", nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
