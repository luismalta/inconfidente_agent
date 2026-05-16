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
        """Get DDL (CREATE TABLE statements) for all tables in the schema.

        Args:
            schema_name: The schema name to retrieve DDL from (default: 'public')

        Returns:
            A string with one CREATE TABLE statement per table.
        """
        tables = self.execute_query(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
            AND table_type = 'BASE TABLE'
            ORDER BY table_name;
            """,
            (schema_name,),
        )

        ddl_statements = []
        for (table_name,) in tables:
            ddl_statements.append(self._build_create_table_ddl(schema_name, table_name))

        return "\n\n".join(ddl_statements)

    def _build_create_table_ddl(self, schema_name: str, table_name: str) -> str:
        """Build a CREATE TABLE DDL statement for the given table."""
        columns = self.execute_query(
            """
            SELECT column_name, data_type, character_maximum_length,
                   numeric_precision, numeric_scale, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position;
            """,
            (schema_name, table_name),
        )

        primary_keys = {
            row[0]
            for row in self.execute_query(
                """
                SELECT kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                WHERE tc.table_schema = %s
                  AND tc.table_name = %s
                  AND tc.constraint_type = 'PRIMARY KEY';
                """,
                (schema_name, table_name),
            )
        }

        col_defs = []
        for col_name, data_type, char_max_len, num_precision, num_scale, is_nullable, col_default in columns:
            type_str = self._format_type(data_type, char_max_len, num_precision, num_scale)
            parts = [f"    {col_name} {type_str}"]
            if is_nullable == 'NO':
                parts.append("NOT NULL")
            if col_default is not None:
                parts.append(f"DEFAULT {col_default}")
            col_defs.append(" ".join(parts))

        if primary_keys:
            pk_cols = ", ".join(
                col[0] for col in columns if col[0] in primary_keys
            )
            col_defs.append(f"    PRIMARY KEY ({pk_cols})")

        return f"CREATE TABLE {schema_name}.{table_name} (\n" + ",\n".join(col_defs) + "\n);"

    def _format_type(self, data_type: str, char_max_len, num_precision, num_scale) -> str:
        """Format a column type string with precision/length when relevant."""
        if data_type in ('character varying', 'character') and char_max_len:
            return f"{data_type}({char_max_len})"
        if data_type == 'numeric' and num_precision:
            if num_scale:
                return f"numeric({num_precision},{num_scale})"
            return f"numeric({num_precision})"
        return data_type
    
    def get_available_cities(self) -> list:
        response = self.execute_query("select distinct(municipio) from receita")
        cities = []
        for city in response:
            cities.append(city[0])
        return cities
