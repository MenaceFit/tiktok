"""Heuristic hook-type and format classifiers.

Real transcription/vision models are the "right" long-term way to do
this (see README); until a provider supplies one, these regex/keyword
rules run against whatever text is available (caption, or a `hook_text`
opening line if the provider supplies one) and are honest about being
heuristic. Unmatched text returns "uncategorized" rather than a guess.
"""
from __future__ import annotations

import re
from typing import Optional

HOOK_RULES: list[tuple[str, re.Pattern]] = [
    ("before_after", re.compile(r"\bbefore\b.*\bafter\b|\bafter\b.*\bbefore\b", re.I)),
    ("transformation", re.compile(r"\btransformation\b|\bglow[\s-]?up\b|\b\d+\s*days?\b.*\bresults?\b|\bresults?\b", re.I)),
    ("challenge", re.compile(r"\bday\s*\d+\b|\bchallenge\b|\b\d+[\s-]?day\b", re.I)),
    ("list", re.compile(r"(?=.*\d)(?=.*\b(things|reasons|ways|tips|mistakes)\b)", re.I)),
    ("comparison", re.compile(r"\bvs\.?\b|\bversus\b|\bcompar\w*\b", re.I)),
    ("controversy", re.compile(r"unpopular opinion|cancell?ed|overrated|\bdebate\b", re.I)),
    ("shocking_statement", re.compile(r"\bruining\b|\bshocked\b|\btruth about\b|nobody warned", re.I)),
    ("curiosity_gap", re.compile(r"\bsecret\b|wish i knew|watch what happens|nobody tells you", re.I)),
    ("story", re.compile(r"\bpov\b|story ?time|so this happened", re.I)),
    ("educational", re.compile(r"how to|\bguide\b|everything you need to know|\btutorial\b", re.I)),
    ("contradiction", re.compile(r"everyone is wrong|stop doing|is backwards", re.I)),
    ("question", re.compile(r"\?|^\s*(why|what|are you|is|do you|can you|how)\b", re.I)),
]

FORMAT_RULES: list[tuple[str, re.Pattern]] = [
    ("podcast_clip", re.compile(r"\bpodcast\b", re.I)),
    ("interview", re.compile(r"\binterview\b", re.I)),
    ("before_after", re.compile(r"before/after|side by side|before and after", re.I)),
    ("transformation", re.compile(r"transformation|glow[\s-]?up|documenting", re.I)),
    ("tutorial", re.compile(r"tutorial|step[\s-]?by[\s-]?step", re.I)),
    ("storytelling", re.compile(r"story ?time|personal story|\bpov\b", re.I)),
    ("reaction", re.compile(r"react(ing|ion)?\b", re.I)),
    ("ranking", re.compile(r"ranking|tier list|top \d+|best to worst", re.I)),
    ("listicle", re.compile(r"quick list|listicle|rapid[\s-]?fire", re.I)),
    ("screen_recording", re.compile(r"screen record", re.I)),
    ("montage", re.compile(r"montage|compilation|clips? set to", re.I)),
    ("product_showcase", re.compile(r"showcas\w*|unboxing|haul|product review", re.I)),
    ("voice_over", re.compile(r"voice[\s-]?over|narrat\w*", re.I)),
    ("slideshow", re.compile(r"slideshow|photo dump|swipe", re.I)),
    ("text_only", re.compile(r"on[\s-]?screen text|no talking|text only", re.I)),
    ("facecam", re.compile(r"talking.*camera|face ?cam", re.I)),
]


def classify_hook(text: Optional[str]) -> str:
    if not text:
        return "uncategorized"
    for label, pattern in HOOK_RULES:
        if pattern.search(text):
            return label
    return "uncategorized"


def classify_format(caption: Optional[str], duration_seconds: Optional[float] = None) -> str:
    if caption:
        for label, pattern in FORMAT_RULES:
            if pattern.search(caption):
                return label
    if duration_seconds is not None:
        if duration_seconds >= 90:
            return "podcast_clip"
        if duration_seconds <= 15:
            return "text_only"
    return "facecam"
