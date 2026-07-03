import json
import asyncio
import logging
from groq import AsyncGroq
from config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Thin wrapper around Groq — centralizes all LLM calls with built-in retry."""

    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set. Copy .env.example to .env and add your key.")
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model = settings.MODEL_NAME

    async def generate(self, prompt: str, expect_json: bool = False, max_retries: int = 3) -> str | dict:
        """Call the LLM with automatic retry on failures.
        If expect_json=True, parses the response as JSON and retries on parse errors."""

        last_error = None
        for attempt in range(max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=4096,
                )
                text = response.choices[0].message.content

                if expect_json:
                    return self._parse_json(text)
                return text

            except json.JSONDecodeError as e:
                last_error = e
                logger.warning(f"JSON parse failed (attempt {attempt + 1}/{max_retries})")
                # Append a hint to the prompt for the retry
                prompt += "\n\nIMPORTANT: Return ONLY valid JSON. No markdown fences, no extra text."

            except Exception as e:
                last_error = e
                logger.warning(f"LLM call failed: {e} (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1 * (attempt + 1))  # simple backoff

        raise RuntimeError(f"LLM failed after {max_retries} attempts: {last_error}")

    def _parse_json(self, text: str) -> dict:
        """Extract JSON from LLM response, stripping markdown code fences if present."""
        text = text.strip()

        # LLMs often wrap JSON in ```json ... ``` blocks
        if text.startswith("```"):
            text = text.split("\n", 1)[1]       # remove first line (```json)
            text = text.rsplit("```", 1)[0]     # remove closing ```

        return json.loads(text.strip())
