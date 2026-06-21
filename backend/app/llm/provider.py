from abc import ABC, abstractmethod
from typing import Any
import json
import re
import httpx
from app.config import get_settings


class LLMConfigurationError(RuntimeError):
    pass


class LLMConnectionError(RuntimeError):
    pass


class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.8) -> str:
        pass

    async def generate_json(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.7
    ) -> dict[str, Any]:
        raw = await self.generate(
            system_prompt + "\n\nRespond ONLY with valid JSON, no markdown fences.",
            user_prompt,
            temperature,
        )
        return self._parse_json(raw)

    @abstractmethod
    async def test_connection(self) -> dict[str, Any]:
        pass

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        text = text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group())
            raise ValueError(f"Failed to parse JSON from LLM response: {text[:200]}")


class OpenAIProvider(LLMProvider):
    def __init__(self):
        self.settings = get_settings()

    async def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.8) -> str:
        if not self.settings.openai_api_key or self.settings.openai_api_key == "your-key-here":
            raise LLMConfigurationError("OPENAI_API_KEY is required. IdeaForge cannot run without a real LLM API.")

        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                resp = await client.post(
                    f"{self.settings.openai_base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                    json={
                        "model": self.settings.llm_model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": temperature,
                    },
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
            except httpx.HTTPStatusError as exc:
                detail = exc.response.text[:500] if exc.response is not None else str(exc)
                raise LLMConnectionError(f"LLM API returned an error: {detail}") from exc
            except httpx.HTTPError as exc:
                raise LLMConnectionError(f"Failed to connect to LLM API: {exc}") from exc

    async def test_connection(self) -> dict[str, Any]:
        content = await self.generate(
            "You are a health check endpoint. Reply with valid JSON only.",
            '{"ping":"IdeaForge LLM health check"}',
            temperature=0,
        )
        return {
            "ok": True,
            "provider": self.settings.llm_provider,
            "model": self.settings.llm_model,
            "base_url": self.settings.openai_base_url,
            "sample": content[:300],
        }


_llm_instance: LLMProvider | None = None


def get_llm() -> LLMProvider:
    global _llm_instance
    if _llm_instance is None:
        settings = get_settings()
        if settings.llm_provider == "openai":
            _llm_instance = OpenAIProvider()
        else:
            _llm_instance = OpenAIProvider()
    return _llm_instance
