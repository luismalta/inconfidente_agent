import logging
from mcp.server.fastmcp import FastMCP
from inconfidente_agent.tools.postgres import execute_sql, get_schemas_info
from langchain_mcp_adapters.tools import to_fastmcp


logger = logging.getLogger(__name__)

to_fastmcp

# Initialize FastMCP server
execute_sql_mcp_tool = to_fastmcp(execute_sql)
get_schemas_info_mcp_tool = to_fastmcp(get_schemas_info)

mcp = FastMCP(
    "postgres", tools=[execute_sql_mcp_tool, get_schemas_info_mcp_tool]
)
mcp.run(transport="stdio")
