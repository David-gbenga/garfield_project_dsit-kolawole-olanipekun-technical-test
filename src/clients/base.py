"""Base classes for data clients."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class QueryResult:
    """Result from executing a query."""
    columns: list[str]
    rows: list[list[Any]]

    def to_dict(self) -> dict:
        """Convert to dictionary format."""
        return {
            "columns": self.columns,
            "rows": self.rows
        }


class DataClient(ABC):
    """Abstract base class for data clients (Athena, BigQuery, etc.)."""

    @abstractmethod
    def execute(self, query: str) -> QueryResult:
        """Execute a query and return results.

        Args:
            query: SQL query to execute

        Returns:
            QueryResult with columns and rows

        Raises:
            QueryExecutionError: If query execution fails
        """
        pass

    @abstractmethod
    def validate_query(self, query: str) -> bool:
        """Validate a query before execution.

        Args:
            query: SQL query to validate

        Returns:
            True if valid, False otherwise
        """
        pass
