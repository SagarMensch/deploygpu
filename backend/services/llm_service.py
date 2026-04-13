"""
PharmaOps Intelligence -- LLM Service
Connects to Qwen3 via llama.cpp OpenAI-compatible API.
Production-only. No mocks.
"""
import asyncio
from typing import AsyncGenerator, Dict, Any
from openai import AsyncOpenAI
from loguru import logger

from config import get_settings
from prompts.deviation_qa import DEVIATION_QA_SYSTEM_PROMPT
from prompts.capa_draft import CAPA_DRAFT_SYSTEM_PROMPT
from prompts.audit_briefing import AUDIT_BRIEFING_SYSTEM_PROMPT
from prompts.sop_qa import SOP_QA_SYSTEM_PROMPT


class LLMService:
    """Service for interacting with Qwen3 via llama.cpp."""

    def __init__(self):
        self.settings = get_settings()
        self.client = AsyncOpenAI(
            base_url=self.settings.llamacpp_url,
            api_key="not-needed"
        )
        self.prompts = {
            "deviation_qa": DEVIATION_QA_SYSTEM_PROMPT,
            "sop_qa": SOP_QA_SYSTEM_PROMPT,
            "capa_draft": CAPA_DRAFT_SYSTEM_PROMPT,
            "audit_briefing": AUDIT_BRIEFING_SYSTEM_PROMPT,
        }

    async def generate(
        self,
        prompt_type: str,
        user_message: str,
        context: str = "",
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """Generate a response from the LLM."""
        system_prompt = self.prompts.get(prompt_type, self.prompts["deviation_qa"])

        if context:
            full_message = f"Context:\n{context}\n\nQuestion: {user_message}"
        else:
            full_message = user_message

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": full_message},
        ]

        if stream:
            return self._stream_response(messages)

        return await self._generate_response(messages)

    async def _generate_response(self, messages: list) -> str:
        """Generate a non-streaming response."""
        response = await self.client.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_max_tokens,
            stream=False,
        )
        return response.choices[0].message.content

    async def _stream_response(self, messages: list) -> AsyncGenerator[str, None]:
        """Generate a streaming response."""
        stream = await self.client.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_max_tokens,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def health_check(self) -> Dict[str, Any]:
        """Check LLM service health."""
        try:
            response = await self.client.models.list()
            return {"status": "up", "model": self.settings.llm_model}
        except Exception as e:
            return {"status": "down", "error": str(e)}
