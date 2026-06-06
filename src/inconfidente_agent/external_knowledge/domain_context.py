"""Curated domain context appended to the live DDL in every Din stage.

The benchmark database (`transparencia`) is a star schema ingested from the
state transparency portal: it has NO declared foreign keys, so the DDL emitted
by ``get_schemas_info`` (columns + PRIMARY KEY only) never shows how the fact
and dimension tables relate. The model only learned the join pattern from a
couple of hardcoded prompt examples — a weak signal, especially for the nested
(Hard) route that requires fact↔dim joins.

``DOMAIN_CONTEXT`` fills exactly the gaps the DDL cannot express:
  - the implicit join map (dim_*.fato_*_id = fato_*.id);
  - what each table means;
  - column types/values the model otherwise has to guess (exercicio is INTEGER,
    municipio holds full names, the funcao/tipo/modalidade vocabularies, and the
    'CPF/CNPJ:' pattern inside `credor`).

It is injected once, appended to ``state["schemas_info"]`` in the schema_linking
node, so every downstream stage (classification, the three routes, self- and
error-correction) inherits it without changing any prompt-template signature.
"""

DOMAIN_CONTEXT = """
-- ================== DOMAIN CONTEXT (não está no DDL acima) ==================
-- Banco star-schema SEM foreign keys declaradas. As relações abaixo NÃO
-- aparecem no DDL — use-as para montar os JOINs.

-- JOIN MAP (fato ↔ dimensão):
--   dim_empenho_subempenho.fato_despesa_id   = fato_despesa.id
--   dim_item_despesa.fato_despesa_id         = fato_despesa.id
--   dim_nota_fiscal.fato_despesa_id          = fato_despesa.id
--   dim_contrato.fato_licitacao_id           = fato_licitacao.id
--   dim_item_licitacao.fato_licitacao_id     = fato_licitacao.id
--   fato_*.unidade_gestora_id                = dim_unidade_gestora.id
--                                              (mesmo municipio e exercicio)

-- PROPÓSITO DAS TABELAS:
--   fato_despesa            -> despesas empenhadas (1 linha por empenho). Coluna
--                              `valor` = valor da despesa. Tabela principal para
--                              contar/somar despesa.
--   dim_empenho_subempenho  -> detalhe de empenho/liquidação/pagamento de uma
--                              despesa (valor_empenhado, valor_liquidado,
--                              valor_pago, data_pagamento...).
--   dim_item_despesa        -> itens comprados em cada despesa.
--   dim_nota_fiscal         -> notas fiscais de cada despesa.
--   fato_receita            -> receitas arrecadadas. Coluna `valor` = arrecadado.
--   fato_orcamento_receita  -> receita orçada (nome_receita, tipo_de_conta).
--   fato_orcamento_despesa  -> despesa orçada (valor_orcado, valor_atualizado,
--                              saldo_atual, por ficha/funcao).
--   fato_licitacao          -> licitações (modalidade, situacao, valor).
--   dim_contrato            -> contratos de cada licitação (valor_global).
--   dim_item_licitacao      -> itens licitados (produto, vencedor, valor_total).
--   fato_lancamento         -> movimentações contábeis (receita_ou_despesa).
--   dim_unidade_gestora     -> unidades gestoras (nome).

-- TIPOS E VALORES:
--   exercicio é INTEGER -> use `exercicio = 2025` (NUNCA `exercicio = '2025'`).
--   Os dados cobrem apenas o exercício 2025; perguntas sem ano agregam tudo.
--   municipio é texto com o NOME COMPLETO: 'São João del Rei', 'Tiradentes',
--     'Resende Costa', 'Prados', 'Barroso'... (não use códigos).
--   valor / valor_* são numeric positivos.

-- QUAL COLUNA DE VALOR USAR (regra crítica):
--   "empenho", "empenhado", "despesa", "gasto", "valor da despesa" -> use
--     `fato_despesa.valor`. CADA LINHA de fato_despesa JÁ É UM EMPENHO; para
--     somar/rankear/contar empenhos use fato_despesa.valor diretamente, SEM
--     juntar com dim_empenho_subempenho.
--   Só use `dim_empenho_subempenho.valor_empenhado/valor_liquidado/valor_pago`
--     quando a pergunta fala explicitamente de LIQUIDAÇÃO ou PAGAMENTO (ex.
--     "total pago", "valor liquidado", "pago por mês"). dim_empenho_subempenho
--     é o DETALHE de pagamento, não a fonte para totais de empenho.

-- VOCABULÁRIO DE COLUNAS FILTRÁVEIS (valores reais):
--   fato_despesa.funcao: '04 - ADMINISTRACAO', '08 - ASSISTENCIA SOCIAL',
--     '10 - SAUDE', '12 - EDUCACAO', '15 - URBANISMO', '20 - AGRICULTURA',
--     '26 - TRANSPORTE', '28 - ENCARGOS ESPECIAIS'... Para filtrar por área use
--     `funcao LIKE '10%'` (Saúde) ou o valor exato.
--   fato_despesa.tipo: 'EE - Empenho Estimativo', 'EG - Empenho Global',
--     'EO - Empenho Ordinário', 'OP - Ordem de Pagamento'.
--   fato_licitacao.modalidade: 'Pregão', 'Dispensa', 'Concorrência',
--     'Tomada de Preços', 'Carta Convite', 'Inexigibilidade', 'Leilão',
--     'Concurso', 'Adesão a Registro de Preços'.
--   fato_licitacao.situacao: 'Finalizado', 'Em andamento', 'Irá ocorrer',
--     'Deserto'. (Valores longos começando com ':' são justificativas livres.)
--   credor (fato_despesa) e cpf_ou_cnpj (dim_contrato) trazem o documento no
--     formato 'CPF/CNPJ: <numero>'. Extraia com
--     `TRIM(SPLIT_PART(credor, 'CPF/CNPJ:', 2))`.

-- DETERMINISMO (o resultado precisa ser estável e bater linha a linha):
--   Em queries com ROW_NUMBER/RANK/janela ou com LIMIT/top-N, o `ORDER BY`
--     DEVE ter critério de desempate além da métrica principal — acrescente a
--     chave/id da tabela (ex. `ORDER BY valor DESC, id ASC`). Sem desempate,
--     linhas de valor igual saem em ordem arbitrária e o resultado não bate.
--   Em `ORDER BY ... DESC` sobre coluna que pode ter NULL, use `NULLS LAST`.
--   Ao agregar por data com `EXTRACT(MONTH FROM <data>)`, filtre
--     `WHERE <data> IS NOT NULL` (NULL vira um mês fantasma) e use `::int`.

-- SELEÇÃO DE COLUNAS:
--   Projete exatamente o que a pergunta pede. "Liste/mostre o X" implica
--     incluir a coluna identificadora de X (ex. "maior empenho" -> inclua o
--     `id` do empenho; "contratos" -> inclua `contratado`; "credores" ->
--     inclua `credor`). Não retorne só a métrica quando o enunciado pede o item.
-- ===========================================================================
"""
