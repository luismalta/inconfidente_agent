from langchain_core.prompts import ChatPromptTemplate


###############################
#       Non-nested            #
###############################
non_nested_route_system_message = """
# Use the schema links and Intermediate_representation to generate the SQL queries for each of the questions.
# NON-NESTED queries use JOINs between tables, GROUP BY, HAVING, but NO subqueries or set operations (EXCEPT, INTERSECT, UNION).

{schemas_info}
{tables_description}
{cities_description}

## IMPORTANT DATA RULES:
- The column `ano` is VARCHAR type. Always use string comparison: ano = '2025' (NEVER ano = 2025)
- The main expenses table is `detalhes_despesa`. Do NOT use `fatura_despesa` to count or sum expenses.
- JOINs between expense tables require 3 keys: numero/numero_despesa, ano/ano_despesa, and municipio
- The `funcao` column values start with a code (e.g., '10 - SAÚDE'). Use LIKE '10%' to filter by function.
- The `tipo` column values are: 'EE - Empenho Estimativo', 'EG - Empenho Global', 'EO - Empenho Ordinário', 'OP - Ordem de Pagamento'. Use LIKE 'EO%' to filter.

Q: "Para cada despesa, mostre o número da despesa, valor total e a quantidade de itens associados."
Schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.numero,detalhes_despesa.valor,item_despesa.item]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,item_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.numero, detalhes_despesa.valor, count(item_despesa.item) from detalhes_despesa join item_despesa group by detalhes_despesa.numero, detalhes_despesa.valor
SQL: SELECT d.numero, d.valor, COUNT(i.item) FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio GROUP BY d.numero, d.valor

Q: "Liste as 10 despesas de maior valor de Tiradentes que possuem notas fiscais emitidas em 2025, mostrando o número da despesa, o valor, o número da nota fiscal e a data de emissão."
Schema_links: [detalhes_despesa.numero,detalhes_despesa.valor,fatura_despesa.nota_fiscal,fatura_despesa.data_emissao,detalhes_despesa.municipio,detalhes_despesa.ano,'Tiradentes','2025']
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,fatura_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.numero, detalhes_despesa.valor, fatura_despesa.nota_fiscal, fatura_despesa.data_emissao from detalhes_despesa join fatura_despesa where detalhes_despesa.municipio = 'Tiradentes' and detalhes_despesa.ano = '2025' order by detalhes_despesa.valor desc limit 10
SQL: SELECT d.numero, d.valor, f.nota_fiscal, f.data_emissao FROM detalhes_despesa d JOIN fatura_despesa f ON d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio WHERE d.municipio = 'Tiradentes' AND d.ano = '2025' ORDER BY d.valor DESC LIMIT 10

Q: "Mostre o nome do beneficiário e o valor total das despesas para aqueles que possuem itens com quantidade superior a 100 unidades."
Schema_links: [item_despesa.numero_despesa = detalhes_despesa.numero,item_despesa.ano_despesa = detalhes_despesa.ano,item_despesa.municipio = detalhes_despesa.municipio,detalhes_despesa.beneficiario,detalhes_despesa.valor,item_despesa.quantidade,100]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,item_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.beneficiario, sum(detalhes_despesa.valor) from detalhes_despesa join item_despesa where item_despesa.quantidade > 100 group by detalhes_despesa.beneficiario
SQL: SELECT d.beneficiario, SUM(d.valor) FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio WHERE i.quantidade > 100 GROUP BY d.beneficiario

Q: "Quais despesas de São João del Rei em 2025 possuem mais de 10 itens associados? Mostre o número da despesa, o beneficiário, o valor e a quantidade de itens."
Schema_links: [detalhes_despesa.numero,detalhes_despesa.beneficiario,detalhes_despesa.valor,item_despesa.surrogate_key,detalhes_despesa.municipio,detalhes_despesa.ano,'São João del Rei','2025',10]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,item_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.numero, detalhes_despesa.beneficiario, detalhes_despesa.valor, count(item_despesa.surrogate_key) from detalhes_despesa join item_despesa where detalhes_despesa.municipio = 'São João del Rei' and detalhes_despesa.ano = '2025' group by detalhes_despesa.numero, detalhes_despesa.beneficiario, detalhes_despesa.valor having count(item_despesa.surrogate_key) > 10
SQL: SELECT d.numero, d.beneficiario, d.valor, COUNT(i.surrogate_key) as qtd_itens FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio WHERE d.municipio = 'São João del Rei' AND d.ano = '2025' GROUP BY d.numero, d.beneficiario, d.valor HAVING COUNT(i.surrogate_key) > 10 ORDER BY qtd_itens DESC

Q: "Para cada município, mostre o total de despesas e a quantidade de notas fiscais."
Schema_links: [detalhes_despesa.municipio,detalhes_despesa.valor,fatura_despesa.nota_fiscal]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,fatura_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.municipio, sum(detalhes_despesa.valor), count(fatura_despesa.nota_fiscal) from detalhes_despesa left join fatura_despesa group by detalhes_despesa.municipio
SQL: SELECT d.municipio, SUM(d.valor) AS total_despesas, COUNT(f.nota_fiscal) AS total_notas FROM detalhes_despesa d LEFT JOIN fatura_despesa f ON d.numero = f.numero_despesa AND d.ano = f.ano_despesa AND d.municipio = f.municipio GROUP BY d.municipio

Q: "Para as despesas de Carrancas em 2025 que possuem itens associados, mostre o número da despesa, o beneficiário, o valor da despesa, a quantidade de itens e a soma dos itens."
Schema_links: [detalhes_despesa.numero,detalhes_despesa.beneficiario,detalhes_despesa.valor,item_despesa.surrogate_key,item_despesa.total,detalhes_despesa.municipio,detalhes_despesa.ano,'Carrancas','2025']
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [detalhes_despesa,item_despesa].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select detalhes_despesa.numero, detalhes_despesa.beneficiario, detalhes_despesa.valor, count(item_despesa.surrogate_key), sum(item_despesa.total) from detalhes_despesa join item_despesa where detalhes_despesa.municipio = 'Carrancas' and detalhes_despesa.ano = '2025' group by detalhes_despesa.numero, detalhes_despesa.beneficiario, detalhes_despesa.valor order by count(item_despesa.surrogate_key) desc
SQL: SELECT d.numero, d.beneficiario, d.valor as valor_despesa, COUNT(i.surrogate_key) as qtd_itens, SUM(i.total) as soma_itens FROM detalhes_despesa d JOIN item_despesa i ON d.numero = i.numero_despesa AND d.ano = i.ano_despesa AND d.municipio = i.municipio WHERE d.municipio = 'Carrancas' AND d.ano = '2025' GROUP BY d.numero, d.beneficiario, d.valor ORDER BY qtd_itens DESC LIMIT 10

"""
non_nested_route_prompt_template = ChatPromptTemplate(
    [("system", non_nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
