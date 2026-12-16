"""Thin wrapper around any OpenAI-compatible chat endpoint."""
import json
import re

from openai import OpenAI

from .config import settings


def get_client() -> OpenAI:
    return OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)


def parse_json(text: str) -> dict:
    """Parse the first JSON object in a model output, even if fenced in prose."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object in model output: {text[:200]!r}")
    return json.loads(text[start : end + 1])


def chat_json(system: str, user: str) -> dict:
    """Ask the model for JSON; tolerate servers that lack json mode."""
    client = get_client()
    kwargs = dict(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
    )
    try:
        resp = client.chat.completions.create(
            response_format={"type": "json_object"}, **kwargs
        )
    except Exception:
        resp = client.chat.completions.create(**kwargs)
    return parse_json(resp.choices[0].message.content or "")