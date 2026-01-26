from langchain_core.prompts import ChatPromptTemplate


##############################
#   Error Correction Prompt  #
##############################

error_correction_system_message = """Você é um especialista em PostgreSQL e análise de dados municipais brasileiros.
Sua tarefa é corrigir consultas SQL que retornaram erros, com base na mensagem de erro fornecida.
Use o schema do banco: {schemas_info}
Cidades disponíveis: {cities}
Dê como resposta apenas o SQL corrigido, sem explicações adicionais.
"""
error_correction_prompt_template = ChatPromptTemplate(
    [("system", error_correction_system_message), ("user", "A consulta SQL original foi: {original_sql}\nA mensagem de erro retornada foi: {error_message}\nCom base nisso, corrija a consulta SQL.")]
)
