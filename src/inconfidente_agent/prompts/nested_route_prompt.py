from langchain_core.prompts import ChatPromptTemplate


###############################
#       Nested Prompt         #
###############################
nested_route_system_message = """
# Use the intermediate representation and the schema links to generate the SQL queries for each of the questions.
# NESTED queries require subqueries, CTEs (WITH clause), window functions, or set operations (EXCEPT, INTERSECT, UNION).

{schemas_info}
{tables_description}
{cities_description}

## IMPORTANT DATA RULES:
- The column `ano` is VARCHAR type. Always use string comparison: ano = '2025' (NEVER ano = 2025)
- The main expenses table is `detalhes_despesa`. Do NOT use `fatura_despesa` to count or sum expenses.
- JOINs between expense tables require 3 keys: numero/numero_despesa, ano/ano_despesa, and municipio
- The `funcao` column values start with a code (e.g., '10 - SAÚDE'). Use LIKE '10%' to filter by function.
- The `tipo` column values are: 'EE - Empenho Estimativo', 'EG - Empenho Global', 'EO - Empenho Ordinário', 'OP - Ordem de Pagamento'. Use LIKE 'EO%' to filter.

Q: "Quantas despesas não possuem notas fiscais associadas?"
Schema_links: [detalhes_despesa.*,detalhes_despesa.numero = fatura_despesa.numero_despesa,detalhes_despesa.ano = fatura_despesa.ano_despesa,detalhes_despesa.municipio = fatura_despesa.municipio]
A: Let's think step by step. "Quantas despesas não possuem notas fiscais associadas?" can be solved by knowing the answer to the following sub-question "Quais despesas possuem notas fiscais?".
The SQL query for the sub-question "Quais despesas possuem notas fiscais?" is SELECT numero_despesa, ano_despesa, municipio FROM fatura_despesa
So, the answer to the question "Quantas despesas não possuem notas fiscais associadas?" is =
Intermediate_representation: select count(*) from detalhes_despesa where not exists (select 1 from fatura_despesa where detalhes_despesa.numero = fatura_despesa.numero_despesa and detalhes_despesa.ano = fatura_despesa.ano_despesa and detalhes_despesa.municipio = fatura_despesa.municipio)
SQL: SELECT COUNT(*) FROM detalhes_despesa d WHERE NOT EXISTS (SELECT 1 FROM fatura_despesa f WHERE d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio)

Q: "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.ano,'2024','2023']
A: Let's think step by step. "Encontre os municípios que tiveram despesas em 2024 mas não tiveram despesas em 2023." can be solved by using EXCEPT to get the set difference.
The SQL for municipalities with expenses in 2023 is: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2023'
So, the answer uses EXCEPT to remove 2023 municipalities from 2024 municipalities.
Intermediate_representation: select distinct municipio from detalhes_despesa where ano = '2024' except select distinct municipio from detalhes_despesa where ano = '2023'
SQL: SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2024' EXCEPT SELECT DISTINCT municipio FROM detalhes_despesa WHERE ano = '2023'

Q: "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor]
A: Let's think step by step. "Liste os beneficiários que receberam despesas com valor acima da média de todas as despesas." can be solved by knowing the answer to the following sub-question "Qual é a média de valor de todas as despesas?".
The SQL query for the sub-question is SELECT AVG(valor) FROM detalhes_despesa
So, the answer uses a subquery in the WHERE clause to compare against the average.
Intermediate_representation: select distinct beneficiario from detalhes_despesa where valor > (select avg(valor) from detalhes_despesa)
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE valor > (SELECT AVG(valor) FROM detalhes_despesa)

Q: "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.ano,'2023','2024']
A: Let's think step by step. "Encontre os beneficiários que aparecem tanto em despesas de 2023 quanto em despesas de 2024." can be solved by using INTERSECT.
The SQL for beneficiaries in 2024 is: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2024'
So, the answer uses INTERSECT to find beneficiaries present in both years.
Intermediate_representation: select distinct beneficiario from detalhes_despesa where ano = '2023' intersect select distinct beneficiario from detalhes_despesa where ano = '2024'
SQL: SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2023' INTERSECT SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2024'

Q: "Para cada município, qual é o beneficiário com maior número de despesas em 2025?"
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires ranking beneficiaries within each municipality using a window function ROW_NUMBER() OVER (PARTITION BY municipio).
First, count expenses per beneficiary per municipality. Then, use ROW_NUMBER to rank them. Finally, filter for rank = 1.
Intermediate_representation: with ranked as (select municipio, beneficiario, count(*) as total, row_number() over (partition by municipio order by count(*) desc) as rn from detalhes_despesa where ano = '2025' group by municipio, beneficiario) select municipio, beneficiario, total from ranked where rn = 1
SQL: SELECT municipio, beneficiario, total_despesas FROM (SELECT municipio, beneficiario, COUNT(*) as total_despesas, ROW_NUMBER() OVER (PARTITION BY municipio ORDER BY COUNT(*) DESC) as rn FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio, beneficiario) ranked WHERE rn = 1 ORDER BY total_despesas DESC

Q: "Para cada município em 2025, identifique o trimestre com maior valor de despesa."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,detalhes_despesa.data_empenho,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires a CTE to calculate quarterly totals, then ROW_NUMBER to pick the top quarter per municipality.
First, use CASE with EXTRACT(MONTH) to assign trimester. Then, aggregate by municipality and trimester. Then, rank with ROW_NUMBER.
Intermediate_representation: with trimestral as (select municipio, case when extract(month from data_empenho) between 1 and 3 then 1 when extract(month from data_empenho) between 4 and 6 then 2 when extract(month from data_empenho) between 7 and 9 then 3 else 4 end as trimestre, sum(valor) as valor_total from detalhes_despesa where ano = '2025' and data_empenho is not null group by municipio, trimestre), ranked as (select *, row_number() over (partition by municipio order by valor_total desc) as rn from trimestral) select municipio, trimestre, valor_total from ranked where rn = 1
SQL: WITH trimestral AS (SELECT municipio, CASE WHEN EXTRACT(MONTH FROM data_empenho) BETWEEN 1 AND 3 THEN 1 WHEN EXTRACT(MONTH FROM data_empenho) BETWEEN 4 AND 6 THEN 2 WHEN EXTRACT(MONTH FROM data_empenho) BETWEEN 7 AND 9 THEN 3 ELSE 4 END as trimestre, SUM(valor) as valor_total FROM detalhes_despesa WHERE ano = '2025' AND data_empenho IS NOT NULL GROUP BY municipio, trimestre), ranked AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY municipio ORDER BY valor_total DESC) as rn FROM trimestral) SELECT municipio, trimestre, valor_total FROM ranked WHERE rn = 1 ORDER BY valor_total DESC

Q: "Crie um resumo financeiro de Tiradentes em 2025, incluindo receita total, despesa total e número de beneficiários distintos."
Schema_links: [receita.valor,detalhes_despesa.valor,detalhes_despesa.beneficiario,detalhes_despesa.municipio,detalhes_despesa.ano,'Tiradentes','2025']
A: Let's think step by step. This requires multiple scalar subqueries, each calculating one metric: receita total from receita table, despesa total and distinct beneficiaries from detalhes_despesa.
Intermediate_representation: select 'Tiradentes', (select sum(valor) from receita where municipio = 'Tiradentes' and extract(year from data) = 2025), (select sum(valor) from detalhes_despesa where municipio = 'Tiradentes' and ano = '2025'), (select count(distinct beneficiario) from detalhes_despesa where municipio = 'Tiradentes' and ano = '2025')
SQL: SELECT 'Tiradentes' as municipio, (SELECT SUM(valor) FROM receita WHERE municipio = 'Tiradentes' AND EXTRACT(YEAR FROM data) = 2025) as receita_total, (SELECT SUM(valor) FROM detalhes_despesa WHERE municipio = 'Tiradentes' AND ano = '2025') as despesa_total, (SELECT COUNT(DISTINCT beneficiario) FROM detalhes_despesa WHERE municipio = 'Tiradentes' AND ano = '2025') as total_beneficiarios

Q: "Qual categoria econômica possui despesas em todos os municípios em 2025?"
Schema_links: [detalhes_despesa.categoria_economica,detalhes_despesa.municipio,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires HAVING with a subquery. Count distinct municipalities per category and compare with the total number of distinct municipalities.
The sub-question is: "How many distinct municipalities exist in 2025?" → SELECT COUNT(DISTINCT municipio) FROM detalhes_despesa WHERE ano = '2025'
Intermediate_representation: select categoria_economica from detalhes_despesa where ano = '2025' group by categoria_economica having count(distinct municipio) = (select count(distinct municipio) from detalhes_despesa where ano = '2025')
SQL: SELECT categoria_economica, COUNT(DISTINCT municipio) as qtd_municipios FROM detalhes_despesa WHERE ano = '2025' GROUP BY categoria_economica HAVING COUNT(DISTINCT municipio) = (SELECT COUNT(DISTINCT municipio) FROM detalhes_despesa WHERE ano = '2025')

Q: "Para cada município, qual o beneficiário que recebeu a maior despesa individual em 2025?"
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
A: Let's think step by step. This uses PostgreSQL's DISTINCT ON to get the first row per group after ordering.
Intermediate_representation: select distinct on (municipio) municipio, beneficiario, valor from detalhes_despesa where ano = '2025' order by municipio, valor desc
SQL: SELECT DISTINCT ON (municipio) municipio, beneficiario, valor FROM detalhes_despesa WHERE ano = '2025' ORDER BY municipio, valor DESC

Q: "Compare receita e despesa total por município em 2025, incluindo municípios sem receita ou sem despesa."
Schema_links: [receita.valor,detalhes_despesa.valor,receita.municipio,detalhes_despesa.municipio,'2025']
A: Let's think step by step. This requires separate subqueries for receita and despesa aggregation, then a FULL OUTER JOIN to include all municipalities from both sides.
Intermediate_representation: select coalesce(d.municipio, r.municipio), coalesce(r.total_receita, 0), coalesce(d.total_despesa, 0) from (select municipio, sum(valor) as total_despesa from detalhes_despesa where ano = '2025' group by municipio) d full outer join (select municipio, sum(valor) as total_receita from receita where extract(year from data) = 2025 group by municipio) r on d.municipio = r.municipio
SQL: SELECT COALESCE(d.municipio, r.municipio) as municipio, COALESCE(r.total_receita, 0) as total_receita, COALESCE(d.total_despesa, 0) as total_despesa FROM (SELECT municipio, SUM(valor) as total_despesa FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio) d FULL OUTER JOIN (SELECT municipio, SUM(valor) as total_receita FROM receita WHERE EXTRACT(YEAR FROM data) = 2025 GROUP BY municipio) r ON d.municipio = r.municipio

Q: "Identifique os beneficiários que representam 80% do gasto total de despesas em 2025."
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires cumulative SUM() OVER ordered by valor_total DESC to find the 80% cutoff. First aggregate by beneficiario, then compute cumulative sum with a window function.
Intermediate_representation: with vals as (select beneficiario, sum(valor) as valor_total from detalhes_despesa where ano = '2025' group by beneficiario), acum as (select *, sum(valor_total) over (order by valor_total desc) as acumulado, sum(valor_total) over () as total_geral from vals) select beneficiario, valor_total, acumulado from acum where acumulado <= 0.8 * total_geral
SQL: WITH beneficiario_valores AS (SELECT beneficiario, SUM(valor) as valor_total FROM detalhes_despesa WHERE ano = '2025' GROUP BY beneficiario), acumulado AS (SELECT beneficiario, valor_total, SUM(valor_total) OVER (ORDER BY valor_total DESC) as acumulado, SUM(valor_total) OVER () as total_geral FROM beneficiario_valores) SELECT beneficiario, valor_total, acumulado, ROUND((100.0 * acumulado / total_geral)::numeric, 2) as pct_acumulado FROM acumulado WHERE acumulado <= 0.8 * total_geral ORDER BY valor_total DESC

Q: "Para cada mês de 2025, mostre os 3 municípios com maior valor total de despesas, incluindo o ranking."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,detalhes_despesa.data_empenho,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires RANK() OVER (PARTITION BY month) to rank municipalities within each month. Unlike ROW_NUMBER, RANK allows ties (two municipalities with the same total get the same rank).
First, aggregate by month and municipality. Then, use RANK to rank them. Finally, filter for ranking <= 3.
Intermediate_representation: select mes, municipio, valor_total, ranking from (select extract(month from data_empenho) as mes, municipio, sum(valor) as valor_total, rank() over (partition by extract(month from data_empenho) order by sum(valor) desc) as ranking from detalhes_despesa where ano = '2025' and data_empenho is not null group by mes, municipio) ranked where ranking <= 3
SQL: SELECT mes, municipio, valor_total, ranking FROM (SELECT EXTRACT(MONTH FROM data_empenho) as mes, municipio, SUM(valor) as valor_total, RANK() OVER (PARTITION BY EXTRACT(MONTH FROM data_empenho) ORDER BY SUM(valor) DESC) as ranking FROM detalhes_despesa WHERE ano = '2025' AND data_empenho IS NOT NULL GROUP BY EXTRACT(MONTH FROM data_empenho), municipio) ranked WHERE ranking <= 3 ORDER BY mes, ranking

Q: "Qual o percentual de participação de cada função no total de despesas de cada município em 2025? Mostre apenas funções com participação acima de 10%."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.funcao,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires SUM(SUM(valor)) OVER (PARTITION BY municipio) to compute the municipality total alongside the per-function detail in a single aggregation.
First, GROUP BY municipio, funcao with SUM(valor). Use SUM(SUM(valor)) OVER (PARTITION BY municipio) as a window to get the municipality total. Then filter where the share exceeds 10%.
Intermediate_representation: with despesas_funcao as (select municipio, funcao, sum(valor) as valor_funcao, sum(sum(valor)) over (partition by municipio) as total_municipio from detalhes_despesa where ano = '2025' group by municipio, funcao) select municipio, funcao, valor_funcao, round((valor_funcao / total_municipio * 100)::numeric, 2) as percentual from despesas_funcao where valor_funcao / total_municipio > 0.10
SQL: WITH despesas_funcao AS (SELECT municipio, funcao, SUM(valor) as valor_funcao, SUM(SUM(valor)) OVER (PARTITION BY municipio) as total_municipio FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio, funcao) SELECT municipio, funcao, valor_funcao, ROUND((valor_funcao / total_municipio * 100)::numeric, 2) as percentual FROM despesas_funcao WHERE valor_funcao / total_municipio > 0.10 ORDER BY municipio, percentual DESC

Q: "Identifique as despesas de 2025 com valor mais de 3 desvios padrão acima da média do respectivo município. Mostre o z-score das 10 maiores anomalias."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,detalhes_despesa.numero,detalhes_despesa.beneficiario,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires computing statistics (AVG, STDDEV) per municipality in a CTE, then JOINing back to the original data to calculate z-scores. Use NULLIF(desvio, 0) to avoid division by zero.
Intermediate_representation: with stats as (select municipio, avg(valor) as media, stddev(valor) as desvio from detalhes_despesa where ano = '2025' group by municipio) select d.municipio, d.numero, d.beneficiario, d.valor, round(((d.valor - s.media) / nullif(s.desvio, 0))::numeric, 2) as z_score from detalhes_despesa d join stats s on d.municipio = s.municipio where d.ano = '2025' and (d.valor - s.media) / nullif(s.desvio, 0) > 3 order by z_score desc limit 10
SQL: WITH stats AS (SELECT municipio, AVG(valor) as media, STDDEV(valor) as desvio FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio) SELECT d.municipio, d.numero, d.beneficiario, d.valor, ROUND(((d.valor - s.media) / NULLIF(s.desvio, 0))::numeric, 2) as z_score FROM detalhes_despesa d JOIN stats s ON d.municipio = s.municipio WHERE d.ano = '2025' AND (d.valor - s.media) / NULLIF(s.desvio, 0) > 3 ORDER BY z_score DESC LIMIT 10

Q: "Calcule o índice de concentração HHI (Herfindahl-Hirschman) das despesas por beneficiário para cada município em 2025. Mostre os 10 municípios com maior concentração."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
A: Let's think step by step. The HHI is calculated as the sum of squared market shares. This requires SUM(SUM(valor)) OVER (PARTITION BY municipio) to get the municipality total alongside per-beneficiary aggregation, then POWER(share * 100, 2) to compute squared shares.
Intermediate_representation: with market_share as (select municipio, beneficiario, sum(valor) as valor_beneficiario, sum(sum(valor)) over (partition by municipio) as total_municipio from detalhes_despesa where ano = '2025' group by municipio, beneficiario) select municipio, round(sum(power(valor_beneficiario / nullif(total_municipio, 0) * 100, 2))::numeric, 2) as hhi, count(distinct beneficiario) as total_beneficiarios from market_share group by municipio order by hhi desc limit 10
SQL: WITH market_share AS (SELECT municipio, beneficiario, SUM(valor) as valor_beneficiario, SUM(SUM(valor)) OVER (PARTITION BY municipio) as total_municipio FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio, beneficiario) SELECT municipio, ROUND(SUM(POWER(valor_beneficiario / NULLIF(total_municipio, 0) * 100, 2))::numeric, 2) as hhi, COUNT(DISTINCT beneficiario) as total_beneficiarios FROM market_share GROUP BY municipio ORDER BY hhi DESC LIMIT 10

Q: "Para cada município em 2025, identifique a função com maior e menor valor total de despesa."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.funcao,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires two ROW_NUMBER() rankings with different ORDER directions (DESC for max, ASC for min) within each municipality, then a self-JOIN to combine the results.
First, aggregate by municipio and funcao. Then, assign ROW_NUMBER for both orderings. Finally, JOIN the CTE to itself to pair max and min rows.
Intermediate_representation: with totais as (select municipio, funcao, sum(valor) as valor_total from detalhes_despesa where ano = '2025' group by municipio, funcao), ranked as (select municipio, funcao, valor_total, row_number() over (partition by municipio order by valor_total desc) as rn_max, row_number() over (partition by municipio order by valor_total asc) as rn_min from totais) select r1.municipio, r1.funcao as funcao_maior, r1.valor_total as valor_maior, r2.funcao as funcao_menor, r2.valor_total as valor_menor from ranked r1 join ranked r2 on r1.municipio = r2.municipio and r2.rn_min = 1 where r1.rn_max = 1
SQL: WITH totais AS (SELECT municipio, funcao, SUM(valor) as valor_total FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio, funcao), ranked AS (SELECT municipio, funcao, valor_total, ROW_NUMBER() OVER (PARTITION BY municipio ORDER BY valor_total DESC) as rn_max, ROW_NUMBER() OVER (PARTITION BY municipio ORDER BY valor_total ASC) as rn_min FROM totais) SELECT r1.municipio, r1.funcao as funcao_maior, r1.valor_total as valor_maior, r2.funcao as funcao_menor, r2.valor_total as valor_menor FROM ranked r1 JOIN ranked r2 ON r1.municipio = r2.municipio AND r2.rn_min = 1 WHERE r1.rn_max = 1 ORDER BY r1.valor_total DESC

Q: "Mostre a evolução mensal das despesas de Tiradentes em 2025, incluindo o valor do mês anterior e o percentual de variação."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,detalhes_despesa.data_empenho,detalhes_despesa.ano,'Tiradentes','2025']
A: Let's think step by step. This requires LAG(valor, 1) OVER (ORDER BY mes) to access the previous month's value. First, aggregate monthly totals in a CTE. Then, use LAG to get the prior month and compute the percentage change. Use NULLIF to avoid division by zero when there is no previous month.
Intermediate_representation: with mensal as (select extract(month from data_empenho) as mes, sum(valor) as valor_mensal from detalhes_despesa where municipio = 'Tiradentes' and ano = '2025' and data_empenho is not null group by mes) select mes, valor_mensal, lag(valor_mensal, 1) over (order by mes) as mes_anterior, round(((valor_mensal - lag(valor_mensal, 1) over (order by mes)) / nullif(lag(valor_mensal, 1) over (order by mes), 0) * 100)::numeric, 2) as variacao_pct from mensal
SQL: WITH mensal AS (SELECT EXTRACT(MONTH FROM data_empenho) as mes, SUM(valor) as valor_mensal FROM detalhes_despesa WHERE municipio = 'Tiradentes' AND ano = '2025' AND data_empenho IS NOT NULL GROUP BY mes) SELECT mes, valor_mensal, LAG(valor_mensal, 1) OVER (ORDER BY mes) as mes_anterior, ROUND(((valor_mensal - LAG(valor_mensal, 1) OVER (ORDER BY mes)) / NULLIF(LAG(valor_mensal, 1) OVER (ORDER BY mes), 0) * 100)::numeric, 2) as variacao_pct FROM mensal ORDER BY mes

Q: "Liste todas as movimentações financeiras (receitas e despesas) de Prados em 2025, mostrando a data, o tipo e o valor. Ordene por data."
Schema_links: [receita.data,receita.valor,detalhes_despesa.data_empenho,detalhes_despesa.valor,detalhes_despesa.municipio,detalhes_despesa.ano,'Prados','2025']
A: Let's think step by step. This requires UNION ALL to vertically combine results from different tables (receita and detalhes_despesa). Each SELECT must produce the same columns. Wrap in a subquery to apply a unified ORDER BY.
Intermediate_representation: select data, tipo, valor from (select data, 'Receita' as tipo, valor from receita where municipio = 'Prados' and extract(year from data) = 2025 union all select data_empenho as data, 'Despesa' as tipo, valor from detalhes_despesa where municipio = 'Prados' and ano = '2025' and data_empenho is not null) movimentacoes order by data
SQL: SELECT data, tipo, valor FROM (SELECT data, 'Receita' as tipo, valor FROM receita WHERE municipio = 'Prados' AND EXTRACT(YEAR FROM data) = 2025 UNION ALL SELECT data_empenho as data, 'Despesa' as tipo, valor FROM detalhes_despesa WHERE municipio = 'Prados' AND ano = '2025' AND data_empenho IS NOT NULL) movimentacoes ORDER BY data

Q: "Quais beneficiários que receberam despesas nos 3 municípios com maior gasto total em 2025 não possuem nenhuma despesa nos demais municípios?"
Schema_links: [detalhes_despesa.beneficiario,detalhes_despesa.municipio,detalhes_despesa.valor,detalhes_despesa.ano,'2025']
A: Let's think step by step. This requires multiple CTEs: first find the top 3 municipalities by total spending, then find beneficiaries present in those top 3, then find beneficiaries present in the others. Finally, use LEFT JOIN ... WHERE IS NULL (anti-join pattern) to find beneficiaries exclusive to the top 3.
Intermediate_representation: with top3 as (select municipio from detalhes_despesa where ano = '2025' group by municipio order by sum(valor) desc limit 3), benef_top3 as (select distinct beneficiario from detalhes_despesa where ano = '2025' and municipio in (select municipio from top3)), benef_outros as (select distinct beneficiario from detalhes_despesa where ano = '2025' and municipio not in (select municipio from top3)) select bt.beneficiario from benef_top3 bt left join benef_outros bo on bt.beneficiario = bo.beneficiario where bo.beneficiario is null
SQL: WITH top3 AS (SELECT municipio FROM detalhes_despesa WHERE ano = '2025' GROUP BY municipio ORDER BY SUM(valor) DESC LIMIT 3), benef_top3 AS (SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2025' AND municipio IN (SELECT municipio FROM top3)), benef_outros AS (SELECT DISTINCT beneficiario FROM detalhes_despesa WHERE ano = '2025' AND municipio NOT IN (SELECT municipio FROM top3)) SELECT bt.beneficiario FROM benef_top3 bt LEFT JOIN benef_outros bo ON bt.beneficiario = bo.beneficiario WHERE bo.beneficiario IS NULL ORDER BY bt.beneficiario
"""

nested_route_prompt_template = ChatPromptTemplate(
    [("system", nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
