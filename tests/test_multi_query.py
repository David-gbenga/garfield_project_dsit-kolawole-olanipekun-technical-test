"""Tests for dependency-aware multi-query workflow."""

from src.clients.sqlite_client import SQLiteClient
from src.workflows.multi_query import MultiQueryWorkflow, create_multi_query_workflow


def test_above_average_question_uses_multi_query_workflow(tmp_path):
    db_path = tmp_path / "garfield.db"
    client = SQLiteClient(str(db_path))
    workflow = create_multi_query_workflow(client)

    result = workflow.invoke(
        {"question": "Show me customers who spent more than the average in Q1 2024"}
    )

    assert result["metadata"]["workflow_type"] == "multi_query"
    assert result["completed_steps"] == ["average_spend", "customers_above_average"]
    assert len(result["metadata"]["executed_queries"]) == 2
    assert "average customer spend" in result["answer"].lower()


def test_plan_validation_rejects_unknown_dependency(tmp_path):
    client = SQLiteClient(str(tmp_path / "garfield.db"))
    workflow = MultiQueryWorkflow(client)
    bad_plan = [
        {
            "step_id": "dependent_step",
            "description": "Bad dependency",
            "sql_template": "SELECT 1",
            "depends_on": ["missing_step"],
        }
    ]

    error = workflow._validate_plan(bad_plan)

    assert error is not None
    assert "unknown step" in error


def test_plan_validation_rejects_unsafe_sql(tmp_path):
    client = SQLiteClient(str(tmp_path / "garfield.db"))
    workflow = MultiQueryWorkflow(client)
    bad_plan = [
        {
            "step_id": "unsafe_step",
            "description": "Unsafe SQL",
            "sql_template": "DELETE FROM sales",
            "depends_on": [],
        }
    ]

    error = workflow._validate_plan(bad_plan)

    assert error is not None
    assert "unsafe SQL" in error
