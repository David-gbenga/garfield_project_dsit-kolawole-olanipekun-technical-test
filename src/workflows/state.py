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


from typing import Any, Literal

StepStatus = Literal["pending", "running", "completed", "failed", "skipped"]


class QueryStep(TypedDict, total=False):
    """One executable step in a complex multi-query plan."""
    step_id: str
    description: str
    sql_template: str
    resolved_sql: str
    depends_on: list[str]
    input_bindings: dict[str, dict[str, Any]]
    status: StepStatus
    attempts: int
    result: dict[str, Any]
    error: str
    retriable: bool


class MultiQueryState(QueryState, total=False):
    """State for dependency-aware multi-query LangGraph workflow."""
    is_complex: bool
    plan: list[QueryStep]
    current_step_id: str
    completed_steps: list[str]
    failed_steps: list[str]
    skipped_steps: list[str]
    step_results: dict[str, dict[str, Any]]
    fatal_error: bool
    partial_answer: bool
