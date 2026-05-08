"""SQLite client for local development and testing."""

import sqlite3
from pathlib import Path
from typing import Any
from src.clients.base import DataClient, QueryResult
from src.utils.exceptions import QueryExecutionError
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SQLiteClient(DataClient):
    """SQLite client that executes real SQL queries against local database.

    This provides a realistic data layer without requiring AWS credentials.
    SQL queries are actually executed, not pattern-matched.
    """

    def __init__(self, db_path: str = "data/garfield.db"):
        """Initialize SQLite client.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._ensure_database_exists()

    def _ensure_database_exists(self):
        """Ensure database exists and is seeded."""
        db_file = Path(self.db_path)

        if not db_file.exists():
            logger.info("database_not_found", path=self.db_path)
            logger.info("creating_and_seeding_database")

            # Import here to avoid circular dependency
            from src.database.seed_data import seed_database
            seed_database(self.db_path)

    def execute(self, query: str) -> QueryResult:
        """Execute SQL query against SQLite database.

        Args:
            query: SQL query string

        Returns:
            QueryResult with columns and rows

        Raises:
            QueryExecutionError: If query fails
        """
        logger.info("executing_query", query=query[:100])

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Execute query
            cursor.execute(query)

            # Fetch results
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []

            conn.close()

            logger.info("query_executed",
                       row_count=len(rows),
                       columns=columns)

            return QueryResult(columns=columns, rows=rows)

        except sqlite3.Error as e:
            logger.error("query_execution_failed",
                        error=str(e),
                        query=query[:200])

            # Determine if error is retriable
            retriable = "locked" in str(e).lower() or "busy" in str(e).lower()

            raise QueryExecutionError(
                message=f"SQLite error: {e}",
                retriable=retriable
            )
        except Exception as e:
            logger.error("unexpected_error", error=str(e))
            raise QueryExecutionError(
                message=f"Unexpected error: {e}",
                retriable=False
            )

    def validate_query(self, query: str) -> bool:
        """Validate query syntax without executing.

        Args:
            query: SQL query string

        Returns:
            True if valid, False otherwise
        """
        query_lower = query.lower().strip()

        # Basic validation
        if not query_lower:
            return False

        # Must be a SELECT statement (safety check)
        if not query_lower.startswith("select"):
            logger.warning("non_select_query_rejected", query=query[:50])
            return False

        # Try to parse without executing
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # EXPLAIN doesn't execute but validates syntax
            cursor.execute(f"EXPLAIN QUERY PLAN {query}")

            conn.close()
            return True

        except sqlite3.Error:
            return False


def get_data_client() -> DataClient:
    """Factory function to get appropriate data client.

    Returns SQLiteClient for local development.
    In production, this would return RealAthenaClient.
    """
    # For the technical test, always use SQLite
    # In production, this would check settings.environment
    return SQLiteClient()
