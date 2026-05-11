"""Dependency-aware multi-query workflow for complex BI questions.

This module extends the existing simple Garfield workflow instead of replacing it.
Simple questions are routed through the original single-query nodes; complex
questions are decomposed into ordered query steps and executed with LangGraph.

The planner is intentionally deterministic for the technical exercise. In a
production system, the `create_query_plan_node` implementation could be replaced
with an LLM that returns a validated structured plan.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from langgraph.graph import END, StateGraph

from src.clients.base import DataClient
from src.prompts.templates import format_answer_prompt, generate_sql_prompt
from src.utils.exceptions import QueryExecutionError, QueryGenerationError
from src.utils.logger import get_logger
from src.workflows.state import MultiQueryState, QueryStep

logger = get_logger(__name__)

MAX_STEP_ATTEMPTS = 3


class MultiQueryWorkflow:
    """LangGraph workflow for simple and complex questions.

    The graph supports two paths:
    - simple questions: existing generate SQL -> execute -> answer path
    - complex questions: classify -> plan -> validate -> execute steps -> synthesize
    """

    def __init__(self, data_client: DataClient):
        self.data_client = data_client

    # Classification and Routing

    def classify_question_node(self, state: MultiQueryState) -> dict[str, Any]:
        """Decide whether the question needs multi-query planning."""
        question = state["question"]
        question_lower = question.lower()

        complex_markers = [
            "more than the average",
            "above average",
            "spent more than average",
            "spent more than the average",
            "top 3",
            "conversion rate for our top",
            "conversion rate for the top",
            "compare q1 revenue",
            "drove the most growth",
            "growth drivers",
        ]
        is_complex = any(marker in question_lower for marker in complex_markers)
        route_path = ["classify_question:complex" if is_complex else "classify_question:simple"]

        logger.info("question_classified", is_complex=is_complex, question=question)
        return {
            "is_complex": is_complex,
            "metadata": {
                "workflow_type": "multi_query" if is_complex else "simple_query",
                "route_path": route_path,
            },
        }

    def route_by_complexity(self, state: MultiQueryState) -> str:
        """Conditional edge used by LangGraph after classification."""
        return "create_query_plan" if state.get("is_complex") else "simple_generate_sql"

    # Simple path: same behaviour as existing simple workflow

    def simple_generate_sql_node(self, state: MultiQueryState) -> dict[str, Any]:
        question = state["question"]
        try:
            sql_query = generate_sql_prompt(question)
            return {
                "sql_query": sql_query,
                "metadata": self._append_route(state, "simple_generate_sql"),
            }
        except Exception as exc:
            raise QueryGenerationError(f"Failed to generate SQL: {exc}") from exc

    def simple_execute_query_node(self, state: MultiQueryState) -> dict[str, Any]:
        sql_query = state.get("sql_query")
        if not sql_query:
            return {
                "error": "No SQL query to execute",
                "metadata": self._append_route(state, "simple_execute_query:error"),
            }

        try:
            result = self.data_client.execute(sql_query)
            return {
                "results": result.to_dict(),
                "metadata": self._append_route(
                    state,
                    "simple_execute_query",
                    executed_queries=[{"step_id": "simple_query", "sql": sql_query}],
                ),
            }
        except QueryExecutionError as exc:
            return {
                "error": f"Query execution failed: {exc}",
                "metadata": self._append_route(state, "simple_execute_query:error"),
            }

    def simple_generate_answer_node(self, state: MultiQueryState) -> dict[str, Any]:
        question = state["question"]
        results = state.get("results")
        if not results:
            return {"answer": "I couldn't retrieve the data to answer your question."}

        try:
            answer = format_answer_prompt(question, results)
        except Exception as exc:
            logger.error("simple_answer_generation_failed", error=str(exc))
            answer = f"I retrieved the data but couldn't format an answer: {exc}"

        return {
            "answer": answer,
            "metadata": self._append_route(state, "simple_generate_answer"),
        }

    # Complex path: plan, validate, execute, synthesize

    def create_query_plan_node(self, state: MultiQueryState) -> dict[str, Any]:
        """Create a deterministic query plan for supported complex patterns.

        Error case #1: unsupported complex pattern.
        If the classifier sends a question here but no plan can be produced,
        the workflow returns a controlled error rather than generating unsafe SQL.
        """
        question = state["question"]
        question_lower = question.lower()

        if "average" in question_lower and "customer" in question_lower:
            plan = self._above_average_customer_plan()
        elif (
            "conversion" in question_lower
            and "top" in question_lower
            and "product" in question_lower
        ):
            plan = self._top_products_conversion_plan()
        elif (
            "compare" in question_lower
            and "revenue" in question_lower
            and "region" in question_lower
        ):
            plan = self._regional_growth_driver_plan()
        else:
            error = (
                "I recognised this as a complex question, but this prototype only supports "
                "above-average customer spend, top-product conversion rate, and Q1 regional "
                "growth-driver questions."
            )
            return {
                "plan": [],
                "error": error,
                "fatal_error": True,
                "metadata": self._append_route(state, "create_query_plan:unsupported"),
            }

        return {
            "plan": plan,
            "completed_steps": [],
            "failed_steps": [],
            "skipped_steps": [],
            "step_results": {},
            "metadata": self._append_route(
                state,
                "create_query_plan",
                planned_steps=[
                    {
                        "step_id": step["step_id"],
                        "description": step["description"],
                        "depends_on": step.get("depends_on", []),
                    }
                    for step in plan
                ],
            ),
        }

    def validate_plan_node(self, state: MultiQueryState) -> dict[str, Any]:
        """Validate dependencies and SQL safety before execution.

        Error case #2: invalid plan shape, missing dependencies, cycles, or unsafe SQL.
        """
        if state.get("fatal_error"):
            return {"metadata": self._append_route(state, "validate_plan:skipped")}

        plan = state.get("plan", [])
        error = self._validate_plan(plan)
        if error:
            return {
                "error": error,
                "fatal_error": True,
                "metadata": self._append_route(state, "validate_plan:failed"),
            }

        return {"metadata": self._append_route(state, "validate_plan")}

    def execute_next_step_node(self, state: MultiQueryState) -> dict[str, Any]:
        """Execute the next pending query whose dependencies are satisfied.

        Error case #3: query execution failure. Retriable failures are retried up to
        MAX_STEP_ATTEMPTS. Permanent failures mark the step failed and skip dependants.

        Error case #4: dependency binding failure. If a dependent SQL template needs
        a scalar value from an earlier step and that value is missing, the step fails
        cleanly and downstream steps are skipped.
        """
        plan = copy.deepcopy(state.get("plan", []))
        completed_steps = list(state.get("completed_steps", []))
        failed_steps = list(state.get("failed_steps", []))
        skipped_steps = list(state.get("skipped_steps", []))
        step_results = dict(state.get("step_results", {}))

        if state.get("fatal_error"):
            return {"metadata": self._append_route(state, "execute_next_step:skipped")}

        # If any pending step depends on a failed/skipped step, skip it immediately.
        newly_skipped = self._skip_blocked_steps(plan, failed_steps, skipped_steps)
        skipped_steps.extend(newly_skipped)

        step = self._find_next_executable_step(plan, completed_steps, failed_steps, skipped_steps)
        if step is None:
            return {
                "plan": plan,
                "skipped_steps": skipped_steps,
                "metadata": self._append_route(state, "execute_next_step:none_ready"),
            }

        step_id = step["step_id"]
        step["status"] = "running"
        step["attempts"] = int(step.get("attempts", 0)) + 1

        try:
            resolved_sql = self._resolve_sql(step, step_results)
            if not self._is_select_only(resolved_sql):
                raise QueryExecutionError(
                    f"Unsafe SQL rejected for step '{step_id}'. Only SELECT queries are allowed.",
                    retriable=False,
                )
            if not self.data_client.validate_query(resolved_sql):
                raise QueryExecutionError(
                    f"SQL validation failed for step '{step_id}'.", retriable=False
                )

            result = self.data_client.execute(resolved_sql)
            step["resolved_sql"] = resolved_sql
            step["status"] = "completed"
            step["result"] = result.to_dict()
            step_results[step_id] = result.to_dict()
            completed_steps.append(step_id)

            metadata = self._append_route(
                state,
                f"execute_next_step:{step_id}:completed",
                executed_queries=[{"step_id": step_id, "sql": resolved_sql}],
            )
            return {
                "plan": plan,
                "current_step_id": step_id,
                "completed_steps": completed_steps,
                "failed_steps": failed_steps,
                "skipped_steps": skipped_steps,
                "step_results": step_results,
                "metadata": metadata,
            }

        except QueryExecutionError as exc:
            step["error"] = str(exc)
            step["retriable"] = exc.retriable

            if exc.retriable and step["attempts"] < MAX_STEP_ATTEMPTS:
                step["status"] = "pending"
                route = f"execute_next_step:{step_id}:retry_{step['attempts']}"
            else:
                step["status"] = "failed"
                if step_id not in failed_steps:
                    failed_steps.append(step_id)
                blocked = self._skip_blocked_steps(plan, failed_steps, skipped_steps)
                skipped_steps.extend(blocked)
                route = f"execute_next_step:{step_id}:failed"

            return {
                "plan": plan,
                "current_step_id": step_id,
                "failed_steps": failed_steps,
                "skipped_steps": skipped_steps,
                "partial_answer": bool(completed_steps),
                "error": str(exc),
                "metadata": self._append_route(state, route),
            }

    def route_after_execution(self, state: MultiQueryState) -> str:
        """Conditional edge used by LangGraph to continue or synthesize."""
        if state.get("fatal_error"):
            return "synthesize_answer"

        plan = state.get("plan", [])
        completed = set(state.get("completed_steps", []))
        failed = set(state.get("failed_steps", []))
        skipped = set(state.get("skipped_steps", []))

        for step in plan:
            if (
                step["step_id"] in completed
                or step["step_id"] in failed
                or step["step_id"] in skipped
            ):
                continue
            if all(dep in completed for dep in step.get("depends_on", [])):
                return "execute_next_step"

        return "synthesize_answer"

    def synthesize_answer_node(self, state: MultiQueryState) -> dict[str, Any]:
        """Create one final natural-language answer from all step results."""
        question = state["question"]
        if not state.get("is_complex"):
            return {"metadata": self._append_route(state, "synthesize_answer:simple_skip")}

        if state.get("fatal_error") and not state.get("step_results"):
            return {
                "answer": state.get("error", "The complex query could not be planned."),
                "metadata": self._append_route(state, "synthesize_answer:fatal"),
            }

        question_lower = question.lower()
        step_results = state.get("step_results", {})
        failed_steps = state.get("failed_steps", [])
        skipped_steps = state.get("skipped_steps", [])

        if "average" in question_lower and "customer" in question_lower:
            answer = self._synthesize_above_average(step_results, failed_steps, skipped_steps)
        elif "conversion" in question_lower and "top" in question_lower:
            answer = self._synthesize_top_product_conversion(
                step_results, failed_steps, skipped_steps
            )
        elif "compare" in question_lower and "revenue" in question_lower:
            answer = self._synthesize_regional_growth(step_results, failed_steps, skipped_steps)
        else:
            answer = self._generic_synthesis(state)

        metadata = self._append_route(
            state,
            "synthesize_answer",
            completed_steps=state.get("completed_steps", []),
            failed_steps=failed_steps,
            skipped_steps=skipped_steps,
            partial_answer=bool(failed_steps or skipped_steps),
        )
        sql_query = None
        executed = metadata.get("executed_queries", [])
        if executed:
            sql_query = executed[0]["sql"]

        return {
            "answer": answer,
            "sql_query": sql_query,
            "metadata": metadata,
        }

    # Plan builders

    def _above_average_customer_plan(self) -> list[QueryStep]:
        return [
            {
                "step_id": "average_spend",
                "description": "Calculate the average customer spend in Q1 2024.",
                "sql_template": """
                    SELECT AVG(total_spend) AS average_spend
                    FROM customer_quarterly_spend
                    WHERE quarter = 'Q1-2024'
                """,
                "depends_on": [],
                "input_bindings": {},
                "status": "pending",
                "attempts": 0,
            },
            {
                "step_id": "customers_above_average",
                "description": "Find customers whose Q1 2024 spend is above the calculated average.",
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
                        "row": 0,
                    }
                },
                "status": "pending",
                "attempts": 0,
            },
        ]

    def _top_products_conversion_plan(self) -> list[QueryStep]:
        return [
            {
                "step_id": "top_products",
                "description": "Identify the top 3 products by revenue in Q1 2024.",
                "sql_template": """
                    SELECT product_id, product_name, SUM(revenue) AS total_revenue
                    FROM sales
                    WHERE quarter = 'Q1-2024'
                    GROUP BY product_id, product_name
                    ORDER BY total_revenue DESC
                    LIMIT 3
                """,
                "depends_on": [],
                "input_bindings": {},
                "status": "pending",
                "attempts": 0,
            },
            {
                "step_id": "top_product_conversion_rates",
                "description": "Calculate conversion rates for the top 3 products.",
                "sql_template": """
                    SELECT p.product_name,
                           pm.visits,
                           pm.conversions,
                           ROUND(CAST(pm.conversions AS FLOAT) / pm.visits * 100, 2)
                               AS conversion_rate_pct
                    FROM product_metrics pm
                    JOIN products p ON pm.product_id = p.product_id
                    WHERE pm.quarter = 'Q1-2024'
                      AND pm.product_id IN ({product_ids})
                    ORDER BY conversion_rate_pct DESC
                """,
                "depends_on": ["top_products"],
                "input_bindings": {
                    "product_ids": {
                        "source_step": "top_products",
                        "column": "product_id",
                        "all_rows": True,
                        "quote": True,
                    }
                },
                "status": "pending",
                "attempts": 0,
            },
        ]

    def _regional_growth_driver_plan(self) -> list[QueryStep]:
        return [
            {
                "step_id": "regional_growth",
                "description": "Compare Q1 2024 revenue with Q1 2023 revenue by region.",
                "sql_template": """
                    SELECT region,
                           SUM(CASE WHEN quarter = 'Q1-2023' THEN revenue ELSE 0 END)
                               AS revenue_q1_2023,
                           SUM(CASE WHEN quarter = 'Q1-2024' THEN revenue ELSE 0 END)
                               AS revenue_q1_2024,
                           ROUND(
                               (SUM(CASE WHEN quarter = 'Q1-2024' THEN revenue ELSE 0 END) -
                                SUM(CASE WHEN quarter = 'Q1-2023' THEN revenue ELSE 0 END)) /
                               NULLIF(SUM(CASE WHEN quarter = 'Q1-2023' THEN revenue ELSE 0 END), 0)
                               * 100,
                               2
                           ) AS growth_pct
                    FROM sales
                    WHERE quarter IN ('Q1-2023', 'Q1-2024')
                    GROUP BY region
                    ORDER BY growth_pct DESC
                """,
                "depends_on": [],
                "input_bindings": {},
                "status": "pending",
                "attempts": 0,
            },
            {
                "step_id": "product_growth_drivers",
                "description": "Find the product revenue contributors in Q1 2024 for regions with growth.",
                "sql_template": """
                    SELECT region, product_name, SUM(revenue) AS q1_2024_revenue
                    FROM sales
                    WHERE quarter = 'Q1-2024'
                      AND region IN ({growth_regions})
                    GROUP BY region, product_name
                    ORDER BY region, q1_2024_revenue DESC
                """,
                "depends_on": ["regional_growth"],
                "input_bindings": {
                    "growth_regions": {
                        "source_step": "regional_growth",
                        "column": "region",
                        "all_rows": True,
                        "quote": True,
                        "filter_positive_column": "growth_pct",
                    }
                },
                "status": "pending",
                "attempts": 0,
            },
        ]

    # ------------------------------------------------------------------
    # Validation, dependency and SQL resolution helpers
    # ------------------------------------------------------------------
    def _validate_plan(self, plan: list[QueryStep]) -> str | None:
        if not plan:
            return "No executable query plan was produced."

        step_ids = [step.get("step_id") for step in plan]
        if any(not step_id for step_id in step_ids):
            return "Invalid query plan: every step must have a step_id."
        if len(set(step_ids)) != len(step_ids):
            return "Invalid query plan: duplicate step_id values found."

        known_steps = set(step_ids)
        for step in plan:
            if not step.get("description"):
                return f"Invalid query plan: step '{step['step_id']}' is missing a description."
            sql_template = step.get("sql_template", "")
            if not self._is_select_only(sql_template):
                return f"Invalid query plan: step '{step['step_id']}' contains unsafe SQL."
            for dependency in step.get("depends_on", []):
                if dependency not in known_steps:
                    return (
                        f"Invalid query plan: step '{step['step_id']}' depends on unknown "
                        f"step '{dependency}'."
                    )

        if self._has_dependency_cycle(plan):
            return "Invalid query plan: dependency cycle detected."

        return None

    def _has_dependency_cycle(self, plan: list[QueryStep]) -> bool:
        graph = {step["step_id"]: step.get("depends_on", []) for step in plan}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(step_id: str) -> bool:
            if step_id in visiting:
                return True
            if step_id in visited:
                return False
            visiting.add(step_id)
            for dep in graph.get(step_id, []):
                if visit(dep):
                    return True
            visiting.remove(step_id)
            visited.add(step_id)
            return False

        return any(visit(step_id) for step_id in graph)

    def _find_next_executable_step(
        self,
        plan: list[QueryStep],
        completed_steps: list[str],
        failed_steps: list[str],
        skipped_steps: list[str],
    ) -> QueryStep | None:
        completed = set(completed_steps)
        blocked = set(failed_steps) | set(skipped_steps)
        for step in plan:
            step_id = step["step_id"]
            if step_id in completed or step_id in blocked:
                continue
            if step.get("status") not in (None, "pending"):
                continue
            if all(dep in completed for dep in step.get("depends_on", [])):
                return step
        return None

    def _skip_blocked_steps(
        self, plan: list[QueryStep], failed_steps: list[str], skipped_steps: list[str]
    ) -> list[str]:
        blocked = set(failed_steps) | set(skipped_steps)
        newly_skipped: list[str] = []
        changed = True
        while changed:
            changed = False
            for step in plan:
                step_id = step["step_id"]
                if step_id in blocked:
                    continue
                if any(dep in blocked for dep in step.get("depends_on", [])):
                    step["status"] = "skipped"
                    step["error"] = "Skipped because an upstream dependency failed."
                    newly_skipped.append(step_id)
                    blocked.add(step_id)
                    changed = True
        return newly_skipped

    def _resolve_sql(self, step: QueryStep, step_results: dict[str, dict[str, Any]]) -> str:
        sql = step["sql_template"]
        values: dict[str, Any] = {}
        for placeholder, binding in step.get("input_bindings", {}).items():
            values[placeholder] = self._extract_binding_value(binding, step_results)
        return self._compact_sql(sql.format(**values))

    def _extract_binding_value(
        self, binding: dict[str, Any], step_results: dict[str, dict[str, Any]]
    ) -> Any:
        source_step = binding["source_step"]
        source_result = step_results.get(source_step)
        if not source_result:
            raise QueryExecutionError(
                f"Missing dependency result from step '{source_step}'.", retriable=False
            )

        columns = source_result.get("columns", [])
        rows = source_result.get("rows", [])
        column = binding["column"]
        if column not in columns:
            raise QueryExecutionError(
                f"Dependency result from step '{source_step}' does not contain column '{column}'.",
                retriable=False,
            )
        column_index = columns.index(column)

        if binding.get("all_rows"):
            filtered_rows = rows
            filter_column = binding.get("filter_positive_column")
            if filter_column:
                if filter_column not in columns:
                    raise QueryExecutionError(
                        f"Dependency result from step '{source_step}' does not contain filter column "
                        f"'{filter_column}'.",
                        retriable=False,
                    )
                filter_idx = columns.index(filter_column)
                filtered_rows = [
                    row for row in rows if row[filter_idx] is not None and row[filter_idx] > 0
                ]

            values = [row[column_index] for row in filtered_rows]
            if not values:
                raise QueryExecutionError(
                    f"Dependency result from step '{source_step}' produced no usable values.",
                    retriable=False,
                )
            if binding.get("quote"):
                return ", ".join(f"'{str(value).replace("'", "''")}'" for value in values)
            return ", ".join(str(value) for value in values)

        row_index = int(binding.get("row", 0))
        if row_index >= len(rows):
            raise QueryExecutionError(
                f"Dependency result from step '{source_step}' returned no row {row_index}.",
                retriable=False,
            )
        value = rows[row_index][column_index]
        if value is None:
            raise QueryExecutionError(
                f"Dependency result from step '{source_step}' returned NULL for column '{column}'.",
                retriable=False,
            )
        return value

    def _is_select_only(self, sql: str) -> bool:
        compact = self._compact_sql(sql).lower()
        if not compact.startswith("select"):
            return False
        dangerous = [" insert ", " update ", " delete ", " drop ", " alter ", " create ", ";"]
        return not any(token in f" {compact} " for token in dangerous)

    @staticmethod
    def _compact_sql(sql: str) -> str:
        return re.sub(r"\s+", " ", sql).strip()

    # Synthesis helpers

    def _synthesize_above_average(
        self,
        step_results: dict[str, dict[str, Any]],
        failed_steps: list[str],
        skipped_steps: list[str],
    ) -> str:
        average_result = step_results.get("average_spend")
        customers_result = step_results.get("customers_above_average")
        if not average_result:
            return "I could not calculate the average customer spend, so I could not identify customers above average."

        average_spend = average_result["rows"][0][0]
        if not customers_result:
            return (
                f"The average customer spend in Q1 2024 was ${average_spend:,.2f}, but I could not "
                "complete the dependent query to list customers above that average. "
                f"Failed steps: {failed_steps}; skipped steps: {skipped_steps}."
            )

        rows = customers_result.get("rows", [])
        if not rows:
            return f"The average customer spend in Q1 2024 was ${average_spend:,.2f}. No customers spent above this average."

        top_customers = ", ".join(f"{name} (${spend:,.2f})" for name, spend in rows[:10])
        return (
            f"The average customer spend in Q1 2024 was ${average_spend:,.2f}. "
            f"Customers above this average were: {top_customers}."
        )

    def _synthesize_top_product_conversion(
        self,
        step_results: dict[str, dict[str, Any]],
        failed_steps: list[str],
        skipped_steps: list[str],
    ) -> str:
        top_products = step_results.get("top_products")
        conversion_rates = step_results.get("top_product_conversion_rates")
        if not top_products:
            return "I could not identify the top products, so I could not calculate their conversion rates."
        if not conversion_rates:
            return (
                "I identified the top products, but could not retrieve their conversion rates. "
                f"Failed steps: {failed_steps}; skipped steps: {skipped_steps}."
            )
        lines = [
            f"{product_name}: {rate:.2f}% conversion ({conversions:,} conversions from {visits:,} visits)"
            for product_name, visits, conversions, rate in conversion_rates.get("rows", [])
        ]
        return "The conversion rates for the top 3 Q1 2024 products are: " + "; ".join(lines) + "."

    def _synthesize_regional_growth(
        self,
        step_results: dict[str, dict[str, Any]],
        failed_steps: list[str],
        skipped_steps: list[str],
    ) -> str:
        regional = step_results.get("regional_growth")
        drivers = step_results.get("product_growth_drivers")
        if not regional:
            return "I could not compare regional revenue growth."

        summary = []
        for region, prev_revenue, curr_revenue, growth_pct in regional.get("rows", []):
            summary.append(
                f"{region}: ${curr_revenue:,.2f} in Q1 2024 vs ${prev_revenue:,.2f} in Q1 2023 ({growth_pct:.2f}% growth)"
            )
        if not drivers:
            return (
                "Regional revenue comparison: "
                + "; ".join(summary)
                + f". Product driver analysis could not be completed. Failed steps: {failed_steps}; skipped steps: {skipped_steps}."
            )

        driver_rows = drivers.get("rows", [])
        top_by_region: dict[str, list[str]] = {}
        for region, product_name, revenue in driver_rows:
            top_by_region.setdefault(region, [])
            if len(top_by_region[region]) < 2:
                top_by_region[region].append(f"{product_name} (${revenue:,.2f})")
        driver_text = "; ".join(
            f"{region}: {', '.join(products)}" for region, products in top_by_region.items()
        )
        return (
            "Regional revenue comparison: "
            + "; ".join(summary)
            + ". Top product revenue contributors in growth regions were: "
            + driver_text
            + "."
        )

    def _generic_synthesis(self, state: MultiQueryState) -> str:
        completed = state.get("completed_steps", [])
        failed = state.get("failed_steps", [])
        skipped = state.get("skipped_steps", [])
        return (
            f"Completed {len(completed)} query step(s). "
            f"Failed steps: {failed or 'none'}. Skipped steps: {skipped or 'none'}."
        )

    # Metadata helpers

    def _append_route(self, state: MultiQueryState, route: str, **extra: Any) -> dict[str, Any]:
        metadata = dict(state.get("metadata", {}))
        route_path = list(metadata.get("route_path", []))
        route_path.append(route)
        metadata["route_path"] = route_path

        if "executed_queries" in extra:
            existing = list(metadata.get("executed_queries", []))
            existing.extend(extra.pop("executed_queries"))
            metadata["executed_queries"] = existing

        metadata.update(extra)
        return metadata

    def build_graph(self):
        """Build and compile the LangGraph workflow."""
        workflow = StateGraph(MultiQueryState)

        workflow.add_node("classify_question", self.classify_question_node)
        workflow.add_node("simple_generate_sql", self.simple_generate_sql_node)
        workflow.add_node("simple_execute_query", self.simple_execute_query_node)
        workflow.add_node("simple_generate_answer", self.simple_generate_answer_node)
        workflow.add_node("create_query_plan", self.create_query_plan_node)
        workflow.add_node("validate_plan", self.validate_plan_node)
        workflow.add_node("execute_next_step", self.execute_next_step_node)
        workflow.add_node("synthesize_answer", self.synthesize_answer_node)

        workflow.set_entry_point("classify_question")
        workflow.add_conditional_edges(
            "classify_question",
            self.route_by_complexity,
            {
                "simple_generate_sql": "simple_generate_sql",
                "create_query_plan": "create_query_plan",
            },
        )

        workflow.add_edge("simple_generate_sql", "simple_execute_query")
        workflow.add_edge("simple_execute_query", "simple_generate_answer")
        workflow.add_edge("simple_generate_answer", END)

        workflow.add_edge("create_query_plan", "validate_plan")
        workflow.add_conditional_edges(
            "validate_plan",
            lambda state: "synthesize_answer" if state.get("fatal_error") else "execute_next_step",
            {
                "execute_next_step": "execute_next_step",
                "synthesize_answer": "synthesize_answer",
            },
        )
        workflow.add_conditional_edges(
            "execute_next_step",
            self.route_after_execution,
            {
                "execute_next_step": "execute_next_step",
                "synthesize_answer": "synthesize_answer",
            },
        )
        workflow.add_edge("synthesize_answer", END)

        return workflow.compile()


def create_multi_query_workflow(data_client: DataClient):
    """Factory function used by the FastAPI /chat endpoint."""
    return MultiQueryWorkflow(data_client).build_graph()
