# Garfield Architecture

This document explains how the system works today and provides context for extending it.

## High-Level Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐      ┌────────────┐
│   Client    │─────▶│   FastAPI    │─────▶│  LangGraph  │─────▶│   Athena   │
│  (curl/UI)  │      │  (/chat)     │      │  Workflow   │      │ (SQL exec) │
└─────────────┘      └──────────────┘      └─────────────┘      └────────────┘
                            │                      │
                            │                      ▼
                            │              ┌──────────────┐
                            └─────────────▶│   Bedrock    │
                                           │ (Claude 4.6) │
                                           └──────────────┘
```

**Request flow**:
1. User sends natural language question to `/chat` endpoint
2. FastAPI routes request to LangGraph workflow
3. Workflow orchestrates:
   - LLM call (generate SQL)
   - Query execution (Athena)
   - LLM call (format answer)
4. FastAPI returns natural language response

## Core Components

### 1. API Layer (`src/api/`)

**File**: `main.py`

FastAPI application that exposes the `/chat` endpoint:

```python
@app.post("/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    """Handle conversational queries."""
    # Inject dependencies
    data_client = get_data_client()
    workflow = create_simple_workflow(data_client)
    
    # Execute workflow
    result = workflow.invoke({"question": request.question})
    
    return ChatResponse(answer=result["answer"])
```

**Design patterns**:
- Dependency injection for testability
- Structured request/response models (Pydantic)
- Health check endpoint for deployment monitoring

### 2. Workflow Layer (`src/workflows/`)

**Files**: `simple_query.py`, `state.py`

LangGraph orchestrates the query pipeline:

```python
# Current graph (linear)
START → generate_sql → execute_query → generate_answer → END
```

**Key concepts**:
- **State**: `QueryState` TypedDict flows through the graph
- **Nodes**: Pure functions that take state, return updates
- **Edges**: Define execution order and routing

**Current implementation** (`simple_query.py`):
```python
class SimpleQueryWorkflow:
    def build_graph(self) -> StateGraph:
        workflow = StateGraph(QueryState)
        
        workflow.add_node("generate_sql", self.generate_sql_node)
        workflow.add_node("execute_query", self.execute_query_node)
        workflow.add_node("generate_answer", self.generate_answer_node)
        
        workflow.set_entry_point("generate_sql")
        workflow.add_edge("generate_sql", "execute_query")
        workflow.add_edge("execute_query", "generate_answer")
        workflow.add_edge("generate_answer", END)
        
        return workflow.compile()
```

**State shape** (`state.py`):
```python
class QueryState(TypedDict, total=False):
    question: str      # Input: user's question
    sql_query: str     # Generated SQL
    results: dict      # Query execution results
    answer: str        # Final natural language answer
    error: str         # Error message if failure
    metadata: dict     # Execution metadata
```

### 3. Data Client Layer (`src/clients/`)

**Files**: `base.py`, `athena.py`, `mock.py`

Abstraction over data sources for testability:

```python
class DataClient(ABC):
    """Interface for data clients."""
    
    @abstractmethod
    def execute(self, query: str) -> QueryResult:
        """Execute SQL query and return results."""
        pass

class AthenaClient(DataClient):
    """Production client for AWS Athena."""
    # Real implementation

class MockClient(DataClient):
    """Test client with hardcoded responses."""
    # For local development and testing
```

**Design rationale**:
- Repository pattern - swap implementations without changing workflow
- Makes testing workflows possible without AWS credentials
- Supports future data sources (BigQuery, Snowflake, etc.)

### 4. Prompt Layer (`src/prompts/`)

**File**: `templates.py`

Prompt templates for LLM interactions:

```python
def generate_sql_prompt(question: str) -> str:
    """Generate SQL from natural language question.
    
    In production, this would call Bedrock with a carefully crafted prompt.
    For starter code, this is mocked.
    """
    # Mock implementation for now
    return f"SELECT * FROM table WHERE condition"

def format_answer_prompt(question: str, results: dict) -> str:
    """Format query results as natural language answer."""
    # Mock implementation for now
    return f"Based on the data, the answer is..."
```

**Production considerations**:
- Few-shot examples in prompts
- Schema context (table definitions, column types)
- Prompt caching for efficiency
- Error recovery instructions

### 5. Configuration (`src/config/`)

**File**: `settings.py`

Environment-based configuration:

```python
class Settings(BaseSettings):
    """Application settings loaded from environment."""
    
    ENVIRONMENT: str = "dev"
    AWS_REGION: str = "eu-west-2"  # ALWAYS eu-west-2
    LLM_PROVIDER: str = "bedrock"  # or "mock" for local dev
    LOG_LEVEL: str = "INFO"
    
    # Athena configuration
    ATHENA_DATABASE: str = "analytics"
    ATHENA_OUTPUT_BUCKET: str = "s3://cats-dev-raw-alpha/query-results/"
    
    # Bedrock configuration
    BEDROCK_MODEL_ID: str = "anthropic.claude-sonnet-4-6-v1:0"
```

### 6. Utilities (`src/utils/`)

**Files**: `logger.py`, `exceptions.py`

**Structured logging** (`logger.py`):
```python
import structlog

logger = get_logger(__name__)
logger.info("executing_query", sql_query=query, row_count=len(results))
```

Benefits:
- JSON logs for CloudWatch parsing
- Context propagation (request IDs, user IDs)
- Easy filtering and alerting

**Custom exceptions** (`exceptions.py`):
```python
class QueryExecutionError(Exception):
    """Raised when query execution fails."""
    def __init__(self, message: str, retriable: bool = False):
        self.retriable = retriable  # Can we retry?
        super().__init__(message)
```

## Request Lifecycle Example

**Question**: "What was the total revenue in Q1 2024?"

### Step 1: API receives request

```python
POST /chat
{
  "question": "What was the total revenue in Q1 2024?"
}
```

FastAPI creates initial state:
```python
state = {
    "question": "What was the total revenue in Q1 2024?"
}
```

### Step 2: `generate_sql` node

**Input state**:
```python
{
    "question": "What was the total revenue in Q1 2024?"
}
```

**Node logic** (mocked):
```python
def generate_sql_node(state: QueryState) -> dict:
    # In production: Call Bedrock with prompt
    # For now: Mock response
    sql = "SELECT SUM(revenue) FROM sales WHERE quarter = 'Q1-2024'"
    return {"sql_query": sql}
```

**Updated state**:
```python
{
    "question": "What was the total revenue in Q1 2024?",
    "sql_query": "SELECT SUM(revenue) FROM sales WHERE quarter = 'Q1-2024'"
}
```

### Step 3: `execute_query` node

**Input state**: (from above)

**Node logic**:
```python
def execute_query_node(state: QueryState) -> dict:
    sql = state["sql_query"]
    result = data_client.execute(sql)  # Calls Athena
    return {"results": result.to_dict()}
```

**Updated state**:
```python
{
    "question": "What was the total revenue in Q1 2024?",
    "sql_query": "SELECT SUM(revenue) FROM sales WHERE quarter = 'Q1-2024'",
    "results": {
        "columns": ["total_revenue"],
        "rows": [[2300000]]
    }
}
```

### Step 4: `generate_answer` node

**Input state**: (from above)

**Node logic** (mocked):
```python
def generate_answer_node(state: QueryState) -> dict:
    # In production: Call Bedrock to format results
    # For now: Simple string formatting
    revenue = state["results"]["rows"][0][0]
    answer = f"Total revenue in Q1 2024 was ${revenue:,.0f}"
    return {"answer": answer}
```

**Final state**:
```python
{
    "question": "What was the total revenue in Q1 2024?",
    "sql_query": "SELECT SUM(revenue) FROM sales WHERE quarter = 'Q1-2024'",
    "results": {
        "columns": ["total_revenue"],
        "rows": [[2300000]]
    },
    "answer": "Total revenue in Q1 2024 was $2,300,000"
}
```

### Step 5: API returns response

```python
{
  "answer": "Total revenue in Q1 2024 was $2,300,000"
}
```

## Limitations of Current Design

The linear graph works for simple questions but fails for:

### 1. Multi-query scenarios

**Question**: "Show me customers who spent more than average"

**Current behavior**: Tries to generate one SQL query, which is complex or incorrect

**What's needed**: 
- Query 1: Calculate average
- Query 2: Filter using average from Query 1
- Graph must support passing results between queries

### 2. Conditional routing

**Question**: "If revenue declined in any region, show me why"

**Current behavior**: No support for "if-then" logic in the graph

**What's needed**:
- Execute query to check for decline
- Conditionally route to drill-down logic if decline found
- LangGraph supports this with routing functions

### 3. Error recovery

**Current behavior**: If query fails, entire workflow fails

**What's needed**:
- Retry transient failures (e.g., Athena throttling)
- Fallback strategies (simpler query, cached results)
- Partial result handling
- LangGraph supports loops for retries

### 4. Parallel execution

**Question**: "Compare performance across all 5 regions"

**Current behavior**: Sequential queries (slow)

**What could be better**:
- Execute 5 independent queries in parallel
- LangGraph doesn't have built-in parallelism, but you can simulate with routing

## Extension Points for Multi-Query Support

### Option 1: Planning-based approach

**Graph structure**:
```
START → plan_queries → execute_queries (loop) → synthesize_results → END
```

**`plan_queries` node**:
- LLM analyzes question
- Generates execution plan (list of queries with dependencies)
- Returns plan in structured format

**`execute_queries` node**:
- Executes next query in plan
- Updates state with results
- Conditional edge: more queries? Loop back : go to synthesis

**`synthesize_results` node**:
- LLM combines all query results
- Generates final answer

**Pros**:
- Clear separation of planning and execution
- Easy to visualize and debug
- Can optimize execution order

**Cons**:
- Planning can be complex for LLM
- Must represent dependencies explicitly
- Less adaptive (can't adjust plan based on results)

### Option 2: Iterative approach

**Graph structure**:
```
START → analyze_question → generate_query → execute_query → 
  check_completeness → [complete?] → generate_answer → END
                  ↑                  [incomplete?]
                  └──────────────────────┘
```

**Key difference**: After each query, check if we have enough info to answer

**`check_completeness` node**:
- LLM evaluates: can we answer the question with current results?
- Returns routing decision: "complete" or "needs_more_queries"

**Pros**:
- Adaptive - can respond to data
- More like human reasoning
- Handles unexpected results well

**Cons**:
- More LLM calls (expensive)
- Harder to bound execution time
- Risk of infinite loops

### Option 3: Hybrid approach

**Graph structure**:
```
START → classify_complexity → [simple] → simple_workflow → END
                            ↓ [complex]
                            plan_and_execute → END
```

**`classify_complexity` node**:
- Quick heuristic or small LLM call
- Routes simple questions to existing workflow
- Routes complex questions to multi-query workflow

**Pros**:
- Best of both worlds
- Optimizes for common case (simple queries)
- Maintains backward compatibility

**Cons**:
- More code to maintain
- Classification can be tricky

## State Design Considerations

### Current state (simple workflow)

```python
class QueryState(TypedDict, total=False):
    question: str
    sql_query: str
    results: dict
    answer: str
    error: str
    metadata: dict
```

### Extended state (multi-query workflow)

You'll likely need:

```python
class MultiQueryState(TypedDict, total=False):
    question: str
    
    # Query planning
    query_plan: list[dict]  # List of queries with dependencies
    current_query_index: int
    
    # Execution tracking
    query_results: dict[str, dict]  # query_id -> results mapping
    execution_history: list[dict]   # Log of what was executed
    
    # Final output
    answer: str
    error: str
    
    # Control flow
    is_complete: bool
    retry_count: int
```

**Design questions to consider**:
- How do you represent dependencies? (query IDs? implicit?)
- How do you pass results from Query 1 to Query 2? (state? parameters?)
- How do you track which queries succeeded/failed?
- How do you decide when you're done?

## LangGraph Patterns You'll Need

### Conditional routing

```python
def route_based_on_error(state: QueryState) -> str:
    """Route to retry or failure node based on error type."""
    if state.get("error"):
        if state.get("retry_count", 0) < 3:
            return "retry"
        return "failure"
    return "success"

workflow.add_conditional_edges(
    "execute_query",
    route_based_on_error,
    {
        "retry": "execute_query",  # Loop back
        "failure": "handle_failure",
        "success": "generate_answer"
    }
)
```

### Loops

```python
def check_if_more_queries(state: QueryState) -> str:
    """Determine if we need to execute more queries."""
    if state["current_query_index"] < len(state["query_plan"]):
        return "execute_next"
    return "done"

workflow.add_conditional_edges(
    "execute_query",
    check_if_more_queries,
    {
        "execute_next": "execute_query",  # Loop
        "done": "synthesize_results"
    }
)
```

### State updates

```python
def execute_query_node(state: QueryState) -> dict:
    """Node that updates multiple state fields."""
    query_id = state["query_plan"][state["current_query_index"]]["id"]
    sql = state["query_plan"][state["current_query_index"]]["sql"]
    
    result = data_client.execute(sql)
    
    # Return updates to state
    return {
        "query_results": {
            **state.get("query_results", {}),
            query_id: result.to_dict()
        },
        "current_query_index": state["current_query_index"] + 1
    }
```

## Testing Strategy

### Unit tests

Test individual nodes in isolation:

```python
def test_generate_sql_node():
    workflow = SimpleQueryWorkflow(MockClient())
    
    state = {"question": "What was revenue in Q1?"}
    result = workflow.generate_sql_node(state)
    
    assert "sql_query" in result
    assert "SELECT" in result["sql_query"]
```

### Integration tests

Test full workflow execution:

```python
def test_simple_workflow_end_to_end():
    client = MockClient()
    workflow = create_simple_workflow(client)
    
    result = workflow.invoke({
        "question": "What was revenue in Q1 2024?"
    })
    
    assert "answer" in result
    assert result["answer"] is not None
```

### Mock LLM calls

For testing, mock LLM responses:

```python
class MockLLMClient:
    def generate_sql(self, question: str) -> str:
        # Hardcoded responses for known questions
        if "revenue" in question:
            return "SELECT SUM(revenue) FROM sales"
        return "SELECT * FROM table"
```

## Infrastructure

The repo includes production-ready infrastructure (not needed for the test, but good context):

### ECS/Fargate deployment

- **Service**: Runs FastAPI in Docker containers
- **Auto-scaling**: Based on CPU/memory utilization
- **Load balancer**: ALB with health checks
- **Secrets**: Stored in AWS Secrets Manager, injected via environment

### Terraform structure

```
infrastructure/terraform/
├── modules/
│   ├── ecs-service/        # Fargate service definition
│   ├── alb/                # Application load balancer
│   ├── security-groups/    # Network security
│   └── iam/                # IAM roles and policies
└── environments/
    ├── dev/
    ├── preprod/
    └── prod/
```

### CI/CD pipeline

`.github/workflows/`:
- `test.yml` - Run tests on PR
- `build-image.yml` - Build and push Docker image
- `deploy-dev.yml` - Deploy to dev on main branch push
- `deploy-prod.yml` - Manual deploy to production with safeguards

## Observability

### Logging

Structured logs with `structlog`:

```python
logger.info("executing_query",
           query_id=query_id,
           sql_query=sql,
           execution_time_ms=elapsed)
```

Logs go to CloudWatch, queryable with Logs Insights.

### Tracing (future)

Could add LangSmith tracing for detailed workflow observability:
- See exact execution path
- View intermediate state at each node
- Measure node execution times
- Debug failed runs

### Metrics (future)

Could export metrics to CloudWatch:
- Request count, latency
- Query success/failure rate
- LLM token usage
- Cost per request

## Key Takeaways for Your Implementation

1. **LangGraph is flexible** - conditional routing, loops, and sub-graphs support complex logic
2. **State is central** - design your state schema carefully
3. **Nodes should be pure-ish** - take state, return updates (easier to test)
4. **Mock LLMs are fine** - focus on orchestration, not prompt engineering
5. **Start simple** - get one complex question working, then generalize
6. **Use the existing code** - extend `QueryState`, create new workflow, reuse client

Good luck! Refer back to `simple_query.py` for patterns and structure.
