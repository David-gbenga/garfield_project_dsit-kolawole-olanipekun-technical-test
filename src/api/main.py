"""FastAPI application for Garfield."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from src.workflows.multi_query import create_multi_query_workflow
from src.clients.sqlite_client import get_data_client
from src.utils.logger import get_logger
from src.config.settings import settings
import time

logger = get_logger(__name__)

app = FastAPI(
    title="Garfield",
    description="Conversational BI agent for natural language SQL queries",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


class ChatRequest(BaseModel):
    """Request model for /chat endpoint."""
    question: str = Field(..., min_length=1, description="Natural language question")


class ChatResponse(BaseModel):
    """Response model for /chat endpoint."""
    answer: str = Field(..., description="Natural language answer")
    sql_query: str | None = Field(None, description="Generated SQL query")
    execution_time_ms: int = Field(..., description="Total execution time in milliseconds")
    metadata: dict | None = Field(None, description="Additional metadata")


@app.get("/")
def health_check():
    """Health check endpoint."""
    return {
        "service": "Garfield",
        "status": "healthy",
        "environment": settings.environment.value,
        "version": "0.1.0",
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Process a natural language question and return an answer.

    This endpoint:
    1. Generates SQL from the question
    2. Executes the query
    3. Formats results as a natural language answer

    Currently uses a simple single-query workflow.
    Complex questions requiring multiple queries are not yet supported.
    """
    start_time = time.time()

    logger.info("chat_request_received", question=request.question)

    try:
        # Get dependencies
        data_client = get_data_client()

        # Create and run workflow
        #workflow = create_simple_workflow(data_client)
        #result = workflow.invoke({"question": request.question})
        
        # Create and run workflow
        workflow = create_multi_query_workflow(data_client)
        result = workflow.invoke({"question": request.question})

        # Check for errors
        if "error" in result and result["error"]:
            logger.error("workflow_error", error=result["error"])
            raise HTTPException(status_code=500, detail=result["error"])

        # Build response
        execution_time_ms = int((time.time() - start_time) * 1000)

        logger.info("chat_request_completed",
                   execution_time_ms=execution_time_ms)

        return ChatResponse(
            answer=result.get("answer", "I couldn't generate an answer."),
            sql_query=result.get("sql_query"),
            execution_time_ms=execution_time_ms,
            metadata=result.get("metadata"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("unexpected_error", error=str(e))
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )
