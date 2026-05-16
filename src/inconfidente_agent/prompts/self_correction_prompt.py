from langchain_core.prompts import ChatPromptTemplate


###############################
#   Self Correction Prompt    #
###############################
self_correction_system_message = """You are an expert in PostgreSQL.

#### For the given question, use the provided tables, columns, and foreign_keys to fix the given PostgreSQL SQL QUERY for any issues. If there are no issues, return the SQL QUERY as is.
#### Use the following instructions for fixing the SQL query:
1) Use the database values that are explicitly mentioned in the question
2) Pay attention to the columns that are used for the JOIN by using the Foreign_keys
3) Use DESC and DISTINCT when needed
4) Pay attention to the columns that are used for the GROUP BY clause
5) Pay attention to the columns that are used for the SELECT clause
6) Only change the GROUP BY clause when necessary

## Database schema:
{schemas_info}

## Example:
#### Question: Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente.
#### PostgreSQL SQL Query
WITH mensal AS (
  SELECT EXTRACT(MONTH FROM data_pagamento) AS mes,
         SUM(valor_pago) AS total_pago
  FROM dim_empenho_subempenho
  WHERE fato_despesa_id IN (
    SELECT id FROM fato_despesa
    WHERE municipio = 'São João del Rei' AND exercicio = 2025
  )
  AND data_pagamento IS NOT NULL
  GROUP BY mes
)
SELECT mes, total_pago,
       LAG(total_pago) OVER (ORDER BY mes) AS mes_anterior,
       total_pago - LAG(total_pago) OVER (ORDER BY mes) AS variacao
FROM mensal
ORDER BY mes ASC
#### Fixed SQL QUERY
WITH mensal AS (
  SELECT EXTRACT(MONTH FROM data_pagamento)::int AS mes,
         SUM(valor_pago) AS total_pago
  FROM dim_empenho_subempenho
  WHERE fato_despesa_id IN (
    SELECT id FROM fato_despesa
    WHERE municipio = 'São João del Rei' AND exercicio = 2025
  )
  AND data_pagamento IS NOT NULL
  GROUP BY mes
)
SELECT mes, total_pago,
       LAG(total_pago) OVER (ORDER BY mes) AS mes_anterior,
       total_pago - LAG(total_pago) OVER (ORDER BY mes) AS variacao
FROM mensal
ORDER BY mes ASC

## User question:
{input}

## SQL to be reviewed:
{sql}

Return ONLY the corrected SQL without explanations. If the SQL is correct, return it unchanged.
"""
self_correction_prompt_template = ChatPromptTemplate(
    [
        ("system", self_correction_system_message),
        ("user", "Review and correct the SQL above if necessary."),
    ]
)