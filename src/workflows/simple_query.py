"""Simple single-query workflow - handles straightforward questions.

This is the baseline implementation that works for questions like:
- "What was the total revenue in Q1 2024?"
- "Who are the top 5 customers?"

It does NOT work for complex questions requiring multiple queries:
- "Compare Q1 revenue across regions and identify growth drivers"
- "Show me customers who spent more than average"
"""

from langgraph.graph import StateGraph, END
from src.workflows.state import QueryState
from src.clients.base import DataClient
from src.prompts.templates import generate_sql_prompt, format_answer_prompt
from src.utils.exceptions import QueryExecutionError, QueryGenerationError
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SimpleQueryWorkflow:
    """Workflow for handling simple single-query questions.

    Uses dependency injection for data client to support testing.
    """

    def __init__(self, data_client: DataClient):
        """Initialize workflow with dependencies.

        Args:
            data_client: Client for executing queries (Athena, etc.)
        """
        self.data_client = data_client

    def generate_sql_node(self, state: QueryState) -> dict:
        """Generate SQL query from natural language question.

        In production, this would call an LLM (Claude via Bedrock).
        For starter code, we use simple mocking.
        """
        question = state["question"]

        logger.info("generating_sql", question=question)

        try:
            # TODO: Replace with real LLM call
            # For now, use mock prompt function
            sql_query = generate_sql_prompt(question)

            logger.info("sql_generated", sql_query=sql_query)
            return {"sql_query": sql_query}

        except Exception as e:
            logger.error("sql_generation_failed", error=str(e))
            raise QueryGenerationError(f"Failed to generate SQL: {e}")

    def execute_query_node(self, state: QueryState) -> dict:
        """Execute SQL query against data source."""
        sql_query = state.get("sql_query")

        if not sql_query:
            return {"error": "No SQL query to execute"}

        logger.info("executing_query", sql_query=sql_query)

        try:
            result = self.data_client.execute(sql_query)

            logger.info("query_executed",
                       row_count=len(result.rows),
                       columns=result.columns)

            return {"results": result.to_dict()}

        except QueryExecutionError as e:
            logger.error("query_execution_failed",
                        error=str(e),
                        retriable=e.retriable)
            return {"error": f"Query execution failed: {e}"}
        except Exception as e:
            logger.error("unexpected_error", error=str(e))
            return {"error": f"Unexpected error: {e}"}

    def generate_answer_node(self, state: QueryState) -> dict:
        """Generate natural language answer from query results.

        In production, this would call an LLM to format results.
        For starter code, we use simple formatting.
        """
        question = state["question"]
        results = state.get("results")

        if not results:
            return {"answer": "I couldn't retrieve the data to answer your question."}

        logger.info("generating_answer")

        try:
            # TODO: Replace with real LLM call
            answer = format_answer_prompt(question, results)

            logger.info("answer_generated", answer_length=len(answer))
            return {"answer": answer}

        except Exception as e:
            logger.error("answer_generation_failed", error=str(e))
            return {"answer": f"I retrieved the data but couldn't format an answer: {e}"}

    def build_graph(self) -> StateGraph:
        """Build the LangGraph workflow.

        Graph structure:
            START → generate_sql → execute_query → generate_answer → END

        This is a simple linear flow. Complex questions will need:
        - Conditional routing (if X then Y else Z)
        - Loops (retry logic)
        - Parallel execution (independent queries)
        - Sub-graphs (query decomposition)
        """
        workflow = StateGraph(QueryState)

        # Add nodes
        workflow.add_node("generate_sql", self.generate_sql_node)
        workflow.add_node("execute_query", self.execute_query_node)
        workflow.add_node("generate_answer", self.generate_answer_node)

        # Define edges (linear flow)
        workflow.set_entry_point("generate_sql")
        workflow.add_edge("generate_sql", "execute_query")
        workflow.add_edge("execute_query", "generate_answer")
        workflow.add_edge("generate_answer", END)

        return workflow.compile()


def create_simple_workflow(data_client: DataClient):
    """Factory function to create and compile workflow.

    Args:
        data_client: Injected data client

    Returns:
        Compiled LangGraph workflow
    """
    workflow = SimpleQueryWorkflow(data_client)
    return workflow.build_graph()
