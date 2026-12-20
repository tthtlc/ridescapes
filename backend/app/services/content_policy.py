"""Product-policy guardrails for public-facing content.

RideScapes must never label a route "safe", "fully accessible", "child-safe"
or "well lit" without dated, independently verified evidence. These helpers
reject unsupported claims in editor-submitted public copy instead of quietly
relying on reviewers.
"""

from __future__ import annotations

import re

from app.core.errors import AppError

# Phrases that assert an assurance level the platform cannot substantiate from
# mapped geometry, DEM data or lamp proximity.
UNSUPPORTED_SAFETY_CLAIMS = (
    r"\bsafe\s+route\b",
    r"\bfully\s+accessible\b",
    r"\bchild[\s-]?safe\b",
    r"\bchildren[\s-]safe\b",
    r"\bwell[\s-]?lit\b",
    r"\bsafely\s+lit\b",
    r"\blighting\s+coverage\b",
    r"\bguaranteed\s+safe\b",
    r"\bno\s+risk\b",
    r"\bcompletely\s+safe\b",
    r"\b100%\s+safe\b",
)

LIGHTING_TERMS = re.compile(r"\b(light(?:ing)?|lamp(?:s|posts?)?|illuminat\w*)\b", re.IGNORECASE)
MINIMUM_LIGHTING_WORDING = re.compile(r"mapped[\s-]lamp\s+proximity\s+coverage", re.IGNORECASE)


def find_unsupported_claims(text: str | None) -> list[str]:
    if not text:
        return []
    found: list[str] = []
    for pattern in UNSUPPORTED_SAFETY_CLAIMS:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(pattern.replace("\\b", "").replace("\\s+", " "))
    return found


def assert_public_copy_allowed(text: str | None, *, field: str = "description") -> None:
    """Validate editor public copy before publishing routes, stories or rides."""
    claims = find_unsupported_claims(text)
    if claims:
        raise AppError(
            422,
            "unsupported_safety_claim",
            "Public copy contains an assurance claim RideScapes cannot substantiate. "
            "Describe observed data instead (for example mapped-path coverage or "
            "mapped-lamp proximity coverage) and cite dated evidence.",
            details={"field": field, "claims": claims},
        )
    lighting_ok = MINIMUM_LIGHTING_WORDING.search(text or "")
    if not lighting_ok and text:
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if LIGHTING_TERMS.search(sentence) and re.search(r"coverage|100%|whole|entire", sentence):
                # Only reject if the sentence appears to make a coverage claim.
                if re.search(r"coverage|lit\s+throughout|entire(?:ly)?\s+lit", sentence, re.IGNORECASE):
                    raise AppError(
                        422,
                        "unsupported_lighting_claim",
                        "Use the term 'mapped-lamp proximity coverage', which describes mapped asset "
                        "proximity and is not evidence that a path is illuminated or safe at night.",
                        details={"field": field},
                    )


def evidence_summary_narrative(
    *,
    mapped_coverage_pct: float | None,
    unverified_connector_count: int,
    lighting_available: bool,
    lighting_note: str | None,
    elevation_available: bool,
    planning_only: bool = False,
) -> str:
    parts: list[str] = []
    if mapped_coverage_pct is not None:
        parts.append(f"{mapped_coverage_pct:.1f}% of this route follows mapped cycling-path geometry.")
    if unverified_connector_count:
        noun = "connecting section requires" if unverified_connector_count == 1 else "connecting sections require"
        parts.append(f"{unverified_connector_count} {noun} review before departure.")
    if not lighting_available:
        parts.append("Lighting information is unavailable for this route; mapped-lamp proximity data does not establish illumination.")
    elif lighting_note:
        parts.append(lighting_note)
    if not elevation_available:
        parts.append("Elevation information is unavailable, so terrain and arrival-time estimates carry wider uncertainty.")
    if planning_only:
        parts.append("This route includes planned or under-construction information and is not verified as currently rideable.")
    parts.append("Mapped geometry is not a safety, accessibility or traffic assessment.")
    return " ".join(parts)
