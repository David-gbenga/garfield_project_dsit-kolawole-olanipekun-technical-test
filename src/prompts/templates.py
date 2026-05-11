"""LLM prompt templates.

This module provides the interface for LLM calls.
In production, these would call real Claude API.
For testing, they use the llm_simulator module.
"""

from typing import Any

from src.prompts.llm_simulator import format_answer, generate_sql


def generate_sql_prompt(question: str) -> str:
    """Generate SQL query from natural language question.

    In production, this would be:

    ```python
    prompt = f'''You are a SQL expert for a business intelligence system.

    Generate a SQL query to answer: {question}

    Available tables:
    - sales (customer_id, customer_name, product_id, product_name, region,
             revenue, quantity, quarter, transaction_date)
    - customers (customer_id, customer_name, industry, employee_count)
    - customer_quarterly_spend (customer_id, quarter, total_spend, transaction_count)
    - products (product_id, product_name, category, unit_price)
    - product_metrics (product_id, quarter, visits, conversions)

    Return only the SQL query, no explanation.'''

    return claude_api.call(prompt)
    ```

    For testing, we use a pattern-based simulator.
    """
    return generate_sql(question)


def format_answer_prompt(question: str, results: dict[str, Any]) -> str:
    """Format query results into natural language answer.

    In production, this would be:

    ```python
    prompt = f'''Format these SQL query results as a natural language answer.

    Question: {question}
    Results: {json.dumps(results, indent=2)}

    Provide a clear, concise answer in 1-3 sentences.'''

    return claude_api.call(prompt)
    ```

    For testing, we use a pattern-based formatter.
    """
    return format_answer(question, results)
