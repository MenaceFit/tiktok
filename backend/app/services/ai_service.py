"""Claude qualitative analysis layer (spec sections 46-47).

Claude never sees raw scraped text or invents metrics — it receives only
the already-computed, structured niche report and is asked to explain
it (WHY / WHAT / HOW / MONETIZATION / CONTENT OPPORTUNITY), grounded
entirely in the numbers it was handed.
"""
from __future__ import annotations

import json
from typing import Optional

from app.config import get_settings

SYSTEM_PROMPT = """You are a TikTok market intelligence analyst.
You must base every conclusion on the supplied dataset.
Never invent metrics.
Clearly distinguish observed facts, calculations, estimates and hypotheses.
Prioritize median and percentile statistics over simple averages.
Pay particular attention to creators with 10k-50k followers.
Identify niches where relatively small creators repeatedly achieve disproportionate reach.
Evaluate both virality and monetization potential.
A viral niche with poor monetization should not automatically rank highly.
A moderately viral niche with exceptional monetization potential may be more valuable.
Explain your reasoning quantitatively.

Respond ONLY with a JSON object with these exact keys: "why" (string), "what" (string),
"how" (string), "monetization" (string), "content_opportunity" (string),
"content_ideas" (array of up to 20 short strings — principles/angles, never a copy of
existing captions), "risks" (array of strings), "confidence_note" (string).
Never state a claim more strongly than the confidence/sample-size data supports; if the
sample is small or preliminary, say so explicitly in confidence_note."""


def _build_user_message(report: dict) -> str:
    trimmed = {
        "niche": report["niche"],
        "opportunity_score": report["opportunity_score"],
        "opportunity_components": report["opportunity_components"],
        "market_status": report.get("market_status"),
        "dataset": report["dataset"],
        "virality": report["virality"],
        "small_creator_success": {
            "small_creators_count": report["small_creator_success"]["small_creators_count"],
            "small_creators_with_1m_video": report["small_creator_success"]["small_creators_with_1m_video"],
            "score": report["small_creator_success"]["score"],
            "proof_sample": report["small_creator_success"]["proof"][:8],
        },
        "growth": report["growth"],
        "competition": report["competition"],
        "content_depth": report["content_depth"],
        "monetization": report["monetization"],
        "best_formats": report["best_formats"],
        "best_hooks": report["best_hooks"],
        "detected_patterns": report["detected_patterns"][:5],
        "warnings": report["warnings"],
        "confidence": report["confidence"],
    }
    return (
        "Here is the structured, already-computed dataset for one TikTok niche. "
        "Analyze it and respond following the system instructions exactly.\n\n"
        f"{json.dumps(trimmed, default=str)}"
    )


def build_messages(report: dict) -> list[dict]:
    return [{"role": "user", "content": _build_user_message(report)}]


def generate_qualitative_analysis(report: dict) -> dict:
    settings = get_settings()
    if not settings.anthropic_api_key:
        return {
            "available": False,
            "reason": "ANTHROPIC_API_KEY is not configured — set it in .env to enable AI narrative analysis. "
                       "All quantitative sections of the report above are unaffected.",
        }

    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=build_messages(report),
    )
    text = "".join(block.text for block in response.content if getattr(block, "type", None) == "text")

    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        parsed = {"narrative": text}

    parsed["available"] = True
    return parsed
