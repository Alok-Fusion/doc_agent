"""Task executor — runs each planned task using the appropriate tool.
Research tasks gather mock data; generate tasks use the LLM with that data as context."""

import logging
from llm.client import LLMClient
from models.schemas import TaskItem, ExecutionStep
from tools.research import gather_research, format_research

logger = logging.getLogger(__name__)

CONTENT_PROMPT = """You are writing a section of a professional {doc_type}.

Section: {section}
Task: {description}

Research Data Available:
{research_data}

Original User Request (for context):
{request}

Write professional, detailed content for this section. Guidelines:
- Use clear, business-appropriate language
- Include specific details, numbers, and actionable items where relevant
- Use bullet points (prefix with "- ") for lists
- Whenever presenting data comparisons, budget/pricing estimations, project timelines, responsibilities, or technical specifications, format them as structured Markdown tables (using '|' characters and hyphens for separators) to make the document highly readable and professional
- Keep paragraphs focused and concise
- Do NOT include the section heading — just the body content
- Aim for 200-400 words of substantive content

Write the content now:"""

IMPROVEMENT_PROMPT = """You previously wrote this content for the "{section}" section of a {doc_type}:

--- ORIGINAL CONTENT ---
{original_content}
--- END ORIGINAL ---

A quality reviewer flagged these improvements:
{improvements}

Rewrite this section addressing ALL the feedback above. Make it significantly better while
keeping the same structure. Return ONLY the improved content — no explanations or preamble."""


class Executor:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def execute(
        self, tasks: list[TaskItem], request: str, doc_type: str
    ) -> tuple[dict[str, str], list[ExecutionStep]]:
        """Runs all tasks in order. Returns section contents and an execution log."""

        sections: dict[str, str] = {}
        log: list[ExecutionStep] = []

        for task in tasks:
            logger.info(f"Executing task {task.id}: {task.title}")
            task.status = "in_progress"

            try:
                if task.tool == "research":
                    result = self._run_research(task)
                    # Store research under a private key — used as context for generate tasks
                    sections[f"_research_{task.section}"] = result
                    summary = f"Gathered research data for '{task.section}'"
                else:
                    result = await self._run_generate(task, sections, request, doc_type)
                    sections[task.section] = result
                    word_count = len(result.split())
                    summary = f"Generated {word_count} words for '{task.section}'"

                task.status = "completed"
                log.append(ExecutionStep(
                    task_id=task.id, task_title=task.title, tool_used=task.tool,
                    section=task.section, result_summary=summary, status="completed"
                ))

            except Exception as e:
                logger.error(f"Task {task.id} failed: {e}")
                task.status = "failed"
                log.append(ExecutionStep(
                    task_id=task.id, task_title=task.title, tool_used=task.tool,
                    section=task.section, result_summary=f"Failed: {e}", status="failed"
                ))

        # Strip internal research keys — only return final document sections
        clean = {k: v for k, v in sections.items() if not k.startswith("_research_")}
        return clean, log

    async def improve_sections(
        self, sections: dict[str, str], improvements: list[str], doc_type: str
    ) -> dict[str, str]:
        """Re-generates sections that the reflector flagged for improvement."""

        improved = dict(sections)
        feedback = "\n".join(f"- {imp}" for imp in improvements)

        for section_name, content in sections.items():
            # Only re-do sections explicitly mentioned in feedback
            if any(section_name.lower() in imp.lower() for imp in improvements):
                logger.info(f"Re-improving section: {section_name}")
                prompt = IMPROVEMENT_PROMPT.format(
                    section=section_name, doc_type=doc_type,
                    original_content=content, improvements=feedback
                )
                improved[section_name] = await self.llm.generate(prompt)

        return improved

    def _run_research(self, task: TaskItem) -> str:
        """Gathers mock research data and formats it as readable text."""
        raw_data = gather_research(task.title, task.description)
        return format_research(raw_data)

    async def _run_generate(
        self, task: TaskItem, sections: dict, request: str, doc_type: str
    ) -> str:
        """Generates content for a document section using LLM + research context."""

        # Look for previously gathered research on this section's topic
        research_key = f"_research_{task.section}"
        research_data = sections.get(
            research_key, "No specific research data — use your domain knowledge."
        )

        prompt = CONTENT_PROMPT.format(
            doc_type=doc_type, section=task.section,
            description=task.description, research_data=research_data,
            request=request
        )
        return await self.llm.generate(prompt)
