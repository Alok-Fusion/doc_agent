from pydantic import BaseModel, Field
from datetime import datetime


class AgentRequest(BaseModel):
    request: str = Field(
        ...,
        min_length=10,
        max_length=5000,
        description="Natural language request describing the document to generate"
    )


class TaskItem(BaseModel):
    id: int
    title: str
    description: str
    tool: str                   # "research" or "generate"
    section: str                # which document section this produces
    status: str = "pending"


class PlanResult(BaseModel):
    document_type: str
    document_title: str
    assumptions: list[str]
    tasks: list[TaskItem]


class ExecutePlanRequest(BaseModel):
    request: str
    plan: PlanResult
    user_feedback: str = ""



class ExecutionStep(BaseModel):
    task_id: int
    task_title: str
    tool_used: str
    section: str
    result_summary: str
    status: str                 # "completed" or "failed"


class ReflectionResult(BaseModel):
    score: int = Field(..., ge=1, le=10)
    strengths: list[str]
    improvements: list[str]
    sections_to_improve: list[str]
    verdict: str                # "approved" or "needs_revision"


class AgentResponse(BaseModel):
    request: str
    plan: PlanResult
    execution_log: list[ExecutionStep]
    reflection: ReflectionResult
    iterations: int
    document_url: str
    summary: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
