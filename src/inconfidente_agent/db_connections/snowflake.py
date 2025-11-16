import json
import logging
import snowflake.connector

logger = logging.getLogger(__name__)


class SnowflakeConnection:
    def __init__(self, user, password, account):
        try:
            connection = snowflake.connector.connect(
                user=user,
                password=password,
                account=account,
            )
        except Exception as e:
            logger.error(f"Error connecting to Snowflake: {e}")
            self.connection = None
        else:
            self.connection = connection
            logger.info("Successfully connected to Snowflake.")

    def get_dialect(self):
        return "snowflake"

    def get_cursor(self):
        return self.connection.cursor()

    def execute_query(self, query: str) -> None:
        cursor = self.connection.cursor()
        return cursor.execute(query).fetchall()

    def get_schemas_info(self, database_name: str) -> str:
        """Get schema information for a specific database.
        The fetched schema information is in the following format:
        created_on, name, is_default, is_current, database_name, owner, comment, options, retention_time.
        """
        schema_info = {}
        schemas = self.execute_query(
            f"SHOW SCHEMAS IN DATABASE {database_name}"
        )

        for schema in schemas:
            schema_name = schema[1]
            schema_info[schema_name] = {
                # "created_on": schema[0],
                # "database_name": schema[4],
                # "owner": schema[5],
                # "comment": schema[6],
                "tables": self._get_tables_info(database_name, schema_name)
            }
        return schema_info

    def _get_tables_info(self, database_name: str, schema_name: str):
        """Get table information for a specific schema.
        The fetched table information is in the following format:
        created_on, name, database_name, schema_name, kind, comment, cluster_by, rows, bytes, owner.
        """
        tables_info = {}
        tables = self.execute_query(
            f"SHOW TABLES IN SCHEMA {database_name}.{schema_name}"
        )

        for table in tables:
            table_name = table[1]
            tables_info[table_name] = {
                # "created_on": table[0],
                # "database_name": table[2],
                # "schema_name": table[3],
                # "kind": table[4],
                # "comment": table[5],
                "rows": table[7],
                # "bytes": table[8],
                # "owner": table[9],
                "columns": self._get_columns_info(
                    database_name, schema_name, table_name
                ),
            }
        return tables_info

    def _get_columns_info(
        self, database_name: str, schema_name: str, table_name: str
    ):
        """Get column information for a specific table.
        The fetched column information is in the following format:
        name, database_name, schema_name, table_name, kind, comment, ordinal_position.
        """
        columns_info = {}
        columns = self.execute_query(
            f"SHOW COLUMNS IN TABLE {database_name}.{schema_name}.{table_name}"
        )

        for column in columns:
            column_name = column[2]
            temp = {
                # "schema_name": column[1],
                # "table_name": column[0],
            }

            columns_extras = json.loads(column[3])

            columns_info[column_name] = {**temp, **columns_extras}

        return columns_info
