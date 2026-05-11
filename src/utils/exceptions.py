"""Custom exceptions for Garfield."""


class GarfieldException(Exception):  # noqa: N818
    """Base exception for all Garfield errors."""

    pass


class QueryGenerationError(GarfieldException):
    """Error generating SQL from natural language."""

    pass


class QueryExecutionError(GarfieldException):
    """Error executing SQL query."""

    def __init__(self, message: str, retriable: bool = False):
        """Initialize query execution error.

        Args:
            message: Error message
            retriable: Whether the error is transient and can be retried
        """
        super().__init__(message)
        self.retriable = retriable


class QueryValidationError(GarfieldException):
    """Error validating SQL query."""

    pass
