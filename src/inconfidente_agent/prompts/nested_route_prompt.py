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

Q: "Liste o item de maior valor total de cada licitação em 2025, mostrando o produto e o vencedor."
Schema_links: [dim_item_licitacao.produto, dim_item_licitacao.vencedor, dim_item_licitacao.valor_total, dim_item_licitacao.fato_licitacao_id = fato_licitacao.id, fato_licitacao.exercicio, 2025]
A: Let's think step by step. "Liste o item de maior valor total de cada licitação em 2025, mostrando o produto e o vencedor." can be solved by knowing the answer to the following sub-question "Ranking dos itens dentro de cada licitação por valor_total decrescente.".
The SQL query for the sub-question "Ranking dos itens dentro de cada licitação por valor_total decrescente." is
SELECT l.id AS licitacao_id, i.produto, i.vencedor, i.valor_total, ROW_NUMBER() OVER (PARTITION BY l.id ORDER BY i.valor_total DESC NULLS LAST) AS rn FROM dim_item_licitacao i INNER JOIN fato_licitacao l ON i.fato_licitacao_id = l.id WHERE l.exercicio = 2025
So, the answer to the question "Liste o item de maior valor total de cada licitação em 2025, mostrando o produto e o vencedor." is =
Intermediate_representation: with ranked as (select l.id as licitacao_id, i.produto, i.vencedor, i.valor_total, row_number() over (partition by l.id order by i.valor_total desc nulls last) as rn from dim_item_licitacao i inner join fato_licitacao l on i.fato_licitacao_id = l.id where l.exercicio = 2025) select licitacao_id, produto, vencedor, valor_total from ranked where rn = 1 order by valor_total desc nulls last
SQL: WITH ranked AS (SELECT l.id AS licitacao_id, i.produto, i.vencedor, i.valor_total, ROW_NUMBER() OVER (PARTITION BY l.id ORDER BY i.valor_total DESC NULLS LAST) AS rn FROM dim_item_licitacao i INNER JOIN fato_licitacao l ON i.fato_licitacao_id = l.id WHERE l.exercicio = 2025) SELECT licitacao_id, produto, vencedor, valor_total FROM ranked WHERE rn = 1 ORDER BY valor_total DESC NULLS LAST

Q: "Para cada município, mostre o total empenhado e o total efetivamente pago em 2025 e a diferença entre eles."
Schema_links: [fato_despesa.municipio, fato_despesa.valor, fato_despesa.exercicio, dim_empenho_subempenho.valor_pago, dim_empenho_subempenho.fato_despesa_id = fato_despesa.id, 2025]
A: Let's think step by step. "Para cada município, mostre o total empenhado e o total efetivamente pago em 2025 e a diferença entre eles." can be solved by knowing the answer to two sub-questions: "Total empenhado por município em 2025" e "Total pago por município em 2025".
The SQL query for "Total empenhado por município em 2025" is
SELECT municipio, SUM(valor) AS empenhado FROM fato_despesa WHERE exercicio = 2025 GROUP BY municipio
The SQL query for "Total pago por município em 2025" is
SELECT f.municipio, SUM(e.valor_pago) AS pago FROM dim_empenho_subempenho e INNER JOIN fato_despesa f ON e.fato_despesa_id = f.id WHERE f.exercicio = 2025 GROUP BY f.municipio
So, the answer to the question "Para cada município, mostre o total empenhado e o total efetivamente pago em 2025 e a diferença entre eles." is =
Intermediate_representation: with emp as (select municipio, sum(valor) as empenhado from fato_despesa where exercicio = 2025 group by municipio), pago as (select f.municipio, sum(e.valor_pago) as pago from dim_empenho_subempenho e inner join fato_despesa f on e.fato_despesa_id = f.id where f.exercicio = 2025 group by f.municipio) select emp.municipio, emp.empenhado, pago.pago, emp.empenhado - pago.pago as diferenca from emp inner join pago on emp.municipio = pago.municipio order by diferenca desc
SQL: WITH emp AS (SELECT municipio, SUM(valor) AS empenhado FROM fato_despesa WHERE exercicio = 2025 GROUP BY municipio), pago AS (SELECT f.municipio, SUM(e.valor_pago) AS pago FROM dim_empenho_subempenho e INNER JOIN fato_despesa f ON e.fato_despesa_id = f.id WHERE f.exercicio = 2025 GROUP BY f.municipio) SELECT emp.municipio, emp.empenhado, pago.pago, emp.empenhado - pago.pago AS diferenca FROM emp INNER JOIN pago ON emp.municipio = pago.municipio ORDER BY diferenca DESC
"""

nested_route_prompt_template = ChatPromptTemplate(
    [("system", nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
