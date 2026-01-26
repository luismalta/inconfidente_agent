import logging
import psycopg2

from inconfidente_agent.db_connections.db_connection_interface import (
    DBConnectionInterface,
)


logger = logging.getLogger(__name__)


class PostgresConnection(DBConnectionInterface):
    def __init__(
        self, user: str, password: str, host: str, port: int, database: str
    ):
        super().__init__()
        self.user = user
        self.password = password
        self.host = host
        self.port = port
        self.database = database
        self._create_connection()

    def _create_connection(self):
        try:
            connection = psycopg2.connect(
                user=self.user,
                password=self.password,
                host=self.host,
                port=self.port,
                database=self.database,
            )
        except Exception as e:
            logger.error(f"Error connecting to PostgreSQL: {e}")
            self.connection = None
        else:
            self.connection = connection
            logger.info("Successfully connected to PostgreSQL.")

    def get_dialect(self):
        """Get the SQL dialect for the database."""
        return "postgresql"

    def execute_query(self, query: str, params=None) -> list:
        """Execute a SQL query with optional parameters."""
        cursor = self.connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor.fetchall()
        except Exception as error:
            logger.error(f"Error executing query: {error}")
            self.connection.rollback()
            raise error
        finally:
            cursor.close()

    def get_schemas_info(self, schema_name: str = 'public') -> str:
        """Get information about the schemas in the database.
        
        Args:
            schema_name: The schema name to retrieve information from (default: 'public')
            
        Returns:
            A formatted string with table and column information in the format:
            Table <table_name>, columns = [<column_name>, ...]
        """
        schema_info = []

        tables = self.execute_query(
            """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = %s
            AND table_type = 'BASE TABLE';
            """,
            (schema_name,),
        )

        for table in tables:
            table_name = table[0]
            columns = self._get_columns_info(schema_name, table_name)
            column_names = [col["name"] for col in columns]
            schema_info.append(f"Table {table_name}, columns = {column_names}")

        return "\n".join(schema_info)

    def _get_columns_info(self, schema_name: str, table_name: str) -> list:
        """Get information about columns in the specified table."""
        columns_info = []

        columns = self.execute_query(
            """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position;
            """,
            (schema_name, table_name),
        )

        for column in columns:
            column_name, data_type, is_nullable, column_default = column
            columns_info.append(
                {
                    "name": column_name,
                    "data_type": data_type,
                    "is_nullable": is_nullable,
                    "default": column_default,
                }
            )

        return columns_info
    
    def get_available_cities(self) -> list:
        response = self.execute_query("select distinct(municipio) from receita")
        cities = []
        for city in response:
            cities.append(city[0])
        return cities
