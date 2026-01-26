tables_descripion = """
TABLE: receita
Columns:
- data: Revenue collection or registration date
- tipo_minuta: Type or classification of the revenue draft
- receita: Revenue code according to budget classification
- categoria: Economic category of the revenue
- fonte_recursos: Identification of the revenue resource source
- valor: Monetary value of the collected revenue
- municipio: Name or code of the municipality to which the revenue refers
- co_tce: State Court of Accounts code
- co_aux: Auxiliary code for additional identification
- historico: Detailed history or description of the revenue

TABLE: fatura_despesa
Columns:
- surrogate_key: Unique surrogate key for record identification
- codigo: Invoice identifier code
- tipo: Type of tax document
- numero_despesa: Expense number linked to the invoice
- ano_despesa: Fiscal year of the expense
- nota_fiscal: Invoice number
- serie: Invoice series
- data_emissao: Tax document issuance date
- data_vencimento: Payment due date
- chave_acesso: Electronic Invoice (NF-e) access key
- municipio: Name of the municipality responsible for the expense

TABLE: item_despesa
Columns:
- surrogate_key: Unique surrogate key for record identification
- item: Name or description of the purchased item
- numero_despesa: Expense number to which the item belongs
- ano_despesa: Fiscal year of the expense
- complemento: Additional information about the item
- unidade: Item unit of measure (kg, un, m², etc.)
- marca: Product/service brand or manufacturer
- quantidade: Quantity of the purchased item
- valor_unitario: Unit value of the item
- total: Total value of the item (quantity × unit value)
- municipio: Name or code of the municipality responsible for the expense

TABLE: detalhes_despesa
Columns:
- surrogate_key: Unique surrogate key for record identification
- numero: Expense identifier number
- ano: Fiscal year of the expense
- tipo: Type of expense (commitment, settlement, payment)
- data_empenho: Date when the expense commitment was made
- data_liquidacao: Date when the expense was settled
- data_pagamento: Date when the payment was made
- unidade: Budget unit responsible for the expense
- funcao: Budget function of the expense (education, health, etc.)
- subfuncao: Budget subfunction, function detail
- programa: Government program linked to the expense
- atividade: Budget activity or project
- categoria_economica: Economic category of the expense
- fonte_recurso: Resource source used for the expense
- co_tce: State Court of Accounts code
- co_aux: Auxiliary code for additional identification
- valor: Monetary value of the expense
- beneficiario: Beneficiary or supplier name
- cpf_cnpj: Beneficiary CPF or CNPJ
- historico: Detailed history or description of the expense
- municipio: Name or code of the municipality responsible for the expense
"""

cities_description = """
AVAILABLE MUNICIPALITIES IN THE DATABASE:
- alfredovasconcelos = Alfredo Vasconcelos
- barroso = Barroso
- caranaiba = Caranaíba
- carandai = Carandaí
- carrancas = Carrancas
- cbm = Conceição da Barra de Minas
- coronelxavierchaves = Coronel Xavier Chaves
- desterrodeentrerios = Desterro de Entre Rios
- doresdecampos = Dores de Campos
- ingai = Ingaí
- itumirim = Itumirim
- itutinga = Itutinga
- lagoadourada = Lagoa Dourada
- madrededeusdeminas = Madre de Deus de Minas
- municipioantoniocarlos = Antônio Carlos
- nazareno = Nazareno
- piedadedoriogrande = Piedade do Rio Grande
- prados = Prados
- resendecosta = Resende Costa
- ritapolis = Ritápolis
- santabarbaradotugurio = Santa Bárbara do Tugúrio
- santacruzdeminas = Santa Cruz de Minas
- saojoaodelrei = São João del-Rei
- saotiago = São Tiago
- tiradentes = Tiradentes
"""
