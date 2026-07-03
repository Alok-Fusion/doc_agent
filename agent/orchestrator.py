"""The brain of the agent — coordinates the full autonomous loop:
Plan → Execute → Reflect → (Improve if needed) → Generate Document

This is where the agent's autonomy lives. It decides when its own work
is good enough to ship, or when it needs another pass."""

import os
import uuid
import logging
from config import settings
from llm.client import LLMClient
from agent.planner import Planner
from agent.executor import Executor
from agent.reflector import Reflector
from tools.docgen import DocumentBuilder
from models.schemas import AgentResponse

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Runs the complete agent pipeline for a single request."""

    def __init__(self):
        self.llm = LLMClient()
        self.planner = Planner(self.llm)
        self.executor = Executor(self.llm)
        self.reflector = Reflector(self.llm)

    async def run(self, request: str) -> AgentResponse:
        """Runs the complete end-to-end pipeline in one shot (no human-in-the-loop)."""
        plan = await self.plan(request)
        return await self.execute_plan(request, plan)

    async def plan(self, request: str):
        """Phase 1: Decompose request into task plan."""
        return await self.planner.create_plan(request)

    async def execute_plan(
        self, request: str, plan, user_feedback: str = ""
    ) -> AgentResponse:
        """Phase 2: Execute tasks, review with reflector, and build document.
        Incorporate user feedback if provided."""
        
        # Merge user feedback into request context for the executor if present
        exec_request = request
        if user_feedback:
            exec_request += f"\n\n[USER INSTRUCTIONS / FEEDBACK]: {user_feedback}"

        # --- Step 2: Execute ---
        sections, execution_log = await self.executor.execute(
            plan.tasks, exec_request, plan.document_type
        )

        # --- Step 3: Reflect ---
        reflection = await self.reflector.evaluate(exec_request, plan.document_type, sections)
        iterations = 1

        # --- Step 4: Improve if needed ---
        while (reflection.verdict == "needs_revision"
               and iterations <= settings.MAX_REFLECTION_RETRIES):
            logger.info(
                f"Reflection requested improvements — iteration {iterations + 1} "
                f"(score was {reflection.score}/{settings.REFLECTION_THRESHOLD})"
            )
            sections = await self.executor.improve_sections(
                sections, reflection.improvements, plan.document_type
            )
            reflection = await self.reflector.evaluate(
                exec_request, plan.document_type, sections
            )
            iterations += 1

        # --- Step 5: Generate the Word document ---
        import re
        clean_title = re.sub(r"[^\w\s-]", "", plan.document_title)
        clean_title = re.sub(r"[-\s_]+", "_", clean_title).strip("_")
        if not clean_title:
            clean_title = re.sub(r"[-\s_]+", "_", plan.document_type).strip("_")
        
        filename = f"{clean_title}.docx"
        filepath = os.path.join(settings.OUTPUT_DIR, filename)

        doc = DocumentBuilder(plan.document_title, plan.document_type)

        if plan.assumptions:
            assumptions_text = "\n".join(f"- {a}" for a in plan.assumptions)
            doc.add_section("Assumptions & Scope", assumptions_text)

        for section_name, content in sections.items():
            doc.add_section(section_name, content)

        doc.save(filepath)
        logger.info(f"Document saved: {filepath}")

        return AgentResponse(
            request=request,
            plan=plan,
            execution_log=execution_log,
            reflection=reflection,
            iterations=iterations,
            document_url=f"/documents/{filename}",
            summary=(
                f"Generated a {plan.document_type} titled '{plan.document_title}' "
                f"with {len(sections)} sections. Quality score: {reflection.score}/10 "
                f"after {iterations} iteration(s)."
            )
        )

