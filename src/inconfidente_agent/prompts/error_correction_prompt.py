from langchain_core.prompts import ChatPromptTemplate


##############################
#   Error Correction Prompt  #
##############################

error_correction_system_message = """You are an expert in PostgreSQL and Brazilian municipal data analysis.
Your task is to correct SQL queries that returned errors based on the error message provided.

## Database schema:
{schemas_info}


Provide only the corrected SQL as the response, without additional explanations.
"""
error_correction_prompt_template = ChatPromptTemplate(
    [
        ("system", error_correction_system_message),
        (
            "user",
            "The original SQL query was: {original_sql}\n"
            "The error message returned was: {error_message}\n"
            "Based on this, correct the SQL query.",
        ),
    ]
)
