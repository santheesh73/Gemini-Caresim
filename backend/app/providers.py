import asyncio
import json
from dataclasses import dataclass
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .config import Settings

T = TypeVar("T", bound=BaseModel)


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    incomplete: bool = False


class Provider:
    def __init__(self, settings: Settings, client: httpx.AsyncClient):
        self.settings = settings
        self.client = client

    async def structured(self, instruction: str, context: dict, default: T, usage: Usage) -> tuple[T, bool]:
        if self.settings.mode == "mock":
            return default, False
        schema = type(default).model_json_schema()
        prompt = json.dumps(context, ensure_ascii=False)
        usage.calls += 1
        try:
            async with asyncio.timeout(7):
                content = await self.request(instruction, prompt, schema, usage)
            return type(default).model_validate_json(content), False
        except (ValidationError, httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError, IndexError):
            usage.incomplete = True
            return default, True

    async def request(self, instruction: str, prompt: str, schema: dict, usage: Usage) -> str:
        settings = self.settings
        if settings.mode == "openai":
            response = await self.client.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {settings.key}"},
                json={
                    "model": settings.model,
                    "store": False,
                    "instructions": instruction,
                    "input": prompt,
                    "max_output_tokens": 500,
                    "text": {
                        "format": {
                            "type": "json_schema",
                            "name": schema["title"],
                            "strict": True,
                            "schema": schema,
                        }
                    },
                },
            )
            data = response.raise_for_status().json()
            counts = data.get("usage") or {}
            usage.input_tokens += counts.get("input_tokens", 0)
            usage.output_tokens += counts.get("output_tokens", 0)
            return "".join(
                part["text"]
                for item in data["output"]
                for part in item.get("content", [])
                if part["type"] == "output_text"
            )
        response = await self.client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.model}:generateContent",
            headers={"x-goog-api-key": settings.key},
            json={
                "systemInstruction": {"parts": [{"text": instruction}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "responseJsonSchema": schema,
                    "maxOutputTokens": 700,
                },
            },
        )
        data = response.raise_for_status().json()
        counts = data.get("usageMetadata", {})
        usage.input_tokens += counts.get("promptTokenCount", 0)
        usage.output_tokens += counts.get("candidatesTokenCount", 0) + counts.get("thoughtsTokenCount", 0)
        return "".join(
            part["text"]
            for part in data["candidates"][0]["content"]["parts"]
            if "text" in part and not part.get("thought")
        )
