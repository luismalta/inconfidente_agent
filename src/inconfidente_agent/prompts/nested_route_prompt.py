from langchain_core.prompts import ChatPromptTemplate


###############################
#       Nested Prompt         #
###############################
nested_route_system_message = """
# Use the intermediate representation and the schema links to generate the SQL queries for each of the questions.
# NESTED queries require subqueries, CTEs (WITH clause), window functions, or set operations (EXCEPT, INTERSECT, UNION).

{schemas_info}
"""

nested_route_prompt_template = ChatPromptTemplate(
    [("system", nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
