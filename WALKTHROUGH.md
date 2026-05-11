# Multi-Query Workflow Walkthrough

## Complex question selected

```text
Show me customers who spent more than the average in Q1 2024
```

This is complex because the second query depends on the result of the first query:

1. Calculate the average customer spend for Q1 2024.
2. Use that average as a threshold to find customers above average.
3. Synthesize both results into one user-facing answer.

---

## Graph overview

The implementation uses actual LangGraph APIs in `src/workflows/multi_query.py`.

```text
START
  -> classify_question
      -> simple_generate_sql -> simple_execute_query -> simple_generate_answer -> END
      -> create_query_plan -> validate_plan -> execute_next_step
          -> execute_next_step while executable steps remain
          -> synthesize_answer -> END
```

For this question, the classifier chooses the complex path because the question contains the marker `more than the average`.

---

## Step 1: Input state

```python
{
    "question": "Show me customers who spent more than the average in Q1 2024"
}
```

---

## Step 2: `classify_question`

The classifier uses deterministic markers for the prototype. The question is classified as complex.

State after node:

```python
{
    "question": "Show me customers who spent more than the average in Q1 2024",
    "is_complex": True,
    "metadata": {
        "workflow_type": "multi_query",
        "route_path": ["classify_question:complex"]
    }
}
```

Routing decision:

```text
is_complex == True -> create_query_plan
```

---

## Step 3: `create_query_plan`

The planner creates two dependent query steps.

### Sub-query 1

```sql
SELECT AVG(total_spend) AS average_spend
FROM customer_quarterly_spend
WHERE quarter = 'Q1-2024'
```

Purpose: calculate the average customer spend.

### Sub-query 2

```sql
SELECT c.customer_name, cqs.total_spend
FROM customer_quarterly_spend cqs
JOIN customers c ON cqs.customer_id = c.customer_id
WHERE cqs.quarter = 'Q1-2024'
  AND cqs.total_spend > {average_spend}
ORDER BY cqs.total_spend DESC
```

Purpose: find customers whose spend is above the average calculated in step 1.

State after node:

```python
{
    "plan": [
        {
            "step_id": "average_spend",
            "description": "Calculate the average customer spend in Q1 2024.",
            "depends_on": [],
            "status": "pending"
        },
        {
            "step_id": "customers_above_average",
            "description": "Find customers whose Q1 2024 spend is above the calculated average.",
            "depends_on": ["average_spend"],
            "input_bindings": {
                "average_spend": {
                    "source_step": "average_spend",
                    "column": "average_spend",
                    "row": 0
                }
            },
            "status": "pending"
        }
    ],
    "completed_steps": [],
    "failed_steps": [],
    "skipped_steps": [],
    "step_results": {}
}
```

---

## Step 4: `validate_plan`

The validator checks that:

- every step has a unique `step_id`
- every dependency references an existing step
- there are no dependency cycles
- every SQL template is SELECT-only

State change:

```python
{
    "metadata": {
        "route_path": [
            "classify_question:complex",
            "create_query_plan",
            "validate_plan"
        ]
    }
}
```

Routing decision:

```text
fatal_error is not set -> execute_next_step
```

---

## Step 5: First `execute_next_step`

The graph finds the first executable pending step: `average_spend`.

It has no dependencies, so it can run immediately.

Executed SQL:

```sql
SELECT AVG(total_spend) AS average_spend
FROM customer_quarterly_spend
WHERE quarter = 'Q1-2024'
```

Example state after execution:

```python
{
    "current_step_id": "average_spend",
    "completed_steps": ["average_spend"],
    "step_results": {
        "average_spend": {
            "columns": ["average_spend"],
            "rows": [[128664.62]]
        }
    }
}
```

Routing decision:

```text
A pending step exists and its dependency average_spend is completed -> execute_next_step again
```

---

## Step 6: Second `execute_next_step`

The graph now executes `customers_above_average`.

Before execution, it resolves this placeholder:

```text
{average_spend}
```

from:

```python
step_results["average_spend"]["rows"][0]["average_spend"]
```

Resolved SQL example:

```sql
SELECT c.customer_name, cqs.total_spend
FROM customer_quarterly_spend cqs
JOIN customers c ON cqs.customer_id = c.customer_id
WHERE cqs.quarter = 'Q1-2024'
  AND cqs.total_spend > 128664.62
ORDER BY cqs.total_spend DESC
```

Example state after execution:

```python
{
    "current_step_id": "customers_above_average",
    "completed_steps": [
        "average_spend",
        "customers_above_average"
    ],
    "step_results": {
        "average_spend": {
            "columns": ["average_spend"],
            "rows": [[128664.62]]
        },
        "customers_above_average": {
            "columns": ["customer_name", "total_spend"],
            "rows": [
                ["Global Bank Group", 412000.22],
                ["Industrial Solutions", 350500.18]
            ]
        }
    }
}
```

Routing decision:

```text
No executable pending steps remain -> synthesize_answer
```

---

## Step 7: `synthesize_answer`

The synthesis node combines the scalar result from step 1 with the customer rows from step 2.

Example final answer:

```text
The average customer spend in Q1 2024 was $128,664.62. Customers above this average were: Global Bank Group ($412,000.22), Industrial Solutions ($350,500.18).
```

Final response shape returned by `/chat`:

```json
{
  "answer": "The average customer spend in Q1 2024 was $128,664.62. Customers above this average were: Global Bank Group ($412,000.22), Industrial Solutions ($350,500.18).",
  "sql_query": "SELECT AVG(total_spend) AS average_spend FROM customer_quarterly_spend WHERE quarter = 'Q1-2024'",
  "execution_time_ms": 25,
  "metadata": {
    "workflow_type": "multi_query",
    "completed_steps": ["average_spend", "customers_above_average"],
    "failed_steps": [],
    "skipped_steps": [],
    "partial_answer": false,
    "executed_queries": [
      {
        "step_id": "average_spend",
        "sql": "SELECT AVG(total_spend) AS average_spend FROM customer_quarterly_spend WHERE quarter = 'Q1-2024'"
      },
      {
        "step_id": "customers_above_average",
        "sql": "SELECT c.customer_name, cqs.total_spend FROM customer_quarterly_spend cqs JOIN customers c ON cqs.customer_id = c.customer_id WHERE cqs.quarter = 'Q1-2024' AND cqs.total_spend > 128664.62 ORDER BY cqs.total_spend DESC"
      }
    ]
  }
}
```

---

## Error cases demonstrated by the implementation

The implementation handles more than the required three error cases:

1. **Unsupported complex question**: classifier marks a question as complex, but the deterministic planner cannot produce a supported plan. The workflow returns a clear message instead of unsafe SQL.
2. **Invalid plan**: validation fails if a step has missing dependencies, duplicate IDs, dependency cycles, or unsafe non-SELECT SQL.
3. **Query execution failure**: `QueryExecutionError` is caught. Retriable errors are retried up to three times; permanent errors fail the step.
4. **Missing dependency result**: if a dependent step cannot extract the required scalar/list value from an upstream result, it fails cleanly.
5. **Blocked dependent step**: when an upstream step fails, dependent steps are marked as skipped and the final response explains partial completion.

---

## Why this routing is appropriate

This workflow intentionally uses sequential execution for clarity and correctness. Although some analytical queries could be folded into one SQL statement, the exercise is specifically about decomposition, dependency tracking, execution order, partial result handling, and synthesis. The explicit plan makes each intermediate result inspectable and easy to discuss in the interview.
