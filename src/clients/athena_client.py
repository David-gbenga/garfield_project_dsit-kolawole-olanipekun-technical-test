"""Athena client for production use (stub for technical test)."""

from src.clients.base import DataClient, QueryResult
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RealAthenaClient(DataClient):
    """Real Athena client using boto3.

    This is a stub for the technical test.
    In production, this would use boto3 to query AWS Athena.

    For the test, use SQLiteClient instead (see sqlite_client.py).
    """

    def __init__(self):
        logger.warning("RealAthenaClient not implemented - use SQLiteClient for testing")
        raise NotImplementedError(
            "RealAthenaClient not implemented. "
            "For local testing, use SQLiteClient from src.clients.sqlite_client"
        )

    def execute(self, query: str) -> QueryResult:
        """Execute query against real Athena."""
        raise NotImplementedError("Use SQLiteClient for local testing")

    def validate_query(self, query: str) -> bool:
        """Validate query without executing."""
        raise NotImplementedError("Use SQLiteClient for local testing")
