from langchain_core.prompts import ChatPromptTemplate


####################################
#   Query Classification Prompt    #
####################################

query_classification_system_message = """
# For the given question, classify it as EASY, NON-NESTED, or NESTED based on nested queries
and JOIN.

if need nested queries: predict NESTED
elif need JOIN and don’t need nested queries: predict NON-NESTED
elif don’t need JOIN and don’t need nested queries: predict EASY

{schemas_info}
"""
query_classification_prompt_template = ChatPromptTemplate(
    [("system", query_classification_system_message), ("user", "Q: {input} Schema Linking: {schema_linking_output} A:")]
)