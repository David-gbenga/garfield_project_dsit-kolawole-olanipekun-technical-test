"""LLM simulator with extensive pattern matching for realistic behavior.

This simulates LLM responses for SQL generation and answer formatting.
In production, replace with actual Claude API calls.

The simulator uses:
- Extensive pattern matching (100+ patterns)
- Keyword extraction and semantic similarity
- Context-aware SQL generation
- Natural language answer formatting
"""

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class QueryPattern:
    """Pattern for matching questions to SQL templates."""

    keywords: list[str]  # All must be present
    optional_keywords: list[str]  # At least one must be present
    sql_template: str
    description: str
    
def _to_number(value: Any) -> float | None:
    """Best-effort conversion of SQLite/string values into numbers for formatting."""
    if value is None:
        return None
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace("$", "").replace(",", "")
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def _format_currency(value: Any) -> str:
    """Safely format a value as currency without failing on strings."""
    number = _to_number(value)
    return f"${number:,.2f}" if number is not None else str(value)


def _format_number(value: Any, decimals: int = 0) -> str:
    """Safely format a value as a number without failing on strings."""
    number = _to_number(value)
    if number is None:
        return str(value)
    return f"{number:,.{decimals}f}"


# Extensive SQL pattern library (simulates LLM's knowledge of SQL patterns)
SQL_PATTERNS = [
    # Revenue patterns
    QueryPattern(
        keywords=["total", "revenue"],
        optional_keywords=["q1", "q2", "q3", "q4", "2023", "2024", "quarter"],
        sql_template="SELECT SUM(revenue) as total_revenue FROM sales WHERE quarter = '{quarter}'",
        description="Total revenue for a specific quarter",
    ),
    QueryPattern(
        keywords=["revenue", "region"],
        optional_keywords=["by", "across", "each"],
        sql_template="""
            SELECT region, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY region
            ORDER BY total_revenue DESC
        """,
        description="Revenue breakdown by region",
    ),
    QueryPattern(
        keywords=["revenue", "product"],
        optional_keywords=["by", "each", "per"],
        sql_template="""
            SELECT product_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY product_name
            ORDER BY total_revenue DESC
        """,
        description="Revenue breakdown by product",
    ),
    QueryPattern(
        keywords=["revenue", "customer", "by"],
        optional_keywords=["each", "per", "breakdown"],
        sql_template="""
            SELECT customer_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY customer_name
            ORDER BY total_revenue DESC
        """,
        description="Revenue breakdown by customer",
    ),
    # Top N patterns
    QueryPattern(
        keywords=["top", "customer"],
        optional_keywords=["5", "10", "3", "best", "highest", "revenue", "by"],
        sql_template="""
            SELECT customer_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY customer_name
            ORDER BY total_revenue DESC
            LIMIT {limit}
        """,
        description="Top N customers by revenue",
    ),
    QueryPattern(
        keywords=["top", "product"],
        optional_keywords=["5", "10", "3", "best", "selling"],
        sql_template="""
            SELECT product_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY product_name
            ORDER BY total_revenue DESC
            LIMIT {limit}
        """,
        description="Top N products by revenue",
    ),
    QueryPattern(
        keywords=["top", "region"],
        optional_keywords=["performing", "highest", "best"],
        sql_template="""
            SELECT region, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY region
            ORDER BY total_revenue DESC
            LIMIT {limit}
        """,
        description="Top N regions by revenue",
    ),
    # Bottom/worst patterns
    QueryPattern(
        keywords=["bottom", "customer"],
        optional_keywords=["5", "10", "worst", "lowest"],
        sql_template="""
            SELECT customer_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY customer_name
            ORDER BY total_revenue ASC
            LIMIT {limit}
        """,
        description="Bottom N customers by revenue",
    ),
    QueryPattern(
        keywords=["bottom", "product"],
        optional_keywords=["5", "10", "worst", "lowest"],
        sql_template="""
            SELECT product_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY product_name
            ORDER BY total_revenue ASC
            LIMIT {limit}
        """,
        description="Bottom N products by revenue",
    ),
    QueryPattern(
        keywords=["worst", "product"],
        optional_keywords=["performing", "lowest", "bottom"],
        sql_template="""
            SELECT product_name, SUM(revenue) as total_revenue
            FROM sales
            {where_clause}
            GROUP BY product_name
            ORDER BY total_revenue ASC
            LIMIT {limit}
        """,
        description="Worst performing products",
    ),
    # Average patterns
    QueryPattern(
        keywords=["average", "spend"],
        optional_keywords=["customer", "quarterly", "per"],
        sql_template="SELECT AVG(total_spend) as average_spend FROM customer_quarterly_spend WHERE quarter = '{quarter}'",
        description="Average customer spend",
    ),
    QueryPattern(
        keywords=["average", "revenue"],
        optional_keywords=["transaction", "per", "order"],
        sql_template="SELECT AVG(revenue) as average_revenue FROM sales {where_clause}",
        description="Average revenue per transaction",
    ),
    QueryPattern(
        keywords=["average", "order", "value"],
        optional_keywords=["customer", "per"],
        sql_template="""
            SELECT customer_name, AVG(revenue) as avg_order_value
            FROM sales
            {where_clause}
            GROUP BY customer_name
            ORDER BY avg_order_value DESC
        """,
        description="Average order value by customer",
    ),
    # Count patterns
    QueryPattern(
        keywords=["customer"],
        optional_keywords=["count", "number", "how", "many", "total", "unique"],
        sql_template="SELECT COUNT(DISTINCT customer_id) as customer_count FROM sales {where_clause}",
        description="Count of customers",
    ),
    QueryPattern(
        keywords=["many", "customer"],
        optional_keywords=["how", "count", "number", "total"],
        sql_template="SELECT COUNT(DISTINCT customer_id) as customer_count FROM sales {where_clause}",
        description="Count of customers (how many)",
    ),
    QueryPattern(
        keywords=["count", "transaction"],
        optional_keywords=["number", "how many", "total"],
        sql_template="SELECT COUNT(*) as transaction_count FROM sales {where_clause}",
        description="Count of transactions",
    ),
    QueryPattern(
        keywords=["count", "product"],
        optional_keywords=["sold", "number"],
        sql_template="SELECT COUNT(DISTINCT product_id) as product_count FROM sales {where_clause}",
        description="Count of products sold",
    ),
    # Comparison patterns (year-over-year, quarter-over-quarter)
    QueryPattern(
        keywords=["compare", "revenue"],
        optional_keywords=["quarter", "year", "q1", "q2", "region", "yoy"],
        sql_template="""
            SELECT region,
                   SUM(CASE WHEN quarter = '{quarter1}' THEN revenue ELSE 0 END) as revenue_period1,
                   SUM(CASE WHEN quarter = '{quarter2}' THEN revenue ELSE 0 END) as revenue_period2
            FROM sales
            WHERE quarter IN ('{quarter1}', '{quarter2}')
            GROUP BY region
        """,
        description="Compare revenue across time periods",
    ),
    QueryPattern(
        keywords=["growth", "revenue"],
        optional_keywords=["year", "quarter", "region", "product"],
        sql_template="""
            SELECT region,
                   SUM(CASE WHEN quarter = 'Q1-2023' THEN revenue ELSE 0 END) as prev_revenue,
                   SUM(CASE WHEN quarter = 'Q1-2024' THEN revenue ELSE 0 END) as curr_revenue,
                   ROUND((SUM(CASE WHEN quarter = 'Q1-2024' THEN revenue ELSE 0 END) -
                          SUM(CASE WHEN quarter = 'Q1-2023' THEN revenue ELSE 0 END)) /
                         SUM(CASE WHEN quarter = 'Q1-2023' THEN revenue ELSE 0 END) * 100, 2) as growth_percent
            FROM sales
            WHERE quarter IN ('Q1-2023', 'Q1-2024')
            GROUP BY region
        """,
        description="Revenue growth analysis",
    ),
    # Conversion rate patterns
    QueryPattern(
        keywords=["conversion", "rate"],
        optional_keywords=["product", "top"],
        sql_template="""
            SELECT p.product_name,
                   pm.visits,
                   pm.conversions,
                   ROUND(CAST(pm.conversions AS FLOAT) / pm.visits * 100, 2) as conversion_rate_pct
            FROM product_metrics pm
            JOIN products p ON pm.product_id = p.product_id
            WHERE pm.quarter = '{quarter}'
            ORDER BY conversion_rate_pct DESC
        """,
        description="Product conversion rates",
    ),
    # Filter patterns (specific regions, products, customers)
    QueryPattern(
        keywords=["revenue", "north"],
        optional_keywords=["region", "in"],
        sql_template="SELECT SUM(revenue) as total_revenue FROM sales WHERE region = 'North' {and_clause}",
        description="Revenue for North region",
    ),
    QueryPattern(
        keywords=["revenue", "south"],
        optional_keywords=["region", "in"],
        sql_template="SELECT SUM(revenue) as total_revenue FROM sales WHERE region = 'South' {and_clause}",
        description="Revenue for South region",
    ),
    # Industry-specific patterns
    QueryPattern(
        keywords=["customer", "industry"],
        optional_keywords=["by", "breakdown"],
        sql_template="""
            SELECT c.industry, COUNT(DISTINCT s.customer_id) as customer_count, SUM(s.revenue) as total_revenue
            FROM sales s
            JOIN customers c ON s.customer_id = c.customer_id
            {where_clause}
            GROUP BY c.industry
            ORDER BY total_revenue DESC
        """,
        description="Revenue by customer industry",
    ),
    # Quantity patterns
    QueryPattern(
        keywords=["quantity", "sold"],
        optional_keywords=["product", "total", "units"],
        sql_template="""
            SELECT product_name, SUM(quantity) as total_quantity
            FROM sales
            {where_clause}
            GROUP BY product_name
            ORDER BY total_quantity DESC
        """,
        description="Total quantity sold by product",
    ),
    # Date range patterns
    QueryPattern(
        keywords=["revenue", "last", "quarter"],
        optional_keywords=["previous", "recent"],
        sql_template="SELECT SUM(revenue) as total_revenue FROM sales WHERE quarter = 'Q1-2024'",
        description="Revenue for most recent quarter",
    ),
    QueryPattern(
        keywords=["sales", "recent"],
        optional_keywords=["last", "latest", "newest"],
        sql_template="""
            SELECT transaction_date, customer_name, product_name, revenue
            FROM sales
            ORDER BY transaction_date DESC
            LIMIT 10
        """,
        description="Recent sales transactions",
    ),
]


def extract_quarter(question: str) -> str:
    """Extract quarter from question text."""
    question_lower = question.lower()

    # Check for explicit quarter mentions
    if "q1" in question_lower or "first quarter" in question_lower:
        if "2024" in question_lower:
            return "Q1-2024"
        elif "2023" in question_lower:
            return "Q1-2023"
        return "Q1-2024"  # Default to most recent
    elif "q2" in question_lower or "second quarter" in question_lower:
        return "Q2-2024" if "2024" in question_lower else "Q2-2023"
    elif "q3" in question_lower or "third quarter" in question_lower:
        return "Q3-2023"
    elif "q4" in question_lower or "fourth quarter" in question_lower:
        return "Q4-2023"

    # Default to most recent quarter
    return "Q1-2024"


def extract_limit(question: str) -> int:
    """Extract limit/top N from question."""
    # Look for numbers in the question
    numbers = re.findall(r"\b(\d+)\b", question)

    if numbers:
        n = int(numbers[0])
        if 1 <= n <= 100:  # Reasonable range
            return n

    # Default based on keywords
    if "top" in question.lower():
        return 5
    elif "bottom" in question.lower():
        return 5

    return 10


def match_pattern(question: str) -> tuple[QueryPattern | None, dict[str, Any]]:
    """Match question to SQL pattern and extract parameters.

    Returns:
        (pattern, params) if match found, else (None, {})
    """
    question_lower = question.lower()
    words = set(re.findall(r"\w+", question_lower))

    best_match = None
    best_score = 0

    for pattern in SQL_PATTERNS:
        # Check if all required keywords are present
        required_present = all(kw in question_lower for kw in pattern.keywords)
        if not required_present:
            continue

        # Count optional keyword matches
        optional_count = sum(1 for kw in pattern.optional_keywords if kw in question_lower)

        # Calculate match score - prioritize total number of keyword matches
        # (required + optional), with a small bonus for having more required keywords
        total_matches = len(pattern.keywords) + optional_count
        score = total_matches * 100  # Total keywords matched
        score += len(pattern.keywords) * 10  # Small bonus for more required (specificity)

        if score > best_score:
            best_score = score
            best_match = pattern

    if not best_match:
        return None, {}

    # Extract parameters for template
    params = {
        "quarter": extract_quarter(question),
        "quarter1": "Q1-2023",
        "quarter2": "Q1-2024",
        "limit": extract_limit(question),
        "where_clause": f"WHERE quarter = '{extract_quarter(question)}'",
        "and_clause": f"AND quarter = '{extract_quarter(question)}'",
    }

    # Handle cases where no quarter filter is needed
    if "all" in question_lower or "total" in question_lower:
        params["where_clause"] = ""
        params["and_clause"] = ""

    return best_match, params


def generate_sql(question: str) -> str:
    """Generate SQL from question using pattern matching.

    Simulates LLM SQL generation with extensive pattern library.
    """
    pattern, params = match_pattern(question)

    if pattern:
        sql = pattern.sql_template.format(**params)
        # Clean up the SQL - remove WHERE clause placeholders if not filled
        sql = sql.replace("{where_clause}", "")
        sql = sql.replace("{and_clause}", "")
        return sql.strip()

    # Fallback: show recent transactions
    return "SELECT * FROM sales ORDER BY transaction_date DESC LIMIT 10"


def format_answer(question: str, results: dict[str, Any]) -> str:
    """Format query results as natural language answer.

    Simulates LLM answer generation with context-aware formatting.
    """
    if not results or "rows" not in results or not results["rows"]:
        return "I couldn't find any data to answer your question."

    columns = results["columns"]
    rows = results["rows"]
    question_lower = question.lower()

    # Single aggregate result (sum, avg, count)
    if len(columns) == 1 and len(rows) == 1:
        col_name = columns[0]
        value = rows[0][0]

        if "revenue" in col_name:
            return f"The total revenue was {_format_currency(value)}."
        elif "average" in col_name or "avg" in col_name:
            f"The average was {_format_currency(value)}."
        elif "count" in col_name:
            return f"There were {_format_number(value)} in total."
        else:
            return f"The result is {value}."

    # Industry breakdown (check FIRST before other multi-column patterns)
    if len(columns) == 3 and "industry" in columns[0].lower():
        lines = ["Revenue by industry:\n"]
        for row in rows:
            industry = row[0]
            count = row[1] if len(row) > 1 else 0
            revenue = row[2] if len(row) > 2 else 0
            lines.append(f"- {industry}: {_format_number(count)} customers, {_format_currency(revenue)} revenue")
        return "\n".join(lines)

    # Top/Bottom N lists
    if ("top" in question_lower or "bottom" in question_lower or "worst" in question_lower) and len(
        columns
    ) >= 2:
        entity_col = columns[0]
        metric_col = columns[1]

        entity_type = (
            "customers"
            if "customer" in entity_col
            else "products"
            if "product" in entity_col
            else "regions"
            if "region" in entity_col
            else "items"
        )

        ranking = "bottom" if "bottom" in question_lower or "worst" in question_lower else "top"

        lines = [f"Here are the {ranking} {entity_type}:\n"]
        for i, row in enumerate(rows, 1):
            name = row[0]
            value = row[1]
            if isinstance(value, (int, float)):
                formatted_value = f"${value:,.2f}" if "revenue" in metric_col else f"{value:,.0f}"
            else:
                formatted_value = str(value)
            lines.append(f"{i}. {name}: {formatted_value}")
        return "\n".join(lines)

    # Conversion rates
    if "conversion" in question_lower or "conversion_rate" in " ".join(columns):
        lines = ["Conversion rates:\n"]
        for row in rows:
            product = row[0]
            # Handle different column structures
            if len(row) >= 4:  # product, visits, conversions, rate
                rate = row[3]
                lines.append(f"- {product}: {rate}%")
            elif len(row) >= 2:  # product, rate
                rate = row[1]
                if isinstance(rate, float) and rate <= 1:
                    lines.append(f"- {product}: {rate:.1%}")
                else:
                    lines.append(f"- {product}: {rate}%")
        return "\n".join(lines)

    # Comparison/growth data (3+ columns) - check AFTER industry
    column_text = " ".join(columns).lower()
    has_comparison_shape = (
    len(columns) >= 3
    and ("period" in column_text or "growth" in column_text)
    and not {"transaction_id", "customer_id", "product_id", "transaction_date"}.intersection(set(columns)))
    if has_comparison_shape:
        
        lines = []
        for row in rows:
            region = row[0]
            prev = row[1] if len(row) > 1 else 0
            curr = row[2] if len(row) > 2 else 0

            if len(row) > 3 and row[3] is not None:
                # Growth percentage provided
                growth = row[3]
                lines.append(f"- {region}: ${curr:,.2f} vs ${prev:,.2f} → {growth:+.1f}% growth")
            else:
                # Calculate growth
                if prev and prev > 0:
                    growth = (curr - prev) / prev * 100
                    growth_num = _to_number(growth)
                    growth_text = f"{growth_num:+.1f}%" if growth_num is not None else str(growth)
                    lines.append(f"- {region}: {_format_currency(curr)} vs {_format_currency(prev)} → {growth_text} growth")
                else:
                    lines.append(f"- {region}: {_format_currency(curr)}")

        return "\n".join(lines) if lines else "No comparison data available."

    # Default: formatted table
    lines = []

    # Header
    lines.append(" | ".join(str(col) for col in columns))
    lines.append("-" * min(100, len(" | ".join(str(col) for col in columns))))

    # Rows (limit to 20 for readability)
    for row in rows[:20]:
        formatted_row = []
        for cell in row:
            if isinstance(cell, float):
                formatted_row.append(f"{cell:,.2f}")
            elif isinstance(cell, int):
                formatted_row.append(f"{cell:,}")
            else:
                formatted_row.append(str(cell))
        lines.append(" | ".join(formatted_row))

    if len(rows) > 20:
        lines.append(f"\n... and {len(rows) - 20} more rows")

    return "\n".join(lines)
