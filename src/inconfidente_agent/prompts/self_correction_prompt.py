from langchain_core.prompts import ChatPromptTemplate


###############################
#   Self Correction Prompt    #
###############################
self_correction_system_message = """You are an expert in PostgreSQL.
Your task is to review and fix bugs in the SQL query generated for the user's question.

## Database schema:
{schemas_info}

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