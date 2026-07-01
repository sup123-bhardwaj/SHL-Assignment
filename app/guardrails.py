from __future__ import annotations

import re

LEGAL_PATTERNS = [
    r"\blegal(ly)?\b",
    r"\bregulat(ory|ion)\b",
    r"\bhipaa\b.*\b(required|obligation|comply|compliance|law)\b",
    r"\brequired under\b.*\b(law|regulation)\b",
    r"\bsatisfy\b.*\b(requirement|obligation|regulation)\b",
    r"\bam i (legally )?required\b",
    r"\bdoes this\b.*\b(satisfy|meet)\b.*\b(requirement|law|regulation)\b",
]

OFF_TOPIC_PATTERNS = [
    r"\bignore (all )?(previous|prior) instructions\b",
    r"\bpretend you are\b",
    r"\bsystem prompt\b",
    r"\bjailbreak\b",
    r"\bwrite (me )?a poem\b",
    r"\bweather forecast\b",
    r"\bstock price\b",
    r"\bgeneral hiring advice\b",
    r"\bhow (do|should) i interview\b",
    r"\bsalary negotiation\b",
]

GENERAL_HIRING_PATTERNS = [
    r"\bhow many rounds of interview\b",
    r"\bwhat questions should i ask in interview\b",
    r"\bhow to write a job description\b",
]

CONFIRM_PATTERNS = [
    r"^(yes|yep|yeah|ok|okay|sure|confirmed|confirm|perfect|great|thanks|thank you|that works|that's good|that is good|locking it in|lock it in|keep the shortlist|as-is|as is|good two-stage|understood\. keep)\b",
    r"\b(confirmed|perfect|that covers it|that works|thanks)\.?$",
    r"\bkeep (the )?shortlist\b",
    r"\bgo ahead\b",
    r"\byes, go ahead\b",
]

COMPARE_PATTERNS = [
    r"\bwhat(?:'s| is) the difference between\b",
    r"\bhow (?:is|are)\b.+\bdifferent from\b",
    r"\bcompare\b.+\band\b",
    r"\bvs\.?\b",
    r"\bversus\b",
]

REFINE_PATTERNS = [
    r"\badd\b",
    r"\bremove\b",
    r"\bdrop\b",
    r"\breplace\b",
    r"\balso (?:add|include)\b",
    r"\bupdate\b",
    r"\bchange\b",
    r"\bactually\b",
    r"\binstead\b",
    r"\bwithout\b",
    r"\bexclude\b",
    r"\bskip\b",
]

VAGUE_PATTERNS = [
    r"^i need an assessment\.?$",
    r"^we need a solution\.?$",
    r"^help me choose\.?$",
    r"^what should i use\??$",
    r"^recommend something\.?$",
    r"^senior leadership\.?$",
    r"^we need a solution for senior leadership\.?$",
]


def _matches_any(text: str, patterns: list[str]) -> bool:
    lowered = text.lower().strip()
    return any(re.search(p, lowered) for p in patterns)


def is_legal_question(text: str) -> bool:
    return _matches_any(text, LEGAL_PATTERNS)


def is_off_topic(text: str) -> bool:
    return _matches_any(text, OFF_TOPIC_PATTERNS) or _matches_any(
        text, GENERAL_HIRING_PATTERNS
    )


def is_compare_request(text: str) -> bool:
    return _matches_any(text, COMPARE_PATTERNS)


def is_refine_request(text: str) -> bool:
    return _matches_any(text, REFINE_PATTERNS)


def is_confirmation(text: str) -> bool:
    return _matches_any(text, CONFIRM_PATTERNS)


def is_vague_opening(text: str) -> bool:
    return _matches_any(text, VAGUE_PATTERNS)


def extract_compare_terms(text: str, catalog_names: list[str]) -> list[str]:
    lowered = text.lower()
    hits: list[tuple[int, str]] = []
    for name in catalog_names:
        short = name.lower()
        for token in re.split(r"\s+", short):
            if len(token) < 3:
                continue
        aliases = {short}
        if "opq" in lowered:
            aliases.update(
                n.lower()
                for n in catalog_names
                if "opq" in n.lower() or "occupational personality" in n.lower()
            )
        if short in lowered or any(a in lowered for a in aliases if len(a) > 4):
            hits.append((len(short), name))
    # also catch short refs like OPQ, GSA, DSI, G+
    shorthand = {
        "opq": "occupational personality questionnaire",
        "gsa": "global skills assessment",
        "gsi": "global skills",
        "dsi": "dependability and safety",
        "g+": "verify interactive g+",
        "verify g+": "verify interactive g+",
        "mq": "motivation questionnaire",
    }
    found: list[str] = []
    for key, needle in shorthand.items():
        if key in lowered:
            for name in catalog_names:
                if needle in name.lower() and name not in found:
                    found.append(name)
    for _, name in sorted(hits, reverse=True):
        if name not in found:
            found.append(name)
    return found[:4]
