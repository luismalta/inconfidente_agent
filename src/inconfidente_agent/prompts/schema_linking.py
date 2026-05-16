from langchain_core.prompts import ChatPromptTemplate


##############################
#   Schema linking Prompt    #
##############################

schema_linking_system_message = """
Find the schema_links for generating SQL queries to the question based on the database schema
and Foreign keys.

{schemas_info}
"""
schema_linking_prompt_template = ChatPromptTemplate(
    [("system", schema_linking_system_message), ("user", "Q: {input} A:")]
)
