from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

import httpx

from ..core.config import settings

GROQ_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]


async def _discover_groq_models() -> list[str]:
    if not settings.GROQ_API_KEY:
        return []
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(
                "https://api.groq.com/openai/v1/models",
                headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
            )
            if r.status_code != 200:
                return []
            items = r.json().get("data") or []
            ids = [
                m["id"]
                for m in items
                if isinstance(m, dict)
                and m.get("id")
                and m.get("active", True)
                and "whisper" not in m["id"].lower()
                and "guard" not in m["id"].lower()
                and "tts" not in m["id"].lower()
            ]
            return ids[:5]
    except Exception:
        return []


async def _candidate_groq_models() -> list[str]:
    discovered = await _discover_groq_models()
    out: list[str] = []
    for m in GROQ_MODELS + discovered:
        if m not in out:
            out.append(m)
    return out


async def _generate_once(model: str, prompt: str, *, max_tokens: int = 2048, timeout: float = 25.0) -> str:
    print(f"[GROQ API] Generating with model: {model} | Prompt length: {len(prompt)}")
    if not settings.GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is missing in environment")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": max_tokens,
        "top_p": 0.9,
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(url, headers=headers, json=payload)
        r.raise_for_status()
        data = r.json()

    return data["choices"][0]["message"]["content"]


async def generate_text(prompt: str, *, max_tokens: int = 4096) -> str:
    last_err: Exception | None = None
    for model in await _candidate_groq_models():
        try:
            text = await _generate_once(model, prompt, max_tokens=max_tokens, timeout=25.0)
            if not text:
                raise RuntimeError(f"Model {model} yielded no content.")
            return str(text).strip()
        except Exception as e:
            print(f"[GROQ API] Model {model} failed: {type(e).__name__} - {str(e)}")
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (401, 403):
                raise
            last_err = e
            continue
    raise last_err or RuntimeError("Groq generation failed for all models")


async def _stream_generate_once(model: str, prompt: str) -> AsyncGenerator[str, None]:
    print(f"[GROQ STREAM] Generating with model: {model} | Prompt length: {len(prompt)}")
    if not settings.GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is missing in environment")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 2048,
        "top_p": 0.9,
        "stream": True,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as r:
            if r.status_code >= 400:
                await r.aread()
                r.raise_for_status()
            async for line in r.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        continue
                    try:
                        data = json.loads(data_str)
                        if "choices" in data and len(data["choices"]) > 0:
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                    except Exception:
                        pass


async def async_stream_text(prompt: str) -> AsyncGenerator[str, None]:
    last_err: Exception | None = None
    for model in await _candidate_groq_models():
        try:
            yielded_any = False
            async for chunk in _stream_generate_once(model, prompt):
                yielded_any = True
                yield chunk
            if not yielded_any:
                raise RuntimeError(f"Model {model} yielded no content.")
            return
        except Exception as e:
            print(f"[GROQ STREAM] Model {model} failed: {type(e).__name__} - {str(e)}")
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (401, 403):
                raise
            last_err = e
            await asyncio.sleep(0.2)
            continue
    raise last_err or RuntimeError("Groq streaming failed for all models")
