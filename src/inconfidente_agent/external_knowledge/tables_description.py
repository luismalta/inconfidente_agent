tables_description = """
TABLE: receita
Columns:
- data (date): Revenue collection or registration date
- tipo_minuta (text): Type of the revenue draft. Values: 'Arrecadação', 'Estorno', etc.
- receita (text): Revenue code according to budget classification
- categoria (text): Economic category of the revenue
- fonte_recursos (text): Revenue resource source
- valor (real): Monetary value of the collected revenue
- municipio (text): Municipality name (e.g., 'Tiradentes', 'São João del Rei', 'Barroso')
- co_tce (text): State Court of Accounts code
- co_aux (text): Auxiliary code
- historico (text): Detailed description of the revenue

TABLE: fatura_despesa
Columns:
- surrogate_key (varchar): Unique record identifier
- codigo (varchar): Invoice identifier code
- tipo (varchar): Type of tax document
- numero_despesa (varchar): Expense number linked to the invoice
- ano_despesa (varchar): Fiscal year of the linked expense (VARCHAR, e.g., '2025')
- nota_fiscal (varchar): Invoice number
- serie (varchar): Invoice series
- data_emissao (date): Tax document issuance date
- data_vencimento (date): Payment due date
- chave_acesso (varchar): NF-e access key (44-digit)
- municipio (varchar): Municipality name
RELATIONSHIPS: Links to detalhes_despesa via 3 keys: numero_despesa=numero, ano_despesa=ano, municipio=municipio

TABLE: item_despesa
Columns:
- surrogate_key (varchar): Unique record identifier
- item (varchar): Name or description of the purchased item
- numero_despesa (varchar): Expense number to which the item belongs
- ano_despesa (varchar): Fiscal year (VARCHAR, e.g., '2025')
- complemento (varchar): Additional information about the item
- unidade (varchar): Unit of measure (kg, un, m², etc.)
- marca (varchar): Product brand or manufacturer
- quantidade (numeric): Quantity purchased
- valor_unitario (numeric): Unit value
- total (numeric): Total value (quantity × unit value)
- municipio (varchar): Municipality name
RELATIONSHIPS: Links to detalhes_despesa via 3 keys: numero_despesa=numero, ano_despesa=ano, municipio=municipio

TABLE: detalhes_despesa (MAIN EXPENSES TABLE — use this for counting/summing expenses)
Columns:
- surrogate_key (varchar): Unique record identifier
- numero (varchar): Expense identifier number
- ano (varchar): Fiscal year — THIS IS VARCHAR, NOT INTEGER. Use ano = '2025', NEVER ano = 2025. Values: '2017', '2021', '2022', '2023', '2024', '2025'
- tipo (varchar): Expense type. Values: 'EE - Empenho Estimativo', 'EG - Empenho Global', 'EO - Empenho Ordinário', 'OP - Ordem de Pagamento'
- data_empenho (date): Commitment date (may be NULL)
- data_liquidacao (date): Settlement date (may be NULL)
- data_pagamento (date): Payment date (may be NULL)
- unidade (varchar): Budget unit
- funcao (varchar): Budget function. Values start with code: '10 - SAÚDE', '12 - EDUCAÇÃO', '04 - ADMINISTRAÇÃO', etc. Use LIKE '10%' to filter by function.
- subfuncao (varchar): Budget subfunction. Values start with code: ' 122 - ADMINISTRAÇÃO GERAL', etc.
- programa (varchar): Government program
- atividade (varchar): Budget activity or project
- categoria_economica (varchar): Economic category
- fonte_recurso (varchar): Resource source. Values start with code: '1.500.000 - RECURSOS NÃO VINCULADOS DE IMPOSTOS', etc.
- co_tce (text): State Court of Accounts code
- co_aux (text): Auxiliary code
- valor (numeric): Monetary value of the expense (always positive, range: 0.01 to ~10,000,000)
- beneficiario (varchar): Beneficiary or supplier name
- cpf_cnpj (varchar): Beneficiary CPF or CNPJ
- historico (varchar): Detailed description
- municipio (varchar): Municipality name. 22 municipalities available.
"""
