# Example Questions

This directory contains example questions to test Garfield.

## Files

- **simple_questions.txt** - Questions that work with the current single-query workflow
- **complex_questions.txt** - Questions that require multi-query planning (your task!)

## Using These Examples

### Test Simple Questions (Should Work)

```bash
# Start the server
uv run uvicorn src.api.main:app --reload

# Test a simple question
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What was the total revenue in Q1 2024?"}'
```

### Test Complex Questions (Won't Work Yet)

```bash
# This will fail or return incomplete results
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me customers who spent more than the average"}'
```

Your task is to make these complex questions work!

## Adding New Examples

Feel free to add your own test cases:
- Add to `simple_questions.txt` if it's a single-query case
- Add to `complex_questions.txt` if it requires multiple queries

## Testing in Python

You can also test programmatically:

```python
from src.workflows.simple_query import create_simple_workflow
from src.clients.athena_client import get_athena_client

# Create workflow
client = get_athena_client()
workflow = create_simple_workflow(client)

# Test simple question
result = workflow.invoke({
    "question": "What was the total revenue in Q1 2024?"
})
print(result["answer"])

# Test complex question (will fail)
result = workflow.invoke({
    "question": "Show me customers who spent more than average"
})
print(result["answer"])  # Incomplete or wrong
```

## Categorization

### Simple Questions
- **Single query**: Can be answered with one SQL query
- **Direct mapping**: Question → SQL is straightforward
- **No dependencies**: Doesn't need results from another query

### Complex Questions
- **Multiple queries**: Needs 2+ queries to answer fully
- **Dependencies**: Query B needs Query A's results
- **Synthesis**: Results must be combined and analyzed
- **Conditional logic**: Different queries based on intermediate results

## For Your Solution

When implementing multi-query planning:

1. **Pick 2-3 examples** from `complex_questions.txt` to target
2. **Implement support** for those patterns
3. **Document in WALKTHROUGH.md** how they work
4. **Show extensibility** - how to add new patterns

You don't need to support ALL complex questions - show that your approach is extensible.
