"""Task planner — uses LLM to decompose a natural language request into executable steps.
This is where the agent demonstrates autonomous decision-making: it decides what document
to create, what sections it needs, and what order to work in."""

import logging
from llm.client import LLMClient
from models.schemas import PlanResult, TaskItem

logger = logging.getLogger(__name__)

PLANNING_PROMPT = """You are an autonomous planning agent. Given a user's request, your job is to:
1. Determine the best document type to fulfill this request
2. Break the work into concrete, executable tasks
3. If the request is vague or ambiguous, make reasonable assumptions and list them

For each task, specify:
- id: sequential number starting from 1
- title: short descriptive name
- description: what exactly needs to be done in detail
- tool: one of "research" (gather data/context) or "generate" (create written content)
- section: which document section this task produces content for

Return ONLY valid JSON with this exact structure:
{{
  "document_type": "Project Proposal",
  "document_title": "Descriptive Title Here",
  "assumptions": ["assumption 1", "assumption 2"],
  "tasks": [
    {{"id": 1, "title": "...", "description": "...", "tool": "research", "section": "Section Name"}},
    {{"id": 2, "title": "...", "description": "...", "tool": "generate", "section": "Section Name"}}
  ]
}}

Important rules:
- Always include a research task BEFORE a generate task for related topics
- Always include an "Executive Summary" as the LAST generate task
- Order tasks logically: research first, then generate content, then summarize
- Aim for 6-10 tasks total for thorough coverage
- Make the document_title specific and professional
- If the request is ambiguous, decide the best document type and note your reasoning in assumptions

User Request: {request}"""


class Planner:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def create_plan(self, request: str) -> PlanResult:
        """Analyzes the request and produces a structured execution plan.
        The LLM decides what type of document fits best and what tasks are needed."""

        logger.info("Planning — analyzing request and decomposing into tasks...")

        prompt = PLANNING_PROMPT.format(request=request)
        raw = await self.llm.generate(prompt, expect_json=True)

        tasks = [TaskItem(**t) for t in raw["tasks"]]

        plan = PlanResult(
            document_type=raw["document_type"],
            document_title=raw["document_title"],
            assumptions=raw.get("assumptions", []),
            tasks=tasks
        )

        logger.info(f"Plan created: '{plan.document_type}' with {len(tasks)} tasks")
        for task in tasks:
            logger.info(f"  Task {task.id}: [{task.tool}] {task.title} → {task.section}")

        return plan
