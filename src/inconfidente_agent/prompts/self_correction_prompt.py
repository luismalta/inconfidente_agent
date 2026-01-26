from langchain_core.prompts import ChatPromptTemplate


###############################
#   Self Correction Prompt    #
###############################
self_correction_system_message = """
{schemas_info}
#### Fix bugs in the bellow SQL for the given question.
###{input}
### Buggy SQL
{sql}
### Fixed SQL
"""
self_correction_prompt_template = ChatPromptTemplate(
    [("system", self_correction_system_message), ("")]
)