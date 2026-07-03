"""Reflection engine — the agent evaluates its own output before shipping.
This is the core engineering improvement: a self-check loop that catches quality issues
and triggers re-generation of weak sections, producing genuinely better documents."""

import logging
from llm.client import LLMClient
from models.schemas import ReflectionResult

logger = logging.getLogger(__name__)

REFLECTION_PROMPT = """You are a senior quality reviewer for business documents.
Evaluate the document content below against the original user request.

=== ORIGINAL REQUEST ===
{request}

=== DOCUMENT TYPE ===
{doc_type}

=== DOCUMENT SECTIONS ===
{sections_text}

=== EVALUATION CRITERIA ===
1. Completeness — does it cover everything the request asked for?
2. Coherence — do sections flow logically and tell a consistent story?
3. Professionalism — is the language appropriate for a business document?
4. Specificity — does it include concrete details, numbers, and actionable items?
5. Usefulness — would a real stakeholder find this document valuable?

Return ONLY valid JSON:
{{
  "score": <integer 1-10>,
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "improvements": ["specific improvement mentioning which section", "another improvement"],
  "sections_to_improve": ["Section Name That Needs Work"],
  "verdict": "approved" or "needs_revision"
}}

Rules:
- Score 7 or higher = "approved" (good enough to deliver)
- Score below 7 = "needs_revision" (needs another pass)
- Be specific in improvements — name the section and what's wrong
- Always provide 2-3 of each: strengths and improvements"""


class Reflector:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def evaluate(
        self, request: str, doc_type: str, sections: dict[str, str]
    ) -> ReflectionResult:
        """Reviews generated content and returns a quality score with actionable feedback.
        The orchestrator uses this to decide: ship it or loop back for improvements."""

        logger.info("Running self-reflection — evaluating document quality...")

        # Format all sections for the reviewer
        sections_text = ""
        for name, content in sections.items():
            sections_text += f"\n\n### {name}\n{content}"

        prompt = REFLECTION_PROMPT.format(
            request=request, doc_type=doc_type, sections_text=sections_text
        )

        try:
            raw = await self.llm.generate(prompt, expect_json=True)

            result = ReflectionResult(
                score=min(max(raw.get("score", 5), 1), 10),     # clamp to valid range
                strengths=raw.get("strengths", []),
                improvements=raw.get("improvements", []),
                sections_to_improve=raw.get("sections_to_improve", []),
                verdict=raw.get("verdict", "approved")
            )
        except Exception as e:
            # If reflection itself fails, don't block the whole pipeline — just approve
            logger.warning(f"Reflection failed ({e}), defaulting to approved")
            result = ReflectionResult(
                score=6, strengths=["Document generated successfully"],
                improvements=["Reflection unavailable — manual review recommended"],
                sections_to_improve=[], verdict="approved"
            )

        logger.info(f"Reflection result: {result.score}/10 — {result.verdict}")
        return result
