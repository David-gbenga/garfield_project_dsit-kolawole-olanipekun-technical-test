"""Tests for the sophisticated LLM simulator."""

import pytest
from src.prompts.llm_simulator import (
    generate_sql,
    format_answer,
    match_pattern,
    extract_quarter,
    extract_limit,
)


class TestQuarterExtraction:
    """Test quarter extraction from questions."""

    def test_extract_q1_2024(self):
        assert extract_quarter("What was revenue in Q1 2024?") == "Q1-2024"

    def test_extract_q2_2023(self):
        assert extract_quarter("Show me Q2 2023 data") == "Q2-2023"

    def test_extract_first_quarter(self):
        assert extract_quarter("First quarter 2024 revenue") == "Q1-2024"

    def test_default_to_recent(self):
        assert extract_quarter("What was total revenue?") == "Q1-2024"


class TestLimitExtraction:
    """Test limit/top N extraction from questions."""

    def test_extract_top_5(self):
        assert extract_limit("Show me top 5 customers") == 5

    def test_extract_top_10(self):
        assert extract_limit("What are the 10 best products?") == 10

    def test_extract_bottom_3(self):
        assert extract_limit("Show bottom 3 regions") == 3

    def test_default_top(self):
        assert extract_limit("Show top customers") == 5

    def test_default_bottom(self):
        assert extract_limit("Show bottom products") == 5


class TestPatternMatching:
    """Test SQL pattern matching."""

    def test_match_total_revenue(self):
        pattern, params = match_pattern("What was the total revenue in Q1 2024?")
        assert pattern is not None
        assert "total" in pattern.keywords
        assert "revenue" in pattern.keywords
        assert params["quarter"] == "Q1-2024"

    def test_match_top_customers(self):
        pattern, params = match_pattern("Who are the top 10 customers?")
        assert pattern is not None
        assert "top" in pattern.keywords
        assert "customer" in pattern.keywords
        assert params["limit"] == 10

    def test_match_bottom_products(self):
        pattern, params = match_pattern("Show me the bottom 5 products")
        assert pattern is not None
        assert "bottom" in pattern.keywords

    def test_match_average_spend(self):
        pattern, params = match_pattern("What was the average spend in Q2 2024?")
        assert pattern is not None
        assert "average" in pattern.keywords
        assert "spend" in pattern.keywords

    def test_match_conversion_rate(self):
        pattern, params = match_pattern("What are the conversion rates?")
        assert pattern is not None
        assert "conversion" in pattern.keywords
        assert "rate" in pattern.keywords

    def test_no_match_fallback(self):
        pattern, params = match_pattern("Some random unrelated question")
        assert pattern is None
        assert params == {}


class TestSQLGeneration:
    """Test SQL generation from questions."""

    def test_generate_total_revenue(self):
        sql = generate_sql("What was the total revenue in Q1 2024?")
        assert "SUM(revenue)" in sql
        assert "Q1-2024" in sql

    def test_generate_top_customers(self):
        sql = generate_sql("Who are the top 5 customers by revenue?")
        assert "customer_name" in sql
        assert "SUM(revenue)" in sql
        assert "ORDER BY" in sql
        assert "DESC" in sql
        assert "LIMIT 5" in sql

    def test_generate_bottom_products(self):
        sql = generate_sql("Show me the bottom 3 products")
        assert "product_name" in sql
        assert "ORDER BY" in sql
        assert "ASC" in sql
        assert "LIMIT 3" in sql

    def test_generate_average_spend(self):
        sql = generate_sql("What was the average customer spend?")
        assert "AVG(total_spend)" in sql
        assert "customer_quarterly_spend" in sql

    def test_generate_conversion_rate(self):
        sql = generate_sql("What are the product conversion rates?")
        assert "conversion" in sql.lower()
        assert "product_metrics" in sql
        assert "JOIN" in sql

    def test_generate_revenue_by_region(self):
        sql = generate_sql("Show me revenue by region")
        assert "region" in sql
        assert "SUM(revenue)" in sql
        assert "GROUP BY region" in sql

    def test_generate_count_customers(self):
        sql = generate_sql("How many customers do we have?")
        assert "COUNT" in sql
        assert "customer" in sql.lower()

    def test_fallback_sql(self):
        sql = generate_sql("Completely unrelated question")
        assert "SELECT" in sql
        assert "sales" in sql


class TestAnswerFormatting:
    """Test natural language answer formatting."""

    def test_format_total_revenue(self):
        result = {
            "columns": ["total_revenue"],
            "rows": [[2300000.50]]
        }
        answer = format_answer("What was total revenue?", result)
        assert "total revenue" in answer.lower()
        assert "$2,300,000.50" in answer

    def test_format_top_customers(self):
        result = {
            "columns": ["customer_name", "total_revenue"],
            "rows": [
                ["Acme Corp", 450000],
                ["TechStart Inc", 380000],
                ["Global Industries", 320000],
            ]
        }
        answer = format_answer("Who are the top customers?", result)
        assert "top customers" in answer.lower()
        assert "Acme Corp" in answer
        assert "$450,000" in answer
        assert "1." in answer  # Numbered list

    def test_format_bottom_products(self):
        result = {
            "columns": ["product_name", "total_revenue"],
            "rows": [
                ["Product A", 1000],
                ["Product B", 2000],
            ]
        }
        answer = format_answer("Show me the worst performing products", result)
        assert "bottom" in answer.lower()
        assert "Product A" in answer

    def test_format_comparison(self):
        result = {
            "columns": ["region", "prev_revenue", "curr_revenue"],
            "rows": [
                ["North", 100000, 120000],
                ["South", 80000, 95000],
            ]
        }
        answer = format_answer("Compare revenue by region", result)
        assert "North" in answer
        assert "South" in answer
        assert "120,000" in answer
        assert "growth" in answer.lower()

    def test_format_conversion_rates(self):
        result = {
            "columns": ["product_name", "visits", "conversions", "conversion_rate_pct"],
            "rows": [
                ["Product A", 1000, 150, 15.0],
                ["Product B", 800, 100, 12.5],
            ]
        }
        answer = format_answer("What are the conversion rates?", result)
        assert "conversion" in answer.lower()
        assert "Product A" in answer
        assert "15" in answer or "15.0" in answer

    def test_format_industry_breakdown(self):
        result = {
            "columns": ["industry", "customer_count", "total_revenue"],
            "rows": [
                ["Technology", 25, 500000],
                ["Healthcare", 15, 300000],
            ]
        }
        answer = format_answer("Show revenue by industry", result)
        assert "industry" in answer.lower()
        assert "Technology" in answer
        assert "25 customers" in answer

    def test_format_average(self):
        result = {
            "columns": ["average_spend"],
            "rows": [[15000.75]]
        }
        answer = format_answer("What was the average spend?", result)
        assert "average" in answer.lower()
        assert "$15,000.75" in answer

    def test_format_count(self):
        result = {
            "columns": ["customer_count"],
            "rows": [[42]]
        }
        answer = format_answer("How many customers?", result)
        assert "42" in answer

    def test_format_empty_results(self):
        result = {
            "columns": [],
            "rows": []
        }
        answer = format_answer("Some question", result)
        assert "couldn't find" in answer.lower()

    def test_format_table_default(self):
        result = {
            "columns": ["col1", "col2", "col3"],
            "rows": [[1, 2, 3], [4, 5, 6]]
        }
        answer = format_answer("Generic question", result)
        assert "col1" in answer
        assert "col2" in answer
        assert "|" in answer  # Table separator


class TestRealisticQuestions:
    """Test with realistic business questions."""

    def test_quarterly_revenue_question(self):
        sql = generate_sql("What was our total revenue in Q4 2023?")
        assert "SUM(revenue)" in sql
        assert "Q4-2023" in sql

    def test_customer_ranking_question(self):
        sql = generate_sql("Show me the top 3 customers by revenue")
        assert "customer_name" in sql
        assert "LIMIT 3" in sql
        assert "DESC" in sql

    def test_regional_comparison_question(self):
        sql = generate_sql("Compare Q1 2024 revenue to Q1 2023 by region")
        assert "region" in sql
        assert "CASE WHEN" in sql or "Q1-2023" in sql

    def test_product_performance_question(self):
        sql = generate_sql("Which products have the highest conversion rates?")
        assert "conversion" in sql.lower()
        assert "product" in sql.lower()

    def test_customer_count_question(self):
        sql = generate_sql("How many unique customers purchased in Q1 2024?")
        assert "COUNT" in sql
        assert "customer" in sql.lower()
