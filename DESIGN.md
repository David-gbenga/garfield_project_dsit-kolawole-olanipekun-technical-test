# Multi-Query Workflow Design

## Brief Summary of Approach

Garfield currently uses a linear single-query LangGraph workflow:

START → generate_sql → execute_query → generate_answer → END

This workflow is sufficient for simple questions but it is not enough for complex ones.

This design file explains my multi-query planning workflow that separates planning, dependency-aware execution and final synthesis.

## Proposed High Level Graph Structure

```text
┌──────────────┐
│    START     │
└──────┬───────┘
       │
       ▼
┌─────────────────────┐
│  classify_question  │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ route_by_complexity │
└──────┬──────────────┘
       │
       ├── Simple ─────────────────────┐
       │                                ▼
       │                    ┌──────────────────────┐
       │                    │ simple_query_workflow│
       │                    └──────────┬───────────┘
       │                               ▼
       │                         ┌─────────┐
       │                         │   END   │
       │                         └─────────┘
       │
       └── Complex
            │
            ▼
    ┌───────────────────┐
    │ create_query_plan │
    └─────────┬─────────┘
              │
              ▼
    ┌───────────────────┐
    │ execute_next_step │◄──────────────┐
    └─────────┬─────────┘               │
              │                         │
              ▼                         │
    ┌───────────────────┐               │
    │  should_continue? │── Yes ────────┘
    └─────────┬─────────┘
              │
              No
              ▼
    ┌───────────────────┐
    │ synthesize_answer │
    └─────────┬─────────┘
              ▼
        ┌─────────┐
        │   END   │
        └─────────┘
```

## Decomposition Strategy

-- How do you break down complex questions?
Complex questions are broken down by creating a node "Create Query Plan" which decomposes complex question into smaller steps .

### Chosen approach: Hybrid planning

I used a hybrid decomposition strategy:

1. **Rule-based classification and prototype planning** for the exercise.
2. **LLM-generated structured plans** as the production direction.
3. **Validation and execution safeguards** around any generated SQL or plan.

For the technical test, hardcoded planning is acceptable and safer because the repository already mocks LLM behaviour through `src/prompts/llm_simulator.py`. The goal is to demonstrate orchestration and state management, not prompt quality. Therefore, I would implement a small planner that detects known complex question types and emits a structured query plan.

Example supported pattern:

```text
Question:
"Show me customers who spent more than the average in Q1 2024"

Plan:
1. Calculate average customer spend in Q1 2024.
2. Use that average spend value to find customers above the threshold.
3. Synthesize both outputs into a final answer.
```

### Why not only one SQL query?

Some examples could technically be solved with subqueries or common table expressions. For example:

```sql
SELECT customer_id, total_spend
FROM customer_quarterly_spend
WHERE total_spend > (
    SELECT AVG(total_spend)
    FROM customer_quarterly_spend
    WHERE quarter = 'Q1-2024'
)
```

However, the task specifically asks for multi-turn query planning, dependency tracking, ordered execution, partial results, and synthesis. Therefore, the design intentionally models each query as an independent step, even when a single SQL query might be possible.

### Question classification

The classifier should identify whether a question is simple or complex.

A simple first implementation can use heuristics such as:

```python
def is_complex_question(question: str) -> bool:
    complex_markers = [
        "more than the average",
        "above average",
        "top 3",
        "top 5",
        "then",
        "compare",
        "drove growth",
        "identify which",
        "depends on",
        "conversion rate for our top",
    ]
    return any(marker in question.lower() for marker in complex_markers)
```

In production, this would be replaced or supplemented with an LLM planner that returns structured JSON. I would still validate the generated plan before execution.

### Query plan shape

Each complex question should be decomposed into a list of steps. Each step contains:

- `step_id`: stable identifier for dependency references.
- `description`: human-readable purpose of the step.
- `sql_template`: SQL with optional placeholders.
- `depends_on`: previous step IDs required before this query can run.
- `input_bindings`: mapping from a previous result field to a template variable.
- `status`: pending, running, completed, failed, skipped.
- `result`: query output after execution.
- `error`: failure details if any.

Example plan:

```python
[
    {
        "step_id": "average_spend",
        "description": "Calculate average customer spend for Q1 2024",
        "sql_template": """
            SELECT AVG(total_spend) AS average_spend
            FROM customer_quarterly_spend
            WHERE quarter = 'Q1-2024'
        """,
        "depends_on": [],
        "input_bindings": {},
    },
    {
        "step_id": "customers_above_average",
        "description": "Find customers whose Q1 2024 spend is above the calculated average",
        "sql_template": """
            SELECT c.customer_name, cqs.total_spend
            FROM customer_quarterly_spend cqs
            JOIN customers c ON cqs.customer_id = c.customer_id
            WHERE cqs.quarter = 'Q1-2024'
              AND cqs.total_spend > {average_spend}
            ORDER BY cqs.total_spend DESC
        """,
        "depends_on": ["average_spend"],
        "input_bindings": {
            "average_spend": {
                "source_step": "average_spend",
                "column": "average_spend",
                "row": 0
            }
        },
    }
]
```

---

## Dependency Tracking

### Chosen approach: explicit dependency graph

Dependencies should be represented explicitly using the `depends_on` field. This is clearer than relying only on placeholder names or natural language. It also makes routing easier in LangGraph.

For example:

```python
{
    "step_id": "customers_above_average",
    "depends_on": ["average_spend"]
}
```

This means `customers_above_average` cannot run until `average_spend` has completed successfully.

### Passing results between queries

Results flow through `input_bindings`. A dependent query can extract a value from a previous query result and inject it into the SQL template.

Example previous result:

```python
{
    "columns": ["average_spend"],
    "rows": [[45000.0]]
}
```

Binding:

```python
"average_spend": {
    "source_step": "average_spend",
    "column": "average_spend",
    "row": 0
}
```

Resolved SQL:

```sql
SELECT c.customer_name, cqs.total_spend
FROM customer_quarterly_spend cqs
JOIN customers c ON cqs.customer_id = c.customer_id
WHERE cqs.quarter = 'Q1-2024'
  AND cqs.total_spend > 45000.0
ORDER BY cqs.total_spend DESC
```

### Why explicit dependencies are better

Explicit dependencies make it possible to:

- Validate the plan before execution.
- Execute independent steps in parallel later.
- Skip dependent steps if upstream steps fail.
- Explain execution clearly in `WALKTHROUGH.md`.
- Debug which step introduced an error.

---

## Graph Structure

### Proposed LangGraph nodes

```text
classify_question
```

Determines whether the question should use the existing simple workflow or the new multi-query workflow.

```text
create_query_plan
```

Creates a structured list of sub-queries and dependencies.

```text
validate_plan
```

Checks that every dependency refers to an existing step, there are no cycles, SQL is SELECT-only, and required fields are present.

```text
execute_next_step
```

Finds the next pending step whose dependencies are satisfied, resolves placeholders using previous results, validates the final SQL, executes it, and stores the result.

```text
route_after_execution
```

Decides whether to execute another step, retry the failed step, synthesize a partial answer, or fail.

```text
synthesize_answer
```

Combines all successful step results into one natural language answer.

### Graph diagram

```text
                              ┌────────────────────┐
                              │       START        │
                              └─────────┬──────────┘
                                        │
                                        ▼
                              ┌────────────────────┐
                              │ classify_question  │
                              └─────────┬──────────┘
                                        │
                         ┌──────────────┴──────────────┐
                         ▼                             ▼
                ┌────────────────┐            ┌───────────────────┐
                │ simple workflow│            │ create_query_plan │
                └───────┬────────┘            └─────────┬─────────┘
                        │                               ▼
                        │                     ┌───────────────────┐
                        │                     │   validate_plan   │
                        │                     └─────────┬─────────┘
                        │                               ▼
                        │                     ┌───────────────────┐
                        │                     │ execute_next_step │◄─────┐
                        │                     └─────────┬─────────┘      │
                        │                               ▼                │
                        │                     ┌───────────────────┐      │
                        │                     │ route_after_exec  │──────┘
                        │                     └─────────┬─────────┘
                        │                               ▼
                        │                     ┌───────────────────┐
                        └────────────────────▶│ synthesize_answer │
                                              └─────────┬─────────┘
                                                        ▼
                                                       END
```

### Conditional routing logic

The graph needs two conditional routers.

#### Router 1: complexity route

```python
def route_by_complexity(state: MultiQueryState) -> str:
    if state.get("is_complex"):
        return "create_query_plan"
    return "simple_query"
```

#### Router 2: after step execution

```python
def route_after_execution(state: MultiQueryState) -> str:
    if state.get("fatal_error"):
        return "synthesize_answer"

    if has_failed_retriable_step(state):
        return "execute_next_step"

    if has_executable_pending_step(state):
        return "execute_next_step"

    return "synthesize_answer"
```

### Sequential execution for the test

Although the explicit dependency graph could support parallel execution, I would implement only sequential execution for the technical test because the requirements say basic sequential execution is sufficient.

Execution order:

```python
for step in plan:
    if dependencies_satisfied(step):
        execute(step)
    else:
        skip_or_wait(step)
```

---

## State Design

I would extend `src/workflows/state.py` with a new `MultiQueryState` while leaving the existing `QueryState` for the simple workflow.

```python
from typing import Any, Literal, TypedDict

StepStatus = Literal["pending", "running", "completed", "failed", "skipped"]

class QueryStep(TypedDict, total=False):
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

class MultiQueryState(TypedDict, total=False):
    question: str
    is_complex: bool
    plan: list[QueryStep]
    current_step_id: str
    completed_steps: list[str]
    failed_steps: list[str]
    skipped_steps: list[str]
    step_results: dict[str, dict[str, Any]]
    answer: str
    error: str
    fatal_error: bool
    partial_answer: bool
    metadata: dict[str, Any]
```

### Field explanation

| Field             | Purpose                                                                          |
| ----------------- | -------------------------------------------------------------------------------- |
| `question`        | Original user question from `/chat`.                                             |
| `is_complex`      | Whether the question needs multi-query orchestration.                            |
| `plan`            | Ordered list of query steps.                                                     |
| `current_step_id` | Step being executed or most recently executed.                                   |
| `completed_steps` | List of successfully completed step IDs.                                         |
| `failed_steps`    | Steps that failed after retries or due to permanent errors.                      |
| `skipped_steps`   | Steps skipped because dependencies failed.                                       |
| `step_results`    | Dictionary of step ID to query result.                                           |
| `answer`          | Final synthesized natural language answer.                                       |
| `error`           | User-facing or debug-friendly error summary.                                     |
| `fatal_error`     | Whether workflow should stop immediately.                                        |
| `partial_answer`  | Whether final answer is based on incomplete execution.                           |
| `metadata`        | Execution statistics such as number of queries, retries, route path, and timing. |

### Why this state shape?

The design keeps planning, execution, and synthesis data separate:

- `plan` describes what should happen.
- `step_results` stores what actually happened.
- `completed_steps`, `failed_steps`, and `skipped_steps` make routing simple.
- `metadata` keeps operational details out of the core answer logic.

This also makes the workflow easier to test because each node can be invoked with a small state fixture and its returned updates can be asserted.

---

## Error Handling

### Failure types

I would separate failures into two broad categories.

#### Transient failures

Examples:

- SQLite database locked.
- Temporary Athena timeout.
- Network issue.
- Rate limit from an external service.

Handling:

- Retry the same step.
- Use exponential backoff.
- Stop retrying after a small maximum, for example 2 or 3 attempts.

#### Permanent failures

Examples:

- Invalid SQL.
- Unknown table or column.
- Missing dependency result.
- Unsupported question pattern.
- Query returns no rows where a scalar dependency is required.

Handling:

- Mark the step as failed.
- Skip dependent steps.
- Return either a partial answer or an explanatory failure message.

### Retry strategy

The existing `QueryExecutionError` already contains a `retriable` flag. I would use that in `execute_next_step`.

Pseudocode:

```python
MAX_ATTEMPTS = 3

try:
    result = data_client.execute(resolved_sql)
    mark_completed(step, result)
except QueryExecutionError as error:
    if error.retriable and step["attempts"] < MAX_ATTEMPTS:
        increment_attempts(step)
        keep_status_pending(step)
    else:
        mark_failed(step, str(error), error.retriable)
```

### Partial result policy

My policy would be:

1. If the first step fails and there are no useful results, return a clear failure message.
2. If one or more steps succeed but a later step fails, return a partial answer and disclose which part could not be completed.
3. If a dependent step cannot run because its dependency failed, mark it as skipped and explain why.

Example response:

```text
I calculated the Q1 2024 average customer spend as $45,000, but I could not retrieve the list of customers above that average because the dependent query failed. Please retry or check the query logs.
```

This is better than silently failing or returning a misleading answer.

### Handling no rows

No rows are not always an error. For example, no customers above average would be a valid result. However, if a dependency step expects a scalar value and returns no rows, that should be treated as a permanent planning/execution failure.

---

## Synthesis Strategy

The final synthesis node should combine:

- Original question.
- Query plan descriptions.
- SQL queries executed.
- Results from each step.
- Any errors or skipped steps.

For the prototype, synthesis can be deterministic. For example, for the above-average customer query:

```text
The average customer spend in Q1 2024 was $X. The customers who spent more than this average were: A, B, C.
```

In production, this can be replaced with an LLM formatting call, but the prompt should include structured step results and explicit grounding instructions.

Example synthesis payload:

```python
{
    "question": "Show me customers who spent more than the average in Q1 2024",
    "steps": [
        {
            "description": "Calculate average spend",
            "sql": "SELECT AVG(total_spend) ...",
            "result": {"columns": ["average_spend"], "rows": [[45000.0]]}
        },
        {
            "description": "Find customers above average",
            "sql": "SELECT customer_name, total_spend ...",
            "result": {"columns": ["customer_name", "total_spend"], "rows": [["Acme", 70000.0]]}
        }
    ]
}
```

---

## API Integration

The current `/chat` endpoint uses:

```python
workflow = create_simple_workflow(data_client)
result = workflow.invoke({"question": request.question})
```

I would update it to use a new workflow factory:

```python
from src.workflows.multi_query import create_multi_query_workflow

workflow = create_multi_query_workflow(data_client)
result = workflow.invoke({"question": request.question})
```

The new workflow can route simple questions back through equivalent simple nodes, or it can call the existing simple workflow internally. To keep the codebase easy to reason about, I would initially reuse the same simple SQL generation and answer formatting functions for simple questions.

The response schema can remain backwards compatible:

```python
class ChatResponse(BaseModel):
    answer: str
    sql_query: str | None
    execution_time_ms: int
    metadata: dict | None
```

For multi-query responses, `sql_query` can contain the first query or be `None`, while `metadata` should include all executed SQL statements:

```python
metadata = {
    "workflow_type": "multi_query",
    "executed_queries": [
        {"step_id": "average_spend", "sql": "..."},
        {"step_id": "customers_above_average", "sql": "..."}
    ],
    "completed_steps": ["average_spend", "customers_above_average"],
    "failed_steps": [],
    "partial_answer": False
}
```

---

## Example: Above-Average Customer Spend

Input:

```text
Show me customers who spent more than the average in Q1 2024
```

Plan:

```text
Step 1: Calculate average customer spend for Q1 2024.
Step 2: Use Step 1 result as a threshold to find customers above the average.
Step 3: Synthesize the average and customer list into one response.
```

Step 1 SQL:

```sql
SELECT AVG(total_spend) AS average_spend
FROM customer_quarterly_spend
WHERE quarter = 'Q1-2024'
```

Step 2 SQL after binding:

```sql
SELECT c.customer_name, cqs.total_spend
FROM customer_quarterly_spend cqs
JOIN customers c ON cqs.customer_id = c.customer_id
WHERE cqs.quarter = 'Q1-2024'
  AND cqs.total_spend > 45000.0
ORDER BY cqs.total_spend DESC
```

Final answer:

```text
The average customer spend in Q1 2024 was $45,000. Customers above this average were Assembly Line Systems, TechVision Corp, and Global Bank Group, ranked by total spend.
```

---

## Trade-offs

### Alternative 1: Single LLM call that outputs the full plan

This would be closer to a production approach. The LLM could return a JSON plan with all steps and dependencies.

Pros:

- Flexible across many question types.
- Less manual pattern coding.
- Better at understanding varied natural language.

Cons:

- Needs robust JSON validation.
- Can generate unsafe or invalid SQL.
- Harder to test deterministically.
- More prompt engineering and evaluation required.

For the test, I would not start here because mocked deterministic planning better demonstrates the orchestration logic within the limited time.

### Alternative 2: Iterative agentic planning

In this approach, the agent decides the next query after seeing the previous result.

Pros:

- Useful for exploratory analysis.
- Handles unknown follow-up paths.
- Can stop early when enough information is available.

Cons:

- More complex control flow.
- Higher risk of loops.
- Harder to guarantee cost and latency.
- More difficult to test.

I would consider this later for open-ended analytical questions, but not for the first implementation.

### Alternative 3: Convert everything into one SQL query

Some dependent questions can be solved using subqueries, CTEs, or window functions.

Pros:

- Fewer round trips to the database.
- Potentially faster for some analytical queries.
- Simpler API response shape.

Cons:

- Does not satisfy the multi-turn planning requirement.
- Harder to explain intermediate reasoning.
- Harder to recover partial results.
- Less suitable for queries where later steps depend on inspecting previous outputs.

I would support this as an optimisation later, but not as the core design.

### Chosen trade-off

For the exercise, I would choose explicit sequential planning with deterministic patterns. It is simple, testable, compatible with LangGraph, and directly addresses the required behaviours: decomposition, dependency tracking, ordered execution, failure handling, and synthesis.

---

## Limitations

This design has the following limitations:

1. The prototype planner will only support a limited number of known complex patterns.
2. Rule-based decomposition may miss valid paraphrases.
3. Sequential execution is simpler but slower than parallel execution for independent queries.
4. SQL safety checks are basic and should be strengthened for production.
5. The synthesis layer may be deterministic at first and less natural than an LLM-generated answer.
6. There is no semantic schema understanding unless added to the planner or prompt layer.

These limitations are acceptable for the exercise because the focus is on graph orchestration and engineering judgement rather than building a complete production BI agent.

---

## Testing Strategy

### Unit tests

I would test the planner independently.

Examples:

```python
def test_planner_detects_above_average_question():
    plan = create_plan("Show me customers who spent more than the average in Q1 2024")
    assert len(plan) == 2
    assert plan[1]["depends_on"] == ["average_spend"]
```

Test dependency resolution:

```python
def test_resolve_sql_uses_previous_step_result():
    state = {
        "step_results": {
            "average_spend": {
                "columns": ["average_spend"],
                "rows": [[45000.0]]
            }
        }
    }
    sql = resolve_step_sql(step, state)
    assert "45000.0" in sql
```

Test error handling:

```python
def test_dependent_step_skipped_when_dependency_fails():
    state = run_workflow_with_failed_first_step()
    assert "customers_above_average" in state["skipped_steps"]
    assert state["partial_answer"] is True
```

### Workflow tests

I would test the compiled LangGraph workflow end-to-end with the local SQLite client:

```python
def test_multi_query_above_average_customers():
    result = workflow.invoke({
        "question": "Show me customers who spent more than the average in Q1 2024"
    })
    assert result["answer"]
    assert result["metadata"]["workflow_type"] == "multi_query"
    assert len(result["metadata"]["executed_queries"]) == 2
```

### API tests

I would add a FastAPI test to confirm `/chat` returns a multi-query answer without breaking existing simple-question behaviour.

```python
def test_chat_endpoint_complex_question():
    response = client.post(
        "/chat",
        json={"question": "Show me customers who spent more than the average in Q1 2024"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "average" in data["answer"].lower()
    assert data["metadata"]["workflow_type"] == "multi_query"
```

### Manual tests

Use the existing README pattern:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me customers who spent more than the average in Q1 2024"}'
```

PowerShell equivalent:

```powershell
Invoke-WebRequest `
  -Uri "http://localhost:8000/chat" `
  -Method POST `
  -Headers @{ "Content-Type" = "application/json" } `
  -Body '{"question": "Show me customers who spent more than the average in Q1 2024"}'
```

### Correctness validation

For analytical correctness, I would compare workflow output against direct SQL run manually in SQLite. This confirms that the multi-step workflow returns the same business answer as a known-good SQL statement.

---

## Future Extensions

If this were being productionised, I would extend the design with:

1. LLM-based structured JSON planning with schema validation.
2. A query planner evaluator that scores plan confidence.
3. Parallel execution for independent query branches.
4. Query cost estimation and row-limit controls.
5. Stronger SQL parsing using a library rather than string checks.
6. Human-in-the-loop review for risky or high-cost queries.
7. Persistent conversation memory for follow-up questions.
8. Streaming responses for long-running analysis.
9. Observability with request IDs, route traces, query timings, and step-level logs.
10. A golden dataset of complex questions for regression testing.

---

## Summary

This design extends Garfield from a single-query workflow into a dependency-aware multi-query planner. The key decision is to represent complex questions as explicit query plans, execute those plans through LangGraph one step at a time, pass results through structured bindings, and synthesize the final answer with clear handling of partial failure. The approach is intentionally simple enough for the technical test while creating clear extension points for production-grade LLM planning, parallel execution, and stronger governance.
