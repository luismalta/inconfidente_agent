from langchain_core.prompts import ChatPromptTemplate


###############################
#       Non-nested            #
###############################
non_nested_route_system_message = """
# Use the schema links and Intermediate_representation to generate the SQL queries for each of the questions.
{schemas_info}

"""
non_nested_route_prompt_template = ChatPromptTemplate(
    [("system", non_nested_route_system_message), ("user", "Q: {input} Schema Links: {schema_linking_output} A:")]
)
