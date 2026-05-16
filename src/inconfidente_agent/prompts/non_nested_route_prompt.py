from langchain_core.prompts import ChatPromptTemplate


###############################
#       Non-nested            #
###############################
non_nested_route_system_message = """
# Use the schema links and Intermediate_representation to generate the SQL queries for each of the questions.
{schemas_info}

Q: "Liste os 5 itens de licitação com maior valor total em São João del Rei em 2025, mostrando o produto, o vencedor e o valor."
Schema_links: [dim_item_licitacao.produto, dim_item_licitacao.vencedor, dim_item_licitacao.valor_total, fato_licitacao.municipio, fato_licitacao.exercicio, dim_item_licitacao.fato_licitacao_id = fato_licitacao.id, 'São João del Rei', 2025]
A: Let's think step by step. For creating the SQL for the given question, we need to join these tables = [fato_licitacao, dim_item_licitacao].
First, create an intermediate representation, then use it to construct the SQL query.
Intermediate_representation: select dim_item_licitacao.produto, dim_item_licitacao.vencedor, dim_item_licitacao.valor_total from fato_licitacao join dim_item_licitacao on fato_licitacao.id = dim_item_licitacao.fato_licitacao_id where fato_licitacao.municipio = 'São João del Rei' and fato_licitacao.exercicio = 2025 and dim_item_licitacao.valor_total is not null order by dim_item_licitacao.valor_total desc, dim_item_licitacao.produto asc limit 5
SQL: SELECT il.produto, il.vencedor, il.valor_total FROM fato_licitacao l INNER JOIN dim_item_licitacao il ON l.id = il.fato_licitacao_id WHERE l.municipio = 'São João del Rei' AND l.exercicio = 2025 AND il.valor_total IS NOT NULL ORDER BY il.valor_total DESC, il.produto ASC LIMIT 5
"""
non_nested_route_prompt_template = ChatPromptTemplate(
    [("system", non_nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
