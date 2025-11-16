from abc import ABC, abstractmethod


class DBConnectionInterface(ABC):
    def __init__(self):
        pass

    @abstractmethod
    def get_dialect(self):
        """Get the SQL dialect for the database."""
        return NotImplementedError

    @abstractmethod
    def execute_query(self, query: str) -> None:
        """Execute a SQL query."""
        return NotImplementedError

    @abstractmethod
    def get_schemas_info(self, database_name: str) -> str:
        """Get information about the schemas in the database."""
        return NotImplementedError
