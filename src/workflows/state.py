"""State definitions for LangGraph workflows."""

from typing import TypedDict


class QueryState(TypedDict, total=False):
    """State for simple single-query workflow.

    This state flows through the LangGraph, with each node adding/modifying fields.

    Design notes:
    - total=False means all fields are optional (nodes add them progressively)
    - Keep state flat for simplicity (avoid nested dicts unless necessary)
    - Consider immutability patterns if state becomes complex
    """
    question: str          # Input: user's natural language question
    sql_query: str         # Generated SQL query
    results: dict          # Query execution results
    answer: str            # Final natural language answer
    error: str             # Error message if something fails
    metadata: dict         # Additional metadata (execution time, etc.)
