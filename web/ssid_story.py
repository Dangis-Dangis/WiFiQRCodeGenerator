"""
Optional OpenAI-powered micro-stories inspired by Wi-Fi SSID names.
"""
from __future__ import annotations

import time
from dataclasses import dataclass


SYSTEM_PROMPT = """You are a playful, literate writer. Given only a Wi-Fi network name (SSID), write a very short vignette inspired by that name.

Rules:
- Write exactly 2 to 4 sentences total.
- Tone: witty, clever, warm, and family-friendly—never cruel, crude, or mean-spirited.
- Treat the SSID as a creative spark (wordplay, gentle humor, cozy imagery). Do not claim it is a real place or real people.
- Do not include technical jargon about routers unless it fits a joke in one short beat.
- Output plain prose only—no title, no bullet points, no quotation marks around the whole story."""


@dataclass
class StoryGenerationResult:
    text: str
    latency_ms: float
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None


def generate_ssid_story_detailed(
    ssid: str,
    *,
    api_key: str,
    model: str = "gpt-4o-mini",
    base_url: str | None = None,
    timeout: float = 45.0,
    system_prompt: str | None = None,
) -> StoryGenerationResult:
    """Call OpenAI and return text plus latency and token usage for observability (e.g. MLflow)."""
    ssid = ssid.strip()
    if not ssid:
        raise ValueError("SSID is empty")

    system_content = (system_prompt or "").strip() or SYSTEM_PROMPT

    from openai import OpenAI

    kwargs: dict = {"api_key": api_key, "timeout": timeout}
    if base_url:
        kwargs["base_url"] = base_url.rstrip("/")

    client = OpenAI(**kwargs)
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_content},
            {
                "role": "user",
                "content": f'The Wi-Fi network name is:\n"{ssid}"\n\nWrite the short story now.',
            },
        ],
        max_tokens=280,
        temperature=0.88,
    )
    latency_ms = (time.perf_counter() - t0) * 1000.0

    text = (resp.choices[0].message.content or "").strip()
    if not text:
        raise RuntimeError("Empty response from the language model")

    usage = getattr(resp, "usage", None)
    pt = getattr(usage, "prompt_tokens", None) if usage else None
    ct = getattr(usage, "completion_tokens", None) if usage else None
    tt = getattr(usage, "total_tokens", None) if usage else None

    return StoryGenerationResult(
        text=text,
        latency_ms=latency_ms,
        prompt_tokens=pt,
        completion_tokens=ct,
        total_tokens=tt,
    )


def generate_ssid_story(
    ssid: str,
    *,
    api_key: str,
    model: str = "gpt-4o-mini",
    base_url: str | None = None,
    timeout: float = 45.0,
    system_prompt: str | None = None,
) -> str:
    """Call the OpenAI Chat Completions API. Raises on HTTP/API errors.

    If ``system_prompt`` is None or blank after stripping, ``SYSTEM_PROMPT`` is used.
    """
    return generate_ssid_story_detailed(
        ssid,
        api_key=api_key,
        model=model,
        base_url=base_url,
        timeout=timeout,
        system_prompt=system_prompt,
    ).text
