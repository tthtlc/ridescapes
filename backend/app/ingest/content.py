"""Validation for manually curated heritage, nature and photo content packages.

Manual curation is a first-class workflow: if no official open dataset exists,
an editor prepares a package with sources, review status and licensing. This
validator rejects unsourced claims before content can be approved.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.services.content_policy import find_unsupported_claims


def _load(path: str) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Content package is unreadable: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Content package must be a JSON object")
    return payload


def validate_heritage(payload: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    route = payload.get("route") or {}
    if not route.get("title"):
        errors.append("route.title is required")
    for field in ("summary", "description"):
        claims = find_unsupported_claims(route.get(field))
        if claims:
            errors.append(f"route.{field} contains unsupported safety claims: {claims}")
    stops = payload.get("stops") or []
    if not stops:
        errors.append("at least one heritage stop is required")
    for index, stop in enumerate(stops, start=1):
        prefix = f"stops[{index}]"
        if not stop.get("title"):
            errors.append(f"{prefix}.title is required")
        sources = stop.get("sources") or []
        if not sources:
            errors.append(f"{prefix} has no source list; unsourced historical claims are not allowed")
        for source_index, source in enumerate(sources, start=1):
            if not (source.get("url") or "").startswith(("http://", "https://")):
                errors.append(f"{prefix}.sources[{source_index}] needs an http(s) URL")
            if not source.get("publisher"):
                warnings.append(f"{prefix}.sources[{source_index}] has no publisher")
        if not stop.get("factual_content"):
            errors.append(f"{prefix}.factual_content is required and must be separated from interpretation")
        if not stop.get("languages"):
            warnings.append(f"{prefix} has no language list; default to English")
        if stop.get("audio") and not stop.get("transcript"):
            errors.append(f"{prefix} has audio but no accessibility transcript")
        if stop.get("audio") and not stop.get("audio_license"):
            errors.append(f"{prefix} audio needs a license/attribution")
        if stop.get("image") and not stop.get("image_license"):
            errors.append(f"{prefix} image needs a license/attribution")
        if stop.get("review_status") == "approved" and not sources:
            errors.append(f"{prefix} cannot be approved without sources")
    return {
        "kind": "heritage",
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "stop_count": len(stops),
        "note": "Approval requires a non-empty source list per stop and a transcript for audio.",
    }


def validate_nature(payload: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    stops = payload.get("stops") or []
    if not stops:
        errors.append("at least one nature stop is required")
    for index, stop in enumerate(stops, start=1):
        prefix = f"stops[{index}]"
        if not stop.get("observation_prompt"):
            errors.append(f"{prefix}.observation_prompt is required")
        if stop.get("sensitivity") in {"sensitive", "restricted"} and stop.get("public_location") is True:
            errors.append(f"{prefix} is sensitive/restricted but public_location is true")
        if stop.get("sensitive") and stop.get("exact_coordinates_in_public"):
            errors.append(f"{prefix} would publish exact sensitive coordinates")
    guidance = payload.get("guidance") or []
    if not guidance:
        errors.append("conservation/park guidance is required")
    for index, item in enumerate(guidance, start=1):
        if not (item.get("source_url") or "").startswith(("http://", "https://")):
            errors.append(f"guidance[{index}] needs an official source URL")
    observations = payload.get("observations") or []
    for index, observation in enumerate(observations, start=1):
        if observation.get("public") and not observation.get("approximate_location"):
            errors.append(f"observations[{index}] is public but has no approximate location")
        if observation.get("sensitivity") in {"sensitive", "restricted"} and observation.get("exact_location"):
            errors.append(f"observations[{index}] exposes an exact sensitive location")
    if not payload.get("data_use_disclosure"):
        warnings.append("data_use_disclosure is recommended for citizen-science observation packages")
    return {
        "kind": "nature",
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "stop_count": len(stops),
        "note": "Sensitive wildlife locations must use approximate zones and never exact coordinates.",
    }


def validate_photo(payload: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    viewpoints = payload.get("viewpoints") or []
    if not viewpoints:
        errors.append("at least one viewpoint is required")
    safety_fields = ("safety_notes", "photography_permissions")
    for index, viewpoint in enumerate(viewpoints, start=1):
        prefix = f"viewpoints[{index}]"
        if not viewpoint.get("name"):
            errors.append(f"{prefix}.name is required")
        for field in safety_fields:
            if not viewpoint.get(field):
                errors.append(f"{prefix}.{field} is required before publication")
        if not (viewpoint.get("source_url") or "").startswith(("http://", "https://")):
            warnings.append(f"{prefix} has no source URL for access/permission review")
        if viewpoint.get("image") and not viewpoint.get("image_license"):
            errors.append(f"{prefix} image needs a license/attribution")
        if viewpoint.get("ride_line_point") and viewpoint.get("location") == viewpoint.get("ride_line_point"):
            warnings.append(
                f"{prefix} uses the same riding and photography point; separate them to make the stop-first workflow explicit"
            )
    itinerary = payload.get("itinerary") or {}
    if itinerary and not itinerary.get("photo_permission_confirmed"):
        errors.append("published itineraries require photo permission confirmation")
    return {
        "kind": "photo",
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "viewpoint_count": len(viewpoints),
        "note": "Every stop needs safe-stop, no-blocking, park-bicycle and no-trespass guidance.",
    }


def validate_package(path: str, kind: str) -> dict[str, Any]:
    payload = _load(path)
    if kind == "heritage":
        return validate_heritage(payload)
    if kind == "nature":
        return validate_nature(payload)
    if kind == "photo":
        return validate_photo(payload)
    raise ValueError("kind must be heritage, nature or photo")
