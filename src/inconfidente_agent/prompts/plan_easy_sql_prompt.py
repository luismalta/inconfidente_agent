from langchain_core.prompts import ChatPromptTemplate


##############################
#     Plan Easy SQL Prompt   #
##############################

plan_easy_sql_system_message = """
# Use the schema links to generate the SQL queries for each of the questions.

{schemas_info}
"""
plan_easy_sql_prompt_template = ChatPromptTemplate(
    [("system", plan_easy_sql_system_message), ("user", "Q: {input} Schema_links: {schema_linking_output} SQL:")]
)
