
from contextlib import asynccontextmanager
from threading import RLock
from uuid import uuid4
import logging

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from agent.graph import build_graph
from langchain_core.messages import HumanMessage

from api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
)

# Load environment variables before building the graph.
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize the LangGraph agent once during startup.
    """

    logger.info("Initializing LangGraph agent...")

    app.state.agent = build_graph()

    # Serialize graph invocations to protect the shared
    # synchronous graph/checkpointer from concurrent requests.
    app.state.agent_lock = RLock()

    logger.info("LangGraph agent initialized successfully.")

    yield

    logger.info("FastAPI application shutting down.")


app = FastAPI(
    title="Tool Validation Agent API",
    description="FastAPI backend for the LangGraph Tool Validation Agent",
    version="1.0.0",
    lifespan=lifespan,
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["General"])
def root():
    return {
        "message": "Tool Validation Agent API is running",
        "docs": "/docs",
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["General"],
)
def health_check(request: Request):

    agent_ready = hasattr(request.app.state, "agent")

    return HealthResponse(
        status="healthy" if agent_ready else "starting",
        agent_ready=agent_ready,
    )


@app.post(
    "/chat",
    response_model=ChatResponse,
    tags=["Agent"],
)
def chat(
    payload: ChatRequest,
    request: Request,
):

    message = payload.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    # Each conversation gets its own checkpoint thread.
    thread_id = payload.thread_id or str(uuid4())

    try:
        agent = request.app.state.agent
        agent_lock = request.app.state.agent_lock

        logger.info(
            "Processing message for thread: %s",
            thread_id,
        )

        # Preserve your existing CLI invocation pattern.
        with agent_lock:
            result = agent.invoke(
                {
                    "messages": [
                        HumanMessage(content=message)
                    ]
                },
                {
                    "configurable": {
                        "thread_id": thread_id
                    }
                },
            )

        messages = result.get("messages", [])

        if not messages:
            raise RuntimeError(
                "Agent returned no messages."
            )

        answer = messages[-1].content

        if not isinstance(answer, str):
            answer = str(answer)

        return ChatResponse(
            success=True,
            thread_id=thread_id,
            response=answer,
        )

    except Exception:
        logger.exception(
            "Agent execution failed for thread %s",
            thread_id,
        )

        raise HTTPException(
            status_code=500,
            detail="The agent could not process your request.",
        )
