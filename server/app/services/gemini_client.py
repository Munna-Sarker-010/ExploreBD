from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import httpx

from ..core.config import settings

GENERATION_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
    "gemini-2.0-flash",
]

LIVE_SEARCH_SYNTHESIS_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
    "gemini-2.0-flash",
]


async def _discover_gemini_models() -> list[str]:
    if not settings.GEMINI_API_KEY:
        return []
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(
                "https://generativelanguage.googleapis.com/v1beta/models",
                params={"key": settings.GEMINI_API_KEY},
            )
            if r.status_code != 200:
                return []
            models = r.json().get("models") or []
            out: list[str] = []
            for m in models:
                if not isinstance(m, dict):
                    continue
                methods = m.get("supportedGenerationMethods") or []
                name = (m.get("name") or "").replace("models/", "")
                if "generateContent" in methods and "flash" in name.lower():
                    out.append(name)
            return out[:4]
    except Exception:
        return []


def _get_models(use_search: bool = False) -> list[str]:
    models = LIVE_SEARCH_SYNTHESIS_MODELS if use_search else GENERATION_MODELS
    out: list[str] = []
    for m in models:
        if m not in out:
            out.append(m)
    return out


def _extract_json(text: str) -> dict[str, Any]:
    stripped = (text or "").strip()
    stripped = re.sub(r"^```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
    stripped = re.sub(r"\s*```$", "", stripped)
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end != -1 and end > start:
        stripped = stripped[start : end + 1]
    return json.loads(stripped)


async def _generate_once(
    model: str,
    prompt: str,
    *,
    json_mode: bool = False,
    max_tokens: int = 2048,
    timeout: float = 25.0,
) -> str:
    print(f"[GEMINI API] Generating with model: {model} | Prompt length: {len(prompt)}")
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing in environment")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    params = {"key": settings.GEMINI_API_KEY}

    gen_config: dict[str, Any] = {
        "temperature": 0.7,
        "topP": 0.9,
        "maxOutputTokens": max_tokens,
    }
    if json_mode:
        gen_config["responseMimeType"] = "application/json"

    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": gen_config,
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(url, params=params, json=payload)
        r.raise_for_status()
        data = r.json()

    return data["candidates"][0]["content"]["parts"][0]["text"]


async def generate_json(prompt: str) -> dict[str, Any]:
    last_err: Exception | None = None
    candidates = _get_models(use_search=False)
    for model in candidates:
        try:
            text = await _generate_once(
                model,
                prompt,
                json_mode=True,
                max_tokens=4096,
                timeout=18.0,
            )
            return _extract_json(text)
        except Exception as e:
            print(f"[GEMINI API] Model {model} failed: {type(e).__name__} - {str(e)}")
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (401, 403):
                raise
            last_err = e
            continue
    for model in await _discover_gemini_models():
        if model in candidates:
            continue
        try:
            text = await _generate_once(model, prompt, json_mode=True, max_tokens=4096, timeout=18.0)
            return _extract_json(text)
        except Exception as e:
            last_err = e
    raise last_err or RuntimeError("Gemini generation failed for all models")


async def generate_text(prompt: str, use_search: bool = False) -> str:
    last_err: Exception | None = None
    candidates = _get_models(use_search=use_search)
    for model in candidates:
        try:
            text = await _generate_once(model, prompt, max_tokens=2048, timeout=18.0)
            if not text:
                raise RuntimeError(f"Model {model} yielded no content.")
            return str(text).strip()
        except Exception as e:
            print(f"[GEMINI API] Model {model} failed: {type(e).__name__} - {str(e)}")
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (401, 403):
                raise
            last_err = e
            continue
    for model in await _discover_gemini_models():
        if model in candidates:
            continue
        try:
            text = await _generate_once(model, prompt, max_tokens=2048, timeout=18.0)
            if text:
                return str(text).strip()
        except Exception as e:
            last_err = e
    raise last_err or RuntimeError("Gemini generation failed for all models")


async def _stream_generate_once(model: str, prompt: str):
    print(f"[GEMINI STREAM] Generating with model: {model} | Prompt length: {len(prompt)}")
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing in environment")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"
    params = {"key": settings.GEMINI_API_KEY}

    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "topP": 0.9,
            "maxOutputTokens": 2048,
        },
    }

    async with httpx.AsyncClient(timeout=35.0) as client:
        async with client.stream("POST", url, params=params, json=payload) as r:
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
                        if "candidates" in data and len(data["candidates"]) > 0:
                            content = data["candidates"][0].get("content", {})
                            parts = content.get("parts", [])
                            if parts:
                                yield parts[0].get("text", "")
                    except Exception as e:
                        print(f"Error parsing SSE chunk: {e}")


async def async_stream_text(prompt: str, use_search: bool = False):
    last_err: Exception | None = None
    candidates = _get_models(use_search=use_search)
    discovered = await _discover_gemini_models()
    all_models = candidates + [m for m in discovered if m not in candidates]
    for model in all_models:
        try:
            yielded_any = False
            async for chunk in _stream_generate_once(model, prompt):
                yielded_any = True
                yield chunk
            if not yielded_any:
                raise RuntimeError(f"Model {model} yielded no content.")
            return
        except Exception as e:
            print(f"[GEMINI STREAM] Model {model} failed: {type(e).__name__} - {str(e)}")
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (401, 403):
                raise
            last_err = e
            await asyncio.sleep(0.2)
            continue
    raise last_err or RuntimeError("Gemini streaming failed for all models")
