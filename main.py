"""FastAPI application — the single entry point for the autonomous document agent.

Endpoints:
  GET  /                — Web UI for interacting with the agent
  POST /agent           — submit a request, get back a plan + document
  GET  /documents/{id}  — download a generated .docx file
  GET  /health          — service health check
"""

import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from models.schemas import AgentRequest, AgentResponse, PlanResult, ExecutePlanRequest
from agent.orchestrator import AgentOrchestrator
from config import settings

# Structured logging — makes debugging the agent loop much easier
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-25s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Autonomous Document Agent",
    description=(
        "AI agent that accepts natural language requests, autonomously plans tasks, "
        "executes them with tools, self-evaluates quality, and generates professional "
        "Word documents. Built with FastAPI + Gemini."
    ),
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure the output directory exists at startup
os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

# Serve the frontend UI
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    """Redirect root to the web UI."""
    return RedirectResponse(url="/static/index.html")


@app.post("/agent", response_model=AgentResponse)
async def run_agent(payload: AgentRequest):
    """Accept a natural language request and autonomously produce a document.
    Runs planning and execution consecutively in a single call."""
    logger.info(f"New request received: {payload.request[:80]}...")
    try:
        orchestrator = AgentOrchestrator()
        result = await orchestrator.run(payload.request)
        logger.info(f"Request completed — {result.summary}")
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Agent execution failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(e)}"
        )


@app.post("/agent/plan", response_model=PlanResult)
async def create_plan(payload: AgentRequest):
    """Phase 1: Accept a request and generate a proposed execution plan.
    The user can review and edit this plan before execution starts."""
    logger.info(f"Generating plan for request: {payload.request[:80]}...")
    try:
        orchestrator = AgentOrchestrator()
        plan = await orchestrator.plan(payload.request)
        return plan
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Planning failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Planning failed: {str(e)}")


@app.post("/agent/execute", response_model=AgentResponse)
async def execute_plan(payload: ExecutePlanRequest):
    """Phase 2: Execute an approved plan (which may have been edited by the user).
    Includes optional user feedback or custom review comments."""
    logger.info(f"Executing plan for: '{payload.plan.document_title}'")
    try:
        orchestrator = AgentOrchestrator()
        result = await orchestrator.execute_plan(
            payload.request, payload.plan, payload.user_feedback
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Execution failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Execution failed: {str(e)}")


@app.get("/documents/{filename}")
async def download_document(filename: str):
    """Download a previously generated Word document."""

    # Basic path traversal protection
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    filepath = os.path.join(settings.OUTPUT_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Document not found")

    return FileResponse(
        filepath,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename
    )


@app.get("/health")
async def health_check():
    """Quick health check — useful for monitoring and load balancers."""
    return {
        "status": "healthy",
        "model": settings.MODEL_NAME,
        "output_dir": settings.OUTPUT_DIR
    }
