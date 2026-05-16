import os
import logging
from dotenv import load_dotenv
from typing import Any
from langchain_core.tools import tool
from inconfidente_agent.db_connections.postgres import PostgresConnection


logger = logging.getLogger(__name__)

load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

db_connection = PostgresConnection(
    DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME
)


@tool
def execute_sql(query: str) -> Any:
    """Execute a SQL query and return the results.

    Args:
        query (str): The SQL query to execute.
    """
    logger.debug("Executing SQL query: %s", query)
    try:
        results = db_connection.execute_query(query)
        logger.debug("Query executed successfully, results: %s", results)
        return results
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        return {"error": str(e)}


@tool
def get_schemas_info() -> str:
    """Get the DDL (CREATE TABLE statements) for all tables in the public schema."""
    logger.debug("Fetching schemas info")
    try:
        schemas_info = db_connection.get_schemas_info()
        logger.debug("Schemas info fetched successfully: %s", schemas_info)
        return schemas_info
    except Exception as e:
        logger.error(f"Error fetching schemas info: {e}")
        return {"error": str(e)}

@tool
def get_available_cities() -> list:
    """Get a list of available cities in the database."""
    logger.debug("Fetching available cities")
    try:
        cities = db_connection.get_available_cities()
        logger.debug("Available cities fetched successfully: %s", cities)
        return cities
    except Exception as e:
        logger.error(f"Error fetching available cities: {e}")
        return {"error": str(e)}
