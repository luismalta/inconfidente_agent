from langchain_core.prompts import ChatPromptTemplate


##############################
#   Schema linking Prompt    #
##############################

schema_linking_system_message = """
Find the schema_links for generating SQL queries to the question based on the database schema
and Foreign keys.

{schemas_info}

Q: "Gostaria de saber qual é a receita total orçada por tipo de conta em 2025 para Tiradentes."
A: Let's think step by step. In the question "Gostaria de saber qual é a receita total orçada por tipo de conta em 2025 para Tiradentes.", we are asked:
"receita total orçada" so we need column = [fato_orcamento_receita.valor]
"por tipo de conta" so we need column = [fato_orcamento_receita.tipo_de_conta]
"em 2025" so we need column = [fato_orcamento_receita.exercicio]
"para Tiradentes" so we need column = [fato_orcamento_receita.municipio]
Based on the columns and tables, we need these Foreign_keys = [].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = ['Tiradentes', 2025]. So the Schema_links are:
Schema_links: [fato_orcamento_receita.tipo_de_conta, fato_orcamento_receita.valor, fato_orcamento_receita.municipio, fato_orcamento_receita.exercicio, 'Tiradentes', 2025]

Q: "Quantas movimentações financeiras foram registradas em Resende Costa em 2025?"
A: Let's think step by step. In the question "Quantas movimentações financeiras foram registradas em Resende Costa em 2025?", we are asked:
"movimentações financeiras" so we need column = [fato_lancamento.*]
"em Resende Costa" so we need column = [fato_lancamento.municipio]
"em 2025" so we need column = [fato_lancamento.exercicio]
Based on the columns and tables, we need these Foreign_keys = [].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = ['Resende Costa', 2025]. So the Schema_links are:
Schema_links: [fato_lancamento.*, fato_lancamento.municipio, fato_lancamento.exercicio, 'Resende Costa', 2025]

Q: "Liste os 5 itens de licitação com maior valor total em São João del Rei em 2025, mostrando o produto, o vencedor e o valor."
A: Let's think step by step. In the question "Liste os 5 itens de licitação com maior valor total em São João del Rei em 2025, mostrando o produto, o vencedor e o valor.", we are asked:
"itens de licitação" so we need column = [dim_item_licitacao.*]
"produto" so we need column = [dim_item_licitacao.produto]
"vencedor" so we need column = [dim_item_licitacao.vencedor]
"valor total" so we need column = [dim_item_licitacao.valor_total]
"em São João del Rei" so we need column = [fato_licitacao.municipio]
"em 2025" so we need column = [fato_licitacao.exercicio]
Based on the columns and tables, we need these Foreign_keys = [dim_item_licitacao.fato_licitacao_id = fato_licitacao.id].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = ['São João del Rei', 2025]. So the Schema_links are:
Schema_links: [dim_item_licitacao.produto, dim_item_licitacao.vencedor, dim_item_licitacao.valor_total, fato_licitacao.municipio, fato_licitacao.exercicio, dim_item_licitacao.fato_licitacao_id = fato_licitacao.id, 'São João del Rei', 2025]

Q: "Classifique cada ficha orçamentária de Prados em 2025 como 'superávit' (saldo_atual > 0), 'zerada' (saldo_atual = 0) ou 'déficit' (saldo_atual < 0). Mostre a ficha, o valor atualizado, o saldo e a classificação."
A: Let's think step by step. In the question "Classifique cada ficha orçamentária de Prados em 2025 como 'superávit' / 'zerada' / 'déficit'...", we are asked:
"ficha orçamentária" so we need column = [fato_orcamento_despesa.ficha]
"valor atualizado" so we need column = [fato_orcamento_despesa.valor_atualizado]
"saldo" so we need column = [fato_orcamento_despesa.saldo_atual]
"classificação" derived from saldo_atual using CASE WHEN
"de Prados" so we need column = [fato_orcamento_despesa.municipio]
"em 2025" so we need column = [fato_orcamento_despesa.exercicio]
Based on the columns and tables, we need these Foreign_keys = [].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = ['Prados', 2025, 'superávit', 'zerada', 'déficit']. So the Schema_links are:
Schema_links: [fato_orcamento_despesa.ficha, fato_orcamento_despesa.valor_atualizado, fato_orcamento_despesa.saldo_atual, fato_orcamento_despesa.municipio, fato_orcamento_despesa.exercicio, 'Prados', 2025]

Q: "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente."
A: Let's think step by step. In the question "Para São João del Rei em 2025, mostre o total pago por mês e a variação em relação ao mês anterior. Ordene cronologicamente.", we are asked:
"total pago" so we need column = [dim_empenho_subempenho.valor_pago]
"por mês" so we need column = [dim_empenho_subempenho.data_pagamento]
"variação em relação ao mês anterior" requires a window function (LAG) over monthly totals
"São João del Rei" and "2025" filter on fato_despesa, linked via Foreign_key
Based on the columns and tables, we need these Foreign_keys = [dim_empenho_subempenho.fato_despesa_id = fato_despesa.id].
Based on the tables, columns, and Foreign_keys, The set of possible cell values are = ['São João del Rei', 2025]. So the Schema_links are:
Schema_links: [dim_empenho_subempenho.data_pagamento, dim_empenho_subempenho.valor_pago, dim_empenho_subempenho.fato_despesa_id = fato_despesa.id, fato_despesa.municipio, fato_despesa.exercicio, 'São João del Rei', 2025]
"""
schema_linking_prompt_template = ChatPromptTemplate(
    [("system", schema_linking_system_message), ("user", "Q: {input} A:")]
)
