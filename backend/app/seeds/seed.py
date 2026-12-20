"""Seed RideScapes with realistic, sourced demo data for all four vertical slices.

Usage (development only):
    python -m app.seeds.seed --reset
    python -m app.seeds.seed --reset --skip-media

Every route is labelled ``demo_fixture`` and every historical heritage claim has
a source list. Imports preserve official source attributes; the demo lamp clip
is explicitly marked as incomplete.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import io
import json
import subprocess
import tempfile
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import AsyncSessionLocal, engine
from app.ingest.base import get_or_create_source
from app.ingest.cycling_paths import ingest_cycling_paths
from app.ingest.lamps import ingest_lamp_posts
from app.ingest.nparks_reference import ingest_nparks_dataset
from app.ingest.pcn import ingest_park_connectors
from app.ingest.planned import ingest_hdb_under_construction
from app.ingest.uav_zones import ingest_uav_zones
from app.models import (
    BikeParking,
    ConsentRecord,
    CyclingPathVersion,
    DataSource,
    HeritageStop,
    HeritageStopSource,
    HeritageStory,
    MapLayer,
    ModerationAction,
    NatureGuidance,
    NatureObservation,
    NatureStop,
    ObservationCategory,
    Profile,
    Report,
    ReportCategory,
    ReportStatusHistory,
    RideLeader,
    RideLocationShare,
    RideParticipant,
    RideReport,
    RiderPreference,
    Route,
    RouteEvidence,
    RouteSection,
    RouteStop,
    RouteVersion,
    SocialRide,
    SocialRideMessage,
    User,
    Viewpoint,
)
from app.models.enums import (
    ConsentType,
    DatasetLayerType,
    EvidenceCategory,
    EvidenceStatus,
    MediaAccessPolicy,
    ModerationActionKind,
    ObservationReviewStatus,
    ParticipantRole,
    ParticipantStatus,
    ReviewStatus,
    RouteKind,
    RouteSectionKind,
    RouteStatus,
    RouteStopKind,
    SensitivityLevel,
    SocialRideStatus,
    UserRole,
    ViewpointStatus,
)
from app.seeds.demo_content import (
    HERITAGE_ROUTE,
    HERITAGE_STOPS,
    NATURE_GUIDANCE,
    NATURE_ROUTE,
    NATURE_STOPS,
    OBSERVATION_CATEGORIES,
    PHOTO_ROUTE,
    REPORT_CATEGORIES,
    SOCIAL_RIDE,
    SOCIAL_ROUTE,
    VIEWPOINTS,
)
from app.seeds.nparks_reference import FIXTURE_FILES as NPARKS_FIXTURE_FILES
from app.services.content_policy import evidence_summary_narrative
from app.services.elevation import estimate_duration_minutes, profile_for_route
from app.services.geo import (
    line_length_m,
    sample_along_line,
    snap_coordinate,
    to_geojson,
    wkt_line,
    wkt_point,
)
from app.services.media import store_upload
from app.services.nparks import NPARKS_DATASETS
from app.services.photo import create_itinerary
from app.services.social import refresh_matches

logger = get_logger(__name__)
SGT = ZoneInfo("Asia/Singapore")
DEMO_PASSWORD = "RideSafe!2026"
NOW = datetime.now(UTC)
TODAY = datetime.now(SGT).date()
FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"


# ---------------------------------------------------------------------------
# Reset and helpers
# ---------------------------------------------------------------------------


async def truncate_all(db: AsyncSession) -> None:
    table_names = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    await db.execute(text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"))
    await db.commit()


def _password_hash() -> str:
    return hash_password(DEMO_PASSWORD)


async def _user(
    db: AsyncSession,
    *,
    email: str,
    name: str,
    role: UserRole,
    area: str,
    bio: str,
    password_hash: str,
    languages: list[str] | None = None,
    public: bool = False,
) -> User:
    user = User(
        email=email,
        password_hash=password_hash,
        display_name=name,
        role=role,
        is_active=True,
        email_verified_at=NOW,
    )
    db.add(user)
    await db.flush()
    db.add(
        Profile(
            user_id=user.id,
            bio=bio,
            home_area=area,
            public_area=area,
            public_profile=public,
            languages=languages or ["en"],
            cycling_experience="returning" if role != UserRole.ride_leader else "experienced",
        )
    )
    db.add(
        RiderPreference(
            user_id=user.id,
            pace_preference="conversational",
            experience_level="returning",
            distance_min_km=5,
            distance_max_km=25,
            break_frequency_minutes=30,
            interests=["parks", "waterways", "neighbourhood-history", "architecture", "birds"],
            group_size_preference="small",
            beginner_friendly=True,
            no_drop=True,
            route_familiarity="explore",
            accessibility_needs=[],
            avoid_steep_climbs=False,
            prefers_quiet_paths=True,
        )
    )
    await db.flush()
    return user


async def _consent(db: AsyncSession, user: User, consent_type: ConsentType, version: str = "2026-11-01"):
    record = ConsentRecord(
        user_id=user.id,
        consent_type=consent_type,
        consent_version=version,
        granted=True,
        granted_at=NOW,
        context={"seeded_demo": True},
    )
    db.add(record)
    await db.flush()
    return record


async def _source(
    db: AsyncSession,
    *,
    slug: str,
    name: str,
    publisher: str,
    url: str | None,
    dataset_id: str | None = None,
    license: str | None = None,
    attribution: str | None = None,
    description: str | None = None,
    limitations: str | None = None,
    is_official: bool = True,
) -> DataSource:
    return await get_or_create_source(
        db,
        slug=slug,
        name=name,
        publisher=publisher,
        dataset_id=dataset_id,
        source_url=url,
        license_name=license,
        attribution=attribution,
        description=description,
        update_frequency=None,
        is_official=is_official,
        limitations=limitations,
        metadata={"seeded": True},
    )


async def _source_by_slug(db: AsyncSession, slug: str) -> DataSource | None:
    return (await db.execute(select(DataSource).where(DataSource.slug == slug))).scalar_one_or_none()


async def _point_near_mapped_path(db: AsyncSession, lat: float, lng: float, radius_m: float = 25) -> bool:
    version = (
        await db.execute(
            select(CyclingPathVersion)
            .where(CyclingPathVersion.status == "active")
            .order_by(CyclingPathVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if version is None:
        return False
    # Use a geometry distance rather than a geography cast so the GiST index on
    # derived_geometry is used. The degree buffer is a close approximation at
    # Singapore's latitude and is sufficient for a sampled coverage estimate.
    radius_deg = radius_m / 111_320.0
    value = (
        await db.execute(
            text(
                """
                SELECT EXISTS (
                  SELECT 1 FROM cycling_path_segments
                  WHERE version_id = :version_id
                    AND is_operational = true
                    AND ST_DWithin(
                      derived_geometry,
                      ST_SetSRID(ST_MakePoint(:lng, :lat), 4326),
                      :radius
                    )
                )
                """
            ),
            {"version_id": str(version.id), "lng": lng, "lat": lat, "radius": radius_deg},
        )
    ).scalar_one()
    return bool(value)


async def _section_coverage(db: AsyncSession, coords: list[list[float]]) -> float:
    samples = sample_along_line(coords, 35.0)
    if not samples:
        return 0.0
    covered = 0
    for lat, lng, _distance in samples:
        if await _point_near_mapped_path(db, lat, lng):
            covered += 1
    return covered / len(samples)


async def _build_sections(
    db: AsyncSession, route: Route, authored: list[dict[str, Any]]
) -> tuple[list[RouteSection], float]:
    version = (
        await db.execute(
            select(CyclingPathVersion)
            .where(CyclingPathVersion.status == "active")
            .order_by(CyclingPathVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    sections: list[RouteSection] = []
    mapped_distance = 0.0
    total_distance = 0.0
    for index, section_def in enumerate(authored, start=1):
        coords = section_def["coords"]
        distance = line_length_m(coords)
        total_distance += distance
        coverage = await _section_coverage(db, coords)
        is_mapped = coverage >= 0.65
        if is_mapped:
            mapped_distance += distance
            section_kind = RouteSectionKind.mapped_cycling_path
            source_category = EvidenceCategory.official_mapped
            note = (
                f"{section_def.get('notes', '')} {round(coverage * 100)}% of sampled section points are within "
                "25 m of official mapped cycling geometry; mapped presence is not field verification."
            ).strip()
        else:
            try:
                section_kind = RouteSectionKind(section_def["kind"])
            except ValueError:
                section_kind = RouteSectionKind.road_link
            source_category = EvidenceCategory.product_estimate
            note = (
                f"{section_def.get('notes', '')} No mapped cycling-path coverage was established for this demo "
                "section; treat it as an unverified product estimate."
            ).strip()
        section = RouteSection(
            route_id=route.id,
            sequence=index,
            name=section_def["name"],
            section_kind=section_kind,
            source_category=source_category,
            evidence_status=EvidenceStatus.unverified,
            distance_m=round(distance, 1),
            source_version_id=version.id if version else None,
            unverified=True,
            notes=note,
            geom=wkt_line(coords),
        )
        db.add(section)
        sections.append(section)
    await db.flush()
    coverage_pct = round(mapped_distance / total_distance * 100, 1) if total_distance else 0.0
    return sections, coverage_pct


async def _finalize_route(
    db: AsyncSession,
    route: Route,
    *,
    user: User,
    sections: list[RouteSection],
    evidence_rows: list[RouteEvidence],
) -> None:
    distance = route.distance_m or 0
    coverage = (
        sum(section.distance_m or 0 for section in sections if section.section_kind == RouteSectionKind.mapped_cycling_path)
        / sum(section.distance_m or 0 for section in sections)
        * 100
        if sections
        else None
    )
    unverified = sum(1 for section in sections if section.unverified)
    route.evidence_summary = evidence_summary_narrative(
        mapped_coverage_pct=coverage,
        unverified_connector_count=unverified,
        lighting_available=False,
        lighting_note=None,
        elevation_available=False,
    )
    version = RouteVersion(
        route_id=route.id,
        version_number=1,
        geometry=route.geometry,
        distance_m=route.distance_m,
        evidence_hash=hashlib.sha256(
            "|".join(sorted(evidence.source_url or "" for evidence in evidence_rows)).encode()
        ).hexdigest(),
        summary={
            "demo_fixture": True,
            "mapped_cycling_path_coverage_pct": coverage,
            "unverified_sections": unverified,
        },
        created_by=user.id,
        published_at=NOW,
    )
    db.add(version)
    await db.flush()
    route.current_route_version_id = version.id
    route.geometry_hash = hashlib.sha256(
        ";".join(f"{c[0]:.6f},{c[1]:.6f}" for c in (to_geojson(route.geometry) or {}).get("coordinates", []))
        .encode()
    ).hexdigest()
    base_duration = estimate_duration_minutes(distance, None, pace="relaxed", elevation_available=False)
    route.estimated_duration_min_low = base_duration["duration_min_low"]
    route.estimated_duration_min_high = base_duration["duration_min_high"]


async def _new_route(
    db: AsyncSession,
    *,
    slug: str,
    title: str,
    kind: RouteKind,
    themes: list[str],
    summary: str,
    description: str,
    geometry: list[list[float]],
    authored_sections: list[dict[str, Any]],
    user: User,
    is_loop: bool,
) -> tuple[Route, list[RouteSection], float]:
    route = Route(
        slug=slug,
        title=title,
        kind=kind,
        themes=themes,
        summary=summary,
        description=description,
        status=RouteStatus.published,
        is_loop=is_loop,
        is_demo=True,
        data_status="demo_fixture",
        distance_m=round(line_length_m(geometry), 1),
        geometry=wkt_line(geometry),
        start_point=wkt_point(geometry[0][1], geometry[0][0]),
        end_point=wkt_point(geometry[-1][1], geometry[-1][0]),
        created_by=user.id,
        published_at=NOW,
        source_note=(
            "Demo fixture. Hand-curated geometry and editorial selection; not an official trail or field-verified route card."
        ),
    )
    db.add(route)
    await db.flush()
    sections, coverage = await _build_sections(db, route, authored_sections)
    return route, sections, coverage


# ---------------------------------------------------------------------------
# Media generation
# ---------------------------------------------------------------------------


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _illustration(title: str, subtitle: str, accent: tuple[int, int, int]) -> bytes:
    width, height = 1200, 800
    image = Image.new("RGB", (width, height), (247, 243, 233))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        blend = y / height
        colour = (
            int(247 * (1 - blend) + accent[0] * blend * 0.35),
            int(243 * (1 - blend) + accent[1] * blend * 0.35),
            int(233 * (1 - blend) + accent[2] * blend * 0.35),
        )
        draw.line([(0, y), (width, y)], fill=colour)
    draw.rounded_rectangle([(60, 60), (width - 60, height - 60)], radius=26, outline=(38, 48, 42), width=3)
    draw.ellipse([(width - 360, -140), (width + 120, 340)], fill=accent)
    draw.arc([(80, 400), (1060, 1000)], 205, 335, fill=(38, 48, 42), width=5)
    draw.arc([(140, 470), (1000, 950)], 205, 335, fill=(38, 48, 42), width=3)
    # A simple map-like path motif.
    points = [(140, 620), (320, 550), (470, 590), (620, 470), (800, 520), (960, 380)]
    draw.line(points, fill=accent, width=10, joint="curve")
    for x, y in points[1:-1]:
        draw.ellipse([(x - 8, y - 8), (x + 8, y + 8)], fill=(247, 243, 233), outline=accent, width=4)
    font_title = _font(56)
    font_sub = _font(28)
    font_small = _font(20)
    y = 120
    for line in _wrap(title, 24):
        draw.text((110, y), line, font=font_title, fill=(32, 38, 34))
        y += 66
    draw.text((110, y + 10), subtitle, font=font_sub, fill=(66, 76, 68))
    draw.text((110, height - 140), "RideScapes demo illustration · CC BY 4.0", font=font_small, fill=(70, 80, 72))
    draw.text(
        (110, height - 110),
        "Not a photograph of the site. Editorial illustration for demo content.",
        font=font_small,
        fill=(70, 80, 72),
    )
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _wrap(text: str, length: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        if len(current) + len(word) + 1 <= length:
            current = f"{current} {word}".strip()
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _synthesize_wav(text: str) -> bytes | None:
    path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
            path = handle.name
        subprocess.run(
            ["espeak-ng", "-v", "en", "-s", "148", "-p", "42", "-w", path, text],
            check=True,
            timeout=120,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return Path(path).read_bytes()
    except (OSError, subprocess.SubprocessError):
        logger.warning("tts_unavailable")
        return None
    finally:
        if path:
            try:
                Path(path).unlink(missing_ok=True)
            except Exception:
                pass


def _compact_wav(data: bytes, *, sample_rate: int = 8000) -> bytes:
    """Reduce synthetic narration size so expansion media fits on a small disk."""
    import audioop
    import wave

    with wave.open(io.BytesIO(data), "rb") as source:
        channels = source.getnchannels()
        width = source.getsampwidth()
        rate = source.getframerate()
        frames = source.readframes(source.getnframes())
    converted, _state = audioop.ratecv(frames, width, channels, rate, sample_rate, None)
    output = io.BytesIO()
    with wave.open(output, "wb") as target:
        target.setnchannels(channels)
        target.setsampwidth(width)
        target.setframerate(sample_rate)
        target.writeframes(converted)
    return output.getvalue()


async def _seed_heritage_media(
    db: AsyncSession,
    stops: list[HeritageStop],
    stories: list[HeritageStory],
    owner: User,
    *,
    subtitle: str = "Tiong Bahru heritage demo stop",
    filename_prefix: str = "heritage",
    compact_audio: bool = False,
) -> None:
    accents = [
        (176, 118, 62),
        (64, 112, 94),
        (148, 86, 70),
        (72, 92, 118),
        (128, 108, 54),
    ]
    for index, stop in enumerate(stops):
        image_bytes = _illustration(stop.title, subtitle, accents[index % len(accents)])
        image = await store_upload(
            db,
            user=owner,
            filename=f"{filename_prefix}-{index + 1}.png",
            mime_type="image/png",
            data=image_bytes,
            kind_hint="image",
            license_name="CC BY 4.0",
            attribution="RideScapes generated illustration.",
            alt_text=f"Illustrative card for {stop.title}; not a photograph of the site.",
            is_public=True,
            access_policy=MediaAccessPolicy.public,
        )
        stop.image_media_id = image.id
        short_audio_bytes = _synthesize_wav(stop.short_text)
        long_audio_bytes = _synthesize_wav(stop.long_text)
        if compact_audio and short_audio_bytes:
            short_audio_bytes = _compact_wav(short_audio_bytes)
        if compact_audio and long_audio_bytes:
            long_audio_bytes = _compact_wav(long_audio_bytes)
        if short_audio_bytes:
            short_audio = await store_upload(
                db,
                user=owner,
                filename=f"{filename_prefix}-{index + 1}-short.wav",
                mime_type="audio/wav",
                data=short_audio_bytes,
                kind_hint="audio",
                license_name="CC BY 4.0",
                attribution="Synthetic narration generated by RideScapes from the reviewed short transcript.",
                is_public=False,
                access_policy=MediaAccessPolicy.stop_unlocked,
            )
            stop.short_audio_media_id = short_audio.id
        if long_audio_bytes:
            long_audio = await store_upload(
                db,
                user=owner,
                filename=f"{filename_prefix}-{index + 1}-long.wav",
                mime_type="audio/wav",
                data=long_audio_bytes,
                kind_hint="audio",
                license_name="CC BY 4.0",
                attribution="Synthetic narration generated by RideScapes from the reviewed long transcript.",
                is_public=False,
                access_policy=MediaAccessPolicy.stop_unlocked,
            )
            stop.audio_media_id = long_audio.id
        if index < len(stories):
            stories[index].audio_media_id = stop.audio_media_id
            stories[index].short_audio_media_id = stop.short_audio_media_id
    await db.flush()


# ---------------------------------------------------------------------------
# Seed sections
# ---------------------------------------------------------------------------


async def seed_users(db: AsyncSession) -> dict[str, User]:
    password_hash = _password_hash()
    users = {
        "admin": await _user(
            db, email="admin@ridescapes.demo", name="Ada Admin", role=UserRole.admin,
            area="Singapore", bio="Demo platform administrator.", password_hash=password_hash, public=False,
        ),
        "editor": await _user(
            db, email="editor@ridescapes.demo", name="Ethan Editor", role=UserRole.content_editor,
            area="Tiong Bahru", bio="Demo heritage content editor.", password_hash=password_hash,
        ),
        "moderator": await _user(
            db, email="moderator@ridescapes.demo", name="Maya Moderator", role=UserRole.moderator,
            area="Bishan", bio="Demo community moderator.", password_hash=password_hash,
        ),
        "leader": await _user(
            db, email="aisha.leader@ridescapes.demo", name="Aisha Lim", role=UserRole.ride_leader,
            area="East Coast", bio="Demo ride leader. Beginner-friendly, no-drop rides.", password_hash=password_hash,
            public=True,
        ),
        "ben": await _user(
            db, email="ben.rider@ridescapes.demo", name="Ben Tan", role=UserRole.rider,
            area="Tiong Bahru", bio="Demo rider interested in neighbourhood history and birds.",
            password_hash=password_hash,
        ),
        "chloe": await _user(
            db, email="chloe.rider@ridescapes.demo", name="Chloe Ng", role=UserRole.rider,
            area="Marine Parade", bio="Demo photo rider and nature observer.", password_hash=password_hash,
            public=True,
        ),
        "dev": await _user(
            db, email="dev.rider@ridescapes.demo", name="Dev Kumar", role=UserRole.rider,
            area="Bedok", bio="Demo rider looking for beginner-friendly weekend rides.", password_hash=password_hash,
        ),
        "farah": await _user(
            db, email="farah.rider@ridescapes.demo", name="Farah Rahman", role=UserRole.rider,
            area="Kallang", bio="Demo rider interested in parks and social rides.", password_hash=password_hash,
        ),
        "hafiz": await _user(
            db, email="hafiz.rider@ridescapes.demo", name="Hafiz Osman", role=UserRole.rider,
            area="Woodlands", bio="Demo rider and community volunteer.", password_hash=password_hash,
        ),
    }
    for key in ("leader", "chloe"):
        await _consent(db, users[key], ConsentType.public_profile)
    for key in ("leader", "ben", "chloe", "dev", "farah"):
        await _consent(db, users[key], ConsentType.notifications)
    for key in ("leader", "ben", "chloe"):
        await _consent(db, users[key], ConsentType.observation_publication)
    for key in ("leader", "ben"):
        await _consent(db, users[key], ConsentType.social_location_sharing)
        await _consent(db, users[key], ConsentType.location_precise)
    await _consent(db, users["ben"], ConsentType.location_history_recording)
    dev_prefs = (
        await db.execute(select(RiderPreference).where(RiderPreference.user_id == users["dev"].id))
    ).scalar_one()
    dev_prefs.experience_level = "new"
    dev_prefs.distance_min_km = 8
    dev_prefs.distance_max_km = 22
    dev_prefs.interests = ["parks", "waterways", "beginner-friendly", "birds"]
    dev_prefs.group_size_preference = "small"
    dev_prefs.no_drop = True
    dev_prefs.beginner_friendly = True
    leader = users["leader"]
    db.add(
        RideLeader(
            user_id=leader.id,
            bio="Demo leader for relaxed, beginner-friendly rides. Ten years of city cycling; first-aid trained outside this demo.",
            experience_years=10,
            languages=["en", "zh"],
            is_active=True,
            verified_at=NOW,
            verification_notes="Demo verification record; not a real-world safety certification.",
            moderation_summary={"demo": True, "public_reports": 0},
        )
    )
    await db.flush()
    return users


async def seed_sources(db: AsyncSession) -> None:
    await _source(
        db, slug="ura_planning_layer", name="URA Master Plan cycling-network planning layer",
        publisher="Urban Redevelopment Authority", url="https://www.ura.gov.sg/Corporate/Planning/Master-Plan",
        license="Planning information terms", attribution="URA Master Plan planning layer.",
        description="Indicative planned cycling infrastructure. Not operational.",
        limitations="Planning information only; never use as a currently rideable route.", is_official=True,
    )
    await _source(
        db, slug="osm_supplementary", name="OpenStreetMap supplementary features",
        publisher="OpenStreetMap contributors", url="https://www.openstreetmap.org/",
        license="ODbL 1.0", attribution="© OpenStreetMap contributors, ODbL 1.0.",
        description="Basemap and supplementary street-lamp/viewpoint data.",
        limitations="Missing OSM tags are unknown, not negative. OSM and LTA lamp data are never merged.",
        is_official=False,
    )
    await _source(
        db, slug="onemap", name="OneMap geocoding and place search", publisher="Singapore Land Authority",
        url="https://www.onemap.gov.sg/developer", license="OneMap API terms",
        attribution="OneMap © Singapore Land Authority",
        description="Geocoding, reverse geocoding and place context.",
        limitations="API rate limits and terms apply. Results may be approximate or stale.",
    )
    await _source(
        db, slug="nea_weather", name="NEA 2-hour and 24-hour forecasts", publisher="Meteorological Service Singapore",
        url="https://data.gov.sg/", license="Singapore Open Data Licence (data.gov.sg)",
        attribution="Data: Meteorological Service Singapore / data.gov.sg",
        description="Optional weather-aware planning forecasts.",
        limitations="Area forecasts, not observations and not street-level predictions.",
    )
    await _source(
        db, slug="srtm30m_opentopodata", name="NASA SRTM 30 m DEM via OpenTopoData",
        publisher="NASA / OpenTopoData", url="https://www.opentopodata.org/",
        license="Public domain (SRTM) / provider terms",
        attribution="Elevation: NASA SRTM 30 m, sampled via OpenTopoData.",
        description="Approximate surface elevation for terrain planning.",
        limitations=(
            "DEM surface elevation, not bridge decks/underpasses. Approximately 30 m resolution. "
            "No interpolation across missing cells. Not a safety or accessibility assessment."
        ),
        is_official=False,
    )
    await _source(
        db, slug="nhb_roots", name="National Heritage Board Roots",
        publisher="National Heritage Board", url="https://www.roots.gov.sg/",
        license="NHB website terms; citations recorded per stop",
        attribution="Sources: National Heritage Board, Roots.",
        description="Heritage trail histories and landmark pages used for stop citations.",
        limitations="Demo editorial selection; each claim is tied to a specific stop source list.",
    )
    await _source(
        db, slug="ura_conservation", name="URA Tiong Bahru conservation document",
        publisher="Urban Redevelopment Authority",
        url="https://www.ura.gov.sg/services/download_file.aspx?f=%7B774DC121-3E1B-49FA-ACDE-DF6B82699971%7D",
        license="URA website terms", attribution="Urban Redevelopment Authority, Tiong Bahru Estate conservation document.",
        description="Conservation area architectural and historical context.",
        limitations="Conservation document; verify current status with URA.",
    )
    await _source(
        db, slug="nparks_guidance", name="NParks park etiquette, PCN and park features",
        publisher="National Parks Board", url="https://www.nparks.gov.sg/",
        license="NParks website terms", attribution="Guidance: National Parks Board.",
        description="Park rules, wildlife-viewing etiquette, PCN guidance and Bishan-Ang Mo Kio Park features.",
        limitations="Park rules and closures can change; check current notices before departure.",
    )
    await _source(
        db, slug="caas_drone_rules", name="CAAS unmanned aircraft rules",
        publisher="Civil Aviation Authority of Singapore",
        url="https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/",
        license="CAAS website terms", attribution="Drone guidance: Civil Aviation Authority of Singapore.",
        description="Drone no-fly zones and permit guidance for photography stops.",
        limitations="Check current CAAS maps, temporary restrictions and landowner permission; this demo is not legal advice.",
    )
    await _source(
        db, slug="lta_active_mobility_code", name="LTA Active Mobility Code of Conduct",
        publisher="Land Transport Authority",
        url="https://www.lta.gov.sg/content/dam/ltagov/getting_around/active_mobility/rules_public_education/rules_code_of_conduct/pdf/am_coc.pdf",
        license="LTA website terms", attribution="Guidance: Land Transport Authority Active Mobility Code of Conduct.",
        description="Public path user conduct, give-way duties and dismount rules.",
        limitations="Rules and signage can change; observe current signs and speed limits.",
    )


async def seed_ingestion(db: AsyncSession) -> None:
    fixtures = {
        "cycling": FIXTURES / "lta_cycling_paths_2026-07-14.geojson",
        "pcn": FIXTURES / "nparks_park_connector_loop_2026-10-29.geojson",
        "lamps": FIXTURES / "lta_lamp_posts_demo_clip_2026-10-06.geojson",
        "hdb": FIXTURES / "hdb_under_construction_2026-09-04.geojson",
        "uav": FIXTURES / "uav_zones_2026-11-27.geojson",
        **{
            definition.kind.value: FIXTURES / NPARKS_FIXTURE_FILES[definition.kind][0]
            for definition in NPARKS_DATASETS
        },
    }
    missing = [name for name, path in fixtures.items() if not path.exists()]
    if missing:
        logger.warning("fixtures_missing", missing=missing)
        return
    cycling = await ingest_cycling_paths(
        db, file_path=str(fixtures["cycling"]), version_label="LTA-2026-07-14"
    )
    logger.info("seeded_cycling_paths", created=cycling.records_created)
    pcn = await ingest_park_connectors(
        db, file_path=str(fixtures["pcn"]), version_label="NPARKS-2026-10-29"
    )
    logger.info("seeded_park_connectors", created=pcn.records_created)
    lamps = await ingest_lamp_posts(
        db, file_path=str(fixtures["lamps"]), version_label="LTA-LAMPS-2026-10-06-demo-clip"
    )
    logger.info("seeded_lamps", total=lamps.records_total)
    hdb = await ingest_hdb_under_construction(
        db, file_path=str(fixtures["hdb"]), version_label="HDB-2026-09-04"
    )
    logger.info("seeded_hdb_planned", total=hdb.records_total)
    uav = await ingest_uav_zones(
        db, file_path=str(fixtures["uav"]), version_label="UAV-2026-11-27"
    )
    logger.info("seeded_uav_zones", total=uav.records_total, created=uav.records_created)
    for definition in NPARKS_DATASETS:
        _filename, version_label = NPARKS_FIXTURE_FILES[definition.kind]
        nparks_summary = await ingest_nparks_dataset(
            db,
            definition.kind,
            file_path=str(fixtures[definition.kind.value]),
            version_label=version_label,
        )
        logger.info(
            "seeded_nparks_reference",
            dataset=definition.kind.value,
            created=nparks_summary.records_created,
            failed=nparks_summary.records_failed,
        )
    lamp_source = await _source_by_slug(db, "lta_lamp_post")
    if lamp_source is not None:
        lamp_source.metadata_json = {
            **(lamp_source.metadata_json or {}),
            "demo_fixture_clipped": True,
            "clip_note": "Demo fixture clipped to 250 m around demo routes; not a complete inventory.",
        }
        lamp_source.limitations = (
            (lamp_source.limitations or "")
            + " Demo fixture is clipped for size; absence from the clip is not evidence that no lamp exists."
        ).strip()


async def seed_map_layers(db: AsyncSession) -> None:
    cycling_source = await _source_by_slug(db, "lta_cycling_paths")
    pcn_source = await _source_by_slug(db, "nparks_park_connector_loop")
    lamp_source = await _source_by_slug(db, "lta_lamp_post")
    hdb_source = await _source_by_slug(db, "hdb_under_construction")
    ura_source = await _source_by_slug(db, "ura_planning_layer")
    uav_source = await _source_by_slug(db, "caas_uav_zone_layers")
    layers = [
        ("cycling_paths", "Official mapped cycling paths", DatasetLayerType.cycling_paths, EvidenceCategory.official_mapped, cycling_source, "#4E6F5B", 10),
        ("park_connectors", "NParks Park Connector Loop (indicative)", DatasetLayerType.park_connectors, EvidenceCategory.official_mapped, pcn_source, "#2F6F6A", 15),
        ("planned_paths", "HDB under-construction paths", DatasetLayerType.under_construction_paths, EvidenceCategory.planning_information, hdb_source, "#9C8B72", 20),
        ("planning_paths", "URA planning layer", DatasetLayerType.planning_paths, EvidenceCategory.planning_information, ura_source, "#B6A58B", 30),
        ("lamp_posts", "Mapped lamp assets", DatasetLayerType.lamp_posts, EvidenceCategory.official_mapped, lamp_source, "#C8A45A", 40),
        ("heritage_stops", "Heritage stops", DatasetLayerType.heritage_content, EvidenceCategory.manual_curation, None, "#A86A4A", 50),
        ("nature_stops", "Nature stops", DatasetLayerType.nature_content, EvidenceCategory.manual_curation, None, "#4C7A5D", 60),
        ("viewpoints", "Photography viewpoints", DatasetLayerType.viewpoints, EvidenceCategory.manual_curation, None, "#7A6A9A", 70),
        ("curated_routes", "Curated routes", DatasetLayerType.other, EvidenceCategory.manual_curation, None, "#3D5A6C", 80),
        ("public_reports", "Public verified reports", DatasetLayerType.other, EvidenceCategory.user_observation, None, "#B7743A", 90),
        ("nature_observations", "Moderated observations", DatasetLayerType.other, EvidenceCategory.user_observation, None, "#5C8A6A", 100),
        ("social_rides", "Social ride approximate areas", DatasetLayerType.other, EvidenceCategory.user_observation, None, "#A07850", 110),
        ("bicycle_parking", "Bicycle parking (evidence status shown)", DatasetLayerType.other, EvidenceCategory.manual_curation, None, "#6B7E89", 120),
        ("uav_flying_zones", "Unmanned-aircraft flying areas and restricted airspace", DatasetLayerType.uav_flying_zones, EvidenceCategory.official_mapped, uav_source, "#2F6F4E", 125),
    ]
    for definition in NPARKS_DATASETS:
        nparks_source = await _source_by_slug(db, definition.source_slug)
        layers.append(
            (
                definition.map_layer,
                definition.map_layer_name,
                DatasetLayerType.nparks_reference,
                EvidenceCategory.official_mapped,
                nparks_source,
                definition.colour,
                definition.display_order,
            )
        )
    for slug, name, layer_type, category, source, colour, order in layers:
        db.add(
            MapLayer(
                slug=slug,
                name=name,
                description="Evidence category and source attribution are shown in the map legend.",
                layer_type=layer_type,
                source_category=category,
                data_source_id=source.id if source else None,
                style={"colour": colour},
                layer_metadata={
                    "legend": True,
                    "limitations": "Mapped and estimated features are visually and textually distinguished.",
                },
                is_public=True,
                display_order=order,
            )
        )
    await db.flush()


async def seed_categories(db: AsyncSession) -> dict[str, Any]:
    categories = {}
    for definition in OBSERVATION_CATEGORIES:
        category = ObservationCategory(
            slug=definition["slug"],
            name=definition["name"],
            description=definition["description"],
            icon=definition.get("icon"),
            sensitivity_default=SensitivityLevel(definition["sensitivity_default"]),
            requires_review=True,
            seasonal_notes=definition.get("seasonal_notes"),
            is_active=True,
        )
        db.add(category)
        categories[definition["slug"]] = category
    report_categories = {}
    for definition in REPORT_CATEGORIES:
        category = ReportCategory(
            slug=definition["slug"],
            name=definition["name"],
            description=definition["description"],
            applies_to=definition["applies_to"],
            requires_verification=definition["requires_verification"],
            default_severity=definition["default_severity"],
            is_active=True,
        )
        db.add(category)
        report_categories[definition["slug"]] = category
    await db.flush()
    return {"observation": categories, "report": report_categories}


async def seed_heritage(db: AsyncSession, users: dict[str, User]) -> dict[str, Any]:
    editor = users["editor"]
    route, sections, coverage = await _new_route(
        db,
        slug=HERITAGE_ROUTE["slug"],
        title=HERITAGE_ROUTE["title"],
        kind=RouteKind.heritage,
        themes=HERITAGE_ROUTE["themes"],
        summary=HERITAGE_ROUTE["summary"],
        description=HERITAGE_ROUTE["description"],
        geometry=HERITAGE_ROUTE["geometry"],
        authored_sections=HERITAGE_ROUTE["sections"],
        user=editor,
        is_loop=True,
    )
    evidence_rows: list[RouteEvidence] = []
    for definition in HERITAGE_ROUTE["evidence"]:
        evidence = RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory(definition["category"]),
            evidence_status=EvidenceStatus(definition["status"]),
            title=definition["title"],
            description=definition.get("description"),
            source_url=definition.get("source_url"),
            confidence=definition.get("confidence"),
            limitations=definition.get("limitations"),
            observed_at=NOW,
            verified_at=NOW if definition["status"] == "verified" else None,
        )
        db.add(evidence)
        evidence_rows.append(evidence)
    source_pairs: list[dict[str, Any]] = []
    route_stops: list[RouteStop] = []
    stories: list[HeritageStory] = []
    heritage_stops: list[HeritageStop] = []
    for index, definition in enumerate(HERITAGE_STOPS, start=1):
        location = definition["location"]
        route_stop = RouteStop(
            route_id=route.id,
            sequence=index,
            stop_kind=RouteStopKind.heritage,
            title=definition["title"],
            description=definition["summary"],
            location=wkt_point(location[1], location[0]),
            ride_line_point=wkt_point(location[1], location[0]),
            safe_stop=False,
            stopping_guidance=(
                "Designated demo stop. Stop fully clear of the path, park the bicycle off the walking line, "
                "and confirm conditions on site. This stop is not field verified as a safe stopping place."
            ),
            access_notes=definition.get("accessibility_notes"),
            public_area_label="Tiong Bahru",
            is_public_location=True,
        )
        db.add(route_stop)
        await db.flush()
        route_stops.append(route_stop)
        story = HeritageStory(
            route_id=route.id,
            slug=definition["slug"],
            title=definition["title"],
            themes=definition["themes"],
            summary=definition["summary"],
            short_text=definition["short_text"],
            long_text=definition["long_text"],
            factual_content=definition["factual_content"],
            editorial_interpretation=definition.get("editorial_interpretation"),
            transcript=definition["long_text"],
            languages=definition["languages"],
            review_status=ReviewStatus.approved,
            reviewed_by=editor.id,
            published_at=NOW,
        )
        db.add(story)
        await db.flush()
        stories.append(story)
        heritage_stop = HeritageStop(
            route_id=route.id,
            route_stop_id=route_stop.id,
            story_id=story.id,
            sequence=index,
            title=definition["title"],
            short_text=definition["short_text"],
            long_text=definition["long_text"],
            transcript=definition["long_text"],
            languages=definition["languages"],
            opening_hours=definition.get("opening_hours", {}),
            admission_notes=definition.get("admission_notes"),
            accessibility_notes=definition.get("accessibility_notes"),
            bicycle_parking_notes=definition.get("bicycle_parking_notes"),
            review_status=ReviewStatus.approved,
            reviewed_by=editor.id,
            published_at=NOW,
        )
        db.add(heritage_stop)
        await db.flush()
        heritage_stops.append(heritage_stop)
        for source_def in definition["sources"]:
            db.add(
                HeritageStopSource(
                    stop_id=heritage_stop.id,
                    title=source_def["title"],
                    publisher=source_def["publisher"],
                    url=source_def["url"],
                    citation=source_def.get("citation"),
                    supports_claim=source_def.get("supports_claim"),
                    accessed_at=datetime.fromisoformat("2026-11-22T00:00:00+00:00"),
                    is_primary=source_def.get("is_primary", False),
                )
            )
            source_pairs.append(source_def)
    # Add one evidence row per distinct heritage source URL.
    seen_urls = set()
    for source_def in source_pairs:
        if source_def["url"] in seen_urls:
            continue
        seen_urls.add(source_def["url"])
        evidence = RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory.manual_curation,
            evidence_status=EvidenceStatus.verified,
            title=source_def["title"],
            description=f"Stop source: {source_def.get('supports_claim', '')}",
            source_url=source_def["url"],
            dataset_version=None,
            confidence="high",
            limitations="Source supports the cited historical statements; editorial selection is a demo fixture.",
            observed_at=NOW,
            verified_at=NOW,
        )
        db.add(evidence)
        evidence_rows.append(evidence)
    if coverage > 0:
        lta_source = await _source_by_slug(db, "lta_cycling_paths")
        version = (
            await db.execute(
                select(CyclingPathVersion)
                .where(CyclingPathVersion.status == "active")
                .order_by(CyclingPathVersion.ingested_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        evidence = RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory.official_mapped,
            evidence_status=EvidenceStatus.unverified,
            title="LTA Cycling Path Network coverage check",
            description=f"{coverage:.0f}% of the route follows geometry within 25 m of mapped cycling paths.",
            source_url="https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view",
            data_source_id=lta_source.id if lta_source else None,
            dataset_version=version.version_label if version else None,
            confidence="medium",
            observed_at=NOW,
            limitations="Mapped presence is not field verification of continuity, access or condition.",
        )
        db.add(evidence)
        evidence_rows.append(evidence)
    await db.flush()
    await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
    return {
        "route": route,
        "stops": heritage_stops,
        "route_stops": route_stops,
        "stories": stories,
        "sections": sections,
        "coverage": coverage,
    }


async def seed_nature(db: AsyncSession, users: dict[str, User], categories: dict[str, Any]) -> dict[str, Any]:
    editor = users["editor"]
    route, sections, coverage = await _new_route(
        db,
        slug=NATURE_ROUTE["slug"],
        title=NATURE_ROUTE["title"],
        kind=RouteKind.nature,
        themes=NATURE_ROUTE["themes"],
        summary=NATURE_ROUTE["summary"],
        description=NATURE_ROUTE["description"],
        geometry=NATURE_ROUTE["geometry"],
        authored_sections=NATURE_ROUTE["sections"],
        user=editor,
        is_loop=True,
    )
    evidence_rows = []
    for definition in NATURE_ROUTE["evidence"]:
        evidence = RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory(definition["category"]),
            evidence_status=EvidenceStatus(definition["status"]),
            title=definition["title"],
            description=definition.get("description"),
            source_url=definition.get("source_url"),
            confidence=definition.get("confidence"),
            limitations=definition.get("limitations"),
            observed_at=NOW,
            verified_at=NOW if definition["status"] == "verified" else None,
        )
        db.add(evidence)
        evidence_rows.append(evidence)
    for guidance in NATURE_GUIDANCE:
        db.add(
            NatureGuidance(
                route_id=None,
                slug=guidance["slug"],
                title=guidance["title"],
                body=guidance["body"],
                category=guidance["category"],
                source_url=guidance["source_url"],
                publisher=guidance["publisher"],
                review_status=ReviewStatus.approved,
                reviewed_at=NOW,
            )
        )
    route_stops = []
    nature_stops = []
    for definition in NATURE_STOPS:
        location = definition["location"]
        route_stop = RouteStop(
            route_id=route.id,
            sequence=definition["sequence"],
            stop_kind=RouteStopKind.nature,
            title=definition["name"],
            description=definition["observation_prompt"],
            location=wkt_point(location[1], location[0]),
            ride_line_point=wkt_point(location[1], location[0]),
            safe_stop=False,
            stopping_guidance=(
                "Navigation pauses here. Stop fully clear of the path, park the bicycle off the path, "
                "and confirm the stopping place on site. This demo stop is not field verified."
            ),
            access_notes=definition.get("conservation_notes"),
            public_area_label=definition.get("public_area_label"),
            is_public_location=True,
        )
        db.add(route_stop)
        await db.flush()
        route_stops.append(route_stop)
        nature_stop = NatureStop(
            route_id=route.id,
            route_stop_id=route_stop.id,
            sequence=definition["sequence"],
            name=definition["name"],
            habitat=definition.get("habitat"),
            observation_prompt=definition["observation_prompt"],
            seasonal_notes=definition.get("seasonal_notes"),
            conservation_notes=definition.get("conservation_notes"),
            sensitivity=SensitivityLevel(definition.get("sensitivity", "public")),
            public_location=definition.get("public_location", True),
            public_area_label=definition.get("public_area_label"),
            source_url=definition.get("source_url"),
        )
        db.add(nature_stop)
        nature_stops.append(nature_stop)
    await db.flush()
    await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
    # Observations
    chloe = users["chloe"]
    ben = users["ben"]
    moderator = users["moderator"]
    chloe_consent = (
        await db.execute(
            select(ConsentRecord).where(
                ConsentRecord.user_id == chloe.id,
                ConsentRecord.consent_type == ConsentType.observation_publication,
                ConsentRecord.revoked_at.is_(None),
            )
        )
    ).scalars().first()
    ben_consent = (
        await db.execute(
            select(ConsentRecord).where(
                ConsentRecord.user_id == ben.id,
                ConsentRecord.consent_type == ConsentType.observation_publication,
                ConsentRecord.revoked_at.is_(None),
            )
        )
    ).scalars().first()
    observations = []
    approved_payloads = [
        {
            "category": "birds",
            "note": "Two brahminy kites circling above the river corridor, watched from the path. I kept my distance and did not approach any nest or roost.",
            "lat": 1.3605, "lng": 103.8480, "days_ago": 7,
        },
        {
            "category": "dragonflies",
            "note": "Several dragonflies patrolling the pond edge in warm, still weather. Recorded behaviour from the path without approaching the water.",
            "lat": 1.3596, "lng": 103.8498, "days_ago": 4,
        },
    ]
    for payload in approved_payloads:
        category = categories["observation"][payload["category"]]
        approx_lat, approx_lng = snap_coordinate(payload["lat"], payload["lng"], 100)
        observation = NatureObservation(
            user_id=chloe.id,
            category_id=category.id,
            route_id=route.id,
            nature_stop_id=nature_stops[0].id,
            observed_at=NOW - timedelta(days=payload["days_ago"]),
            location=wkt_point(payload["lat"], payload["lng"]),
            approximate_location=wkt_point(approx_lat, approx_lng),
            public_area_label="Bishan-Ang Mo Kio Park",
            note=payload["note"],
            review_status=ObservationReviewStatus.approved,
            sensitivity=category.sensitivity_default,
            public_precision_m=100,
            consent_record_id=chloe_consent.id if chloe_consent else None,
            data_use_acknowledged=True,
            is_public=True,
            moderated_by=moderator.id,
            moderated_at=NOW - timedelta(days=payload["days_ago"] - 1),
            moderation_note="Approved demo observation; no sensitive location exposed.",
        )
        db.add(observation)
        await db.flush()
        observations.append(observation)
        db.add(
            ModerationAction(
                moderator_id=moderator.id,
                target_type="nature_observation",
                target_id=observation.id,
                action=ModerationActionKind.approve,
                reason="Approved demo observation with approximate location and no sensitive wildlife coordinates.",
                previous_state={"review_status": "pending_review", "is_public": False},
                new_state={"review_status": "approved", "is_public": True},
            )
        )
    pending = NatureObservation(
        user_id=ben.id,
        category_id=categories["observation"]["waterways"].id,
        route_id=route.id,
        nature_stop_id=nature_stops[2].id,
        observed_at=NOW - timedelta(days=1),
        location=wkt_point(1.3599, 103.8497),
        approximate_location=wkt_point(*snap_coordinate(1.3599, 103.8497, 100)),
        public_area_label="Bishan-Ang Mo Kio Park",
        note="Water level looked higher after rain. I recorded this from the path and stayed away from the bank. Demo item awaiting moderation.",
        review_status=ObservationReviewStatus.pending_review,
        sensitivity=SensitivityLevel.public,
        public_precision_m=100,
        consent_record_id=ben_consent.id if ben_consent else None,
        data_use_acknowledged=True,
        is_public=False,
    )
    db.add(pending)
    sensitive_category = categories["observation"]["nesting-or-protected-species"]
    sensitive = NatureObservation(
        user_id=chloe.id,
        category_id=sensitive_category.id,
        route_id=route.id,
        observed_at=NOW - timedelta(days=2),
        location=wkt_point(1.3615, 103.8432),
        approximate_location=wkt_point(*snap_coordinate(1.3615, 103.8432, 500)),
        public_area_label="Central catchment area (approximate only)",
        note="Private sensitive observation. Exact location withheld from every public response.",
        review_status=ObservationReviewStatus.not_reviewed,
        sensitivity=SensitivityLevel.restricted,
        public_precision_m=500,
        consent_record_id=chloe_consent.id if chloe_consent else None,
        data_use_acknowledged=True,
        is_public=False,
    )
    db.add(sensitive)
    await db.flush()
    return {
        "route": route,
        "route_stops": route_stops,
        "nature_stops": nature_stops,
        "sections": sections,
        "coverage": coverage,
        "observations": observations,
    }


async def seed_photo(db: AsyncSession, users: dict[str, User]) -> dict[str, Any]:
    editor = users["editor"]
    viewpoints = []
    for definition in VIEWPOINTS:
        location = definition["location"]
        ride_point = definition["ride_line_point"]
        viewpoint = Viewpoint(
            slug=definition["slug"],
            name=definition["name"],
            description=definition["description"],
            themes=definition["themes"],
            subject_tags=definition["subject_tags"],
            location=wkt_point(location[1], location[0]),
            ride_line_point=wkt_point(ride_point[1], ride_point[0]),
            access_hours=definition.get("access_hours", {}),
            entrance_notes=definition.get("entrance_notes"),
            photography_permissions=definition.get("photography_permissions"),
            drone_notes=definition.get("drone_notes"),
            tripod_notes=definition.get("tripod_notes"),
            private_property_notes=definition.get("private_property_notes"),
            safety_notes=definition.get("safety_notes"),
            best_light_notes=definition.get("best_light_notes"),
            status=ViewpointStatus.published,
            source_url=definition.get("source_url"),
            source_attribution=definition.get("source_attribution"),
            verified_at=None,
            evidence_status="not_reviewed",
        )
        db.add(viewpoint)
        viewpoints.append(viewpoint)
    await db.flush()
    route, sections, coverage = await _new_route(
        db,
        slug=PHOTO_ROUTE["slug"],
        title=PHOTO_ROUTE["title"],
        kind=RouteKind.photo,
        themes=PHOTO_ROUTE["themes"],
        summary=PHOTO_ROUTE["summary"],
        description=PHOTO_ROUTE["description"],
        geometry=PHOTO_ROUTE["geometry"],
        authored_sections=PHOTO_ROUTE["sections"],
        user=editor,
        is_loop=True,
    )
    route_stops = []
    for index, viewpoint in enumerate(viewpoints, start=1):
        route_stop = RouteStop(
            route_id=route.id,
            sequence=index,
            stop_kind=RouteStopKind.viewpoint,
            title=viewpoint.name,
            description=viewpoint.description,
            location=viewpoint.location,
            ride_line_point=viewpoint.ride_line_point,
            safe_stop=False,
            stopping_guidance=(
                "Stop first. Do not block the path or cycle lane. Park the bicycle fully off the path. "
                "Do not trespass. Check current access and event restrictions."
            ),
            access_notes=viewpoint.entrance_notes,
            photo_permission_notes=viewpoint.photography_permissions,
            public_area_label=None,
            is_public_location=True,
        )
        db.add(route_stop)
        await db.flush()
        route_stops.append(route_stop)
    evidence_rows = []
    for definition in PHOTO_ROUTE["evidence"]:
        evidence = RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory(definition["category"]),
            evidence_status=EvidenceStatus(definition["status"]),
            title=definition["title"],
            description=definition.get("description"),
            source_url=definition.get("source_url"),
            confidence=definition.get("confidence"),
            limitations=definition.get("limitations"),
            observed_at=NOW,
            verified_at=NOW if definition["status"] == "verified" else None,
        )
        db.add(evidence)
        evidence_rows.append(evidence)
    await db.flush()
    await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
    chloe = users["chloe"]
    itinerary = await create_itinerary(
        db,
        chloe,
        title="Marina Bay blue-hour photo loop",
        theme="skyline",
        subject="Architecture and water in changing evening light",
        itinerary_date=TODAY + timedelta(days=14),
        start_time=time(6, 30),
        direction="forward",
        stop_count=len(viewpoints),
        route_id=str(route.id),
        viewpoint_ids=[str(viewpoint.id) for viewpoint in viewpoints],
        dwell_minutes=20,
        is_private=True,
    )
    return {
        "route": route,
        "viewpoints": viewpoints,
        "route_stops": route_stops,
        "sections": sections,
        "coverage": coverage,
        "itinerary": itinerary,
    }


async def seed_social(db: AsyncSession, users: dict[str, User]) -> dict[str, Any]:
    editor = users["editor"]
    leader = users["leader"]
    route, sections, coverage = await _new_route(
        db,
        slug=SOCIAL_ROUTE["slug"],
        title=SOCIAL_ROUTE["title"],
        kind=RouteKind.social,
        themes=SOCIAL_ROUTE["themes"],
        summary=SOCIAL_ROUTE["summary"],
        description=SOCIAL_ROUTE["description"],
        geometry=SOCIAL_ROUTE["geometry"],
        authored_sections=SOCIAL_ROUTE["sections"],
        user=editor,
        is_loop=True,
    )
    evidence_rows = []
    for definition in SOCIAL_ROUTE["evidence"]:
        evidence = RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory(definition["category"]),
            evidence_status=EvidenceStatus(definition["status"]),
            title=definition["title"],
            description=definition.get("description"),
            source_url=definition.get("source_url"),
            confidence=definition.get("confidence"),
            limitations=definition.get("limitations"),
            observed_at=NOW,
            verified_at=NOW if definition["status"] == "verified" else None,
        )
        db.add(evidence)
        evidence_rows.append(evidence)
    stops = [
        ("East Coast Park Area C start", RouteStopKind.start, [103.9078, 1.2993], "Regroup at the start before rolling out. Do not block the path or kiosk."),
        ("Midway shade regroup", RouteStopKind.regroup, [103.9270, 1.3040], "Regroup clear of the path. Count riders before continuing."),
        ("Far turnaround", RouteStopKind.rest, [103.9460, 1.3100], "Turn around together. Keep clear of other park users."),
        ("Return to Area C", RouteStopKind.end, [103.9078, 1.2993], "Finish together and move off the path before chatting."),
    ]
    for index, (title, kind, coords, guidance) in enumerate(stops, start=1):
        db.add(
            RouteStop(
                route_id=route.id,
                sequence=index,
                stop_kind=kind,
                title=title,
                description=f"Demo regroup point for the East Coast Park no-drop loop: {title}.",
                location=wkt_point(coords[1], coords[0]),
                ride_line_point=wkt_point(coords[1], coords[0]),
                safe_stop=False,
                stopping_guidance=guidance,
                public_area_label="East Coast Park",
                is_public_location=True,
            )
        )
    await db.flush()
    await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
    start_at = datetime.combine(TODAY + timedelta(days=14), time(7, 30), tzinfo=SGT)
    end_at = start_at + timedelta(hours=3)
    meet_lat, meet_lng = snap_coordinate(SOCIAL_RIDE["meet_area_lat"], SOCIAL_RIDE["meet_area_lng"], 500)
    ride = SocialRide(
        host_id=leader.id,
        leader_id=leader.id,
        route_id=route.id,
        title=SOCIAL_RIDE["title"],
        description=SOCIAL_RIDE["description"],
        theme=SOCIAL_RIDE["theme"],
        meet_area_label=SOCIAL_RIDE["meet_area_label"],
        meet_area=wkt_point(meet_lat, meet_lng),
        exact_meeting_point=wkt_point(SOCIAL_RIDE["exact_meeting_lat"], SOCIAL_RIDE["exact_meeting_lng"]),
        exact_meeting_notes=SOCIAL_RIDE["exact_meeting_notes"],
        start_time=start_at,
        end_time=end_at,
        pace_preference="conversational",
        experience_level="new",
        distance_km=18,
        break_frequency_minutes=30,
        group_size_max=8,
        beginner_friendly=True,
        no_drop=True,
        route_familiarity_required=False,
        accessibility_notes=SOCIAL_RIDE["accessibility_notes"],
        expectations=SOCIAL_RIDE["expectations"],
        fallback_route_notes=SOCIAL_RIDE["fallback_route_notes"],
        regroup_points=SOCIAL_RIDE["regroup_points"],
        visibility="public_approximate",
        status=SocialRideStatus.published,
        chat_enabled=True,
        approved_at=NOW,
    )
    db.add(ride)
    await db.flush()
    participants = [
        (leader, ParticipantRole.leader, ParticipantStatus.approved),
        (users["ben"], ParticipantRole.participant, ParticipantStatus.approved),
        (users["chloe"], ParticipantRole.participant, ParticipantStatus.approved),
        (users["farah"], ParticipantRole.participant, ParticipantStatus.requested),
    ]
    for member, role, status in participants:
        db.add(
            RideParticipant(
                ride_id=ride.id,
                user_id=member.id,
                role=role,
                status=status,
                joined_at=NOW if status == ParticipantStatus.approved and member.id != leader.id else None,
                approved_by=leader.id if status == ParticipantStatus.approved else None,
                approved_at=NOW if status == ParticipantStatus.approved and member.id != leader.id else None,
            )
        )
    from app.models.social import LeaderChecklist

    db.add(
        LeaderChecklist(
            ride_id=ride.id,
            leader_id=leader.id,
            route_reviewed=True,
            participant_briefing=False,
            fallback_route=True,
            regroup_points=True,
            emergency_contact_policy=True,
            contact_consent_collected=False,
            emergency_contact_note="Demo checklist. Collect emergency contacts only with consent before the ride.",
        )
    )
    messages = [
        (leader, "Welcome to the demo ride. Please read the route card and expectations before requesting a place. We regroup at three points and will not leave anyone behind."),
        (users["ben"], "Thanks Aisha. I will bring a spare tube and water. Is the start point accessible by public transport?"),
        (leader, "Yes, check the public transport route yourself before the day; the exact meeting point is visible once your place is approved."),
    ]
    for sender, body in messages:
        db.add(SocialRideMessage(ride_id=ride.id, sender_id=sender.id, body=body))
    ben_consent = (
        await db.execute(
            select(ConsentRecord).where(
                ConsentRecord.user_id == users["ben"].id,
                ConsentRecord.consent_type == ConsentType.social_location_sharing,
                ConsentRecord.revoked_at.is_(None),
            )
        )
    ).scalars().first()
    if ben_consent is not None:
        share_lat, share_lng = snap_coordinate(1.3000, 103.9150, 500)
        db.add(
            RideLocationShare(
                ride_id=ride.id,
                user_id=users["ben"].id,
                consent_record_id=ben_consent.id,
                sharing_enabled=True,
                approximate_location=wkt_point(share_lat, share_lng),
                precise_location=None,
                expires_at=NOW + timedelta(hours=6),
                last_updated_at=NOW,
            )
        )
    db.add(
        RideReport(
            ride_id=ride.id,
            reporter_id=users["dev"].id,
            reason_category="unsafe_conduct",
            details=(
                "Demo moderation item: the ride listing text previously described the route as fully safe for all "
                "children. The text has been revised; please review the current expectations."
            ),
            status="submitted",
        )
    )
    await db.flush()
    return {"ride": ride, "route": route, "sections": sections, "coverage": coverage}


async def seed_parking_and_amenities(db: AsyncSession, heritage: dict, nature: dict, social: dict) -> None:
    parking_defs = [
        ("Tiong Bahru Market area bicycle parking (demo)", [103.8323, 1.2847], "Racks near the market edge; not field verified."),
        ("Bishan-Ang Mo Kio Park bicycle parking (demo)", [103.8475, 1.3610], "Park bicycle parking; check on site. Demo marker."),
        ("East Coast Park Area C bicycle parking (demo)", [103.9079, 1.2994], "Park kiosk racks; not field verified. Demo marker."),
    ]
    created = []
    for name, coords, notes in parking_defs:
        parking = BikeParking(
            name=name,
            location=wkt_point(coords[1], coords[0]),
            capacity=None,
            parking_type="racks",
            covered=None,
            secure=None,
            lighting_note=None,
            source_category=EvidenceCategory.manual_curation,
            evidence_status=EvidenceStatus.not_reviewed,
            notes=f"Demo marker; not field verified. {notes}",
        )
        db.add(parking)
        created.append(parking)
    await db.flush()
    if heritage["route_stops"]:
        heritage["route_stops"][0].bicycle_parking_id = created[0].id
    if nature["route_stops"]:
        nature["route_stops"][0].bicycle_parking_id = created[1].id
    return None


async def seed_reports(db: AsyncSession, users: dict[str, User], categories: dict[str, Any], heritage: dict) -> None:
    sections = heritage["sections"]
    if not sections:
        return
    section = sections[0]
    coords = to_geojson(section.geom) or {}
    location = coords.get("coordinates", [[103.832, 1.284]])
    mid = location[len(location) // 2] if location else [103.832, 1.284]
    lat, lng = mid[1], mid[0]
    public_lat, public_lng = snap_coordinate(lat, lng, 100)
    resolved = Report(
        reporter_id=users["ben"].id,
        category_id=categories["report"]["obstruction"].id,
        target_type="route_section",
        target_id=section.id,
        route_id=heritage["route"].id,
        route_section_id=section.id,
        description="A fallen branch partly blocked the shared path near the market. It was cleared by the time of inspection.",
        observed_at=NOW - timedelta(days=3),
        location=wkt_point(lat, lng),
        public_location=wkt_point(public_lat, public_lng),
        status="resolved",
        severity=3,
        is_public=True,
        verification_status="verified",
        resolution_note="Demo moderator verified the obstruction was cleared; public location reduced to an approximate point.",
        resolved_by=users["moderator"].id,
        resolved_at=NOW - timedelta(days=2),
    )
    db.add(resolved)
    await db.flush()
    for from_status, to_status, note in [
        (None, "submitted", "Report submitted"),
        ("submitted", "triaged", "Moderator triaged"),
        ("triaged", "verified", "Obstruction confirmed"),
        ("verified", "resolved", "Astro branch cleared; location rounded"),
    ]:
        db.add(
            ReportStatusHistory(
                report_id=resolved.id,
                from_status=from_status,
                to_status=to_status,
                changed_by=users["moderator"].id,
                note=note,
            )
        )
    version = (
        await db.execute(
            select(CyclingPathVersion)
            .where(CyclingPathVersion.status == "active")
            .order_by(CyclingPathVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    segment_id = None
    if version is not None:
        segment_id = (
            await db.execute(
                text(
                    """
                    SELECT id FROM cycling_path_segments
                    WHERE version_id = :version_id
                    ORDER BY derived_geometry <-> ST_SetSRID(ST_MakePoint(103.8322, 1.2848), 4326)
                    LIMIT 1
                    """
                ),
                {"version_id": str(version.id)},
            )
        ).scalar_one_or_none()
    if segment_id is not None:
        pending = Report(
            reporter_id=users["chloe"].id,
            category_id=categories["report"]["surface_damage"].id,
            target_type="cycling_path_segment",
            target_id=segment_id,
            cycling_path_segment_id=segment_id,
            description="Loose gravel along the path edge after rain. Demo pending report; not yet verified.",
            observed_at=NOW - timedelta(hours=8),
            status="submitted",
            severity=2,
            is_public=False,
            verification_status="not_reviewed",
        )
        db.add(pending)
        await db.flush()
        db.add(
            ReportStatusHistory(
                report_id=pending.id,
                from_status=None,
                to_status="submitted",
                changed_by=users["chloe"].id,
                note="Demo pending report awaiting triage.",
            )
        )


async def seed_elevations(db: AsyncSession, routes: list[Route]) -> None:
    for route in routes:
        try:
            result = await profile_for_route(db, route, spacing_m=50, persist=True)
        except Exception as exc:
            logger.warning("seed_elevation_failed", route_id=str(route.id), error=str(exc))
            continue
        if result.get("available"):
            route.ascent_m = result.get("ascent_m")
            route.descent_m = result.get("descent_m")
            duration = estimate_duration_minutes(
                route.distance_m or 0,
                result.get("ascent_m"),
                pace="relaxed" if route.kind == RouteKind.heritage else "conversational",
                elevation_available=True,
            )
            route.estimated_duration_min_low = duration["duration_min_low"]
            route.estimated_duration_min_high = duration["duration_min_high"]
            route.evidence_summary = (route.evidence_summary or "") + (
                " Elevation profile is DEM-derived surface elevation, not bridge-deck or underpass elevation."
            )
        else:
            logger.info("seed_elevation_unavailable", route_id=str(route.id), reason=result.get("reason"))
    await db.flush()


async def seed(db: AsyncSession, *, skip_datasets: bool = False, skip_media: bool = False) -> dict[str, Any]:
    users = await seed_users(db)
    await seed_sources(db)
    if not skip_datasets:
        await seed_ingestion(db)
    await seed_map_layers(db)
    categories = await seed_categories(db)
    heritage = await seed_heritage(db, users)
    if not skip_media:
        await _seed_heritage_media(
            db, heritage["stops"], heritage["stories"], users["editor"]
        )
    # Local import keeps the expansion module's import of this module from forming a cycle.
    from app.seeds.heritage_expansion import seed_heritage_expansion

    heritage_expansion = await seed_heritage_expansion(
        db, editor=users["editor"], skip_media=skip_media
    )
    nature = await seed_nature(db, users, categories)
    photo = await seed_photo(db, users)
    social = await seed_social(db, users)
    uav_access: dict[str, Any] = {"created": [], "skipped_existing": [], "unmatched": []}
    if not skip_datasets:
        from app.seeds.uav_flying import seed_uav_access_routes

        uav_access = await seed_uav_access_routes(db, editor=users["editor"])
    await seed_parking_and_amenities(db, heritage, nature, social)
    await seed_reports(db, users, categories, heritage)
    await seed_elevations(
        db,
        [
            heritage["route"],
            *heritage_expansion["routes"],
            nature["route"],
            photo["route"],
            social["route"],
        ],
    )
    await db.flush()
    # Matching is generated for the demo rider so the matchmaker has a visible result.
    await refresh_matches(db, users["dev"])
    await db.commit()
    return {
        "users": len(users),
        "heritage_route": str(heritage["route"].id),
        "heritage_routes_total": 1 + len(heritage_expansion["routes"]),
        "nature_route": str(nature["route"].id),
        "photo_route": str(photo["route"].id),
        "photo_itinerary": str(photo["itinerary"].id),
        "social_ride": str(social["ride"].id),
        "uav_access_routes": uav_access,
        "demo_password": DEMO_PASSWORD,
    }


async def main_async(args: argparse.Namespace) -> None:
    configure_logging()
    if settings.is_production:
        raise SystemExit("Refusing to seed a production environment. Set RS_ENVIRONMENT=development.")
    async with AsyncSessionLocal() as db:
        user_count = (await db.execute(select(func.count(User.id)))).scalar_one()
        if user_count and not args.reset:
            raise SystemExit(
                "Database is not empty. Re-run with --reset to replace demo data. "
                "This guard prevents duplicate demo fixtures."
            )
        if args.reset:
            await truncate_all(db)
            if not args.skip_media:
                import shutil

                shutil.rmtree(settings.media_path, ignore_errors=True)
        try:
            result = await seed(
                db, skip_datasets=args.skip_datasets, skip_media=args.skip_media
            )
        except Exception:
            await db.rollback()
            raise
    print(json.dumps(result, indent=2, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed RideScapes demo data (development only)")
    parser.add_argument("--reset", action="store_true", help="Truncate all application tables first")
    parser.add_argument("--skip-datasets", action="store_true", help="Do not import path/lamp fixtures")
    parser.add_argument("--skip-media", action="store_true", help="Do not generate demo images/audio")
    args = parser.parse_args()

    async def _run() -> None:
        try:
            await main_async(args)
        finally:
            await engine.dispose()

    asyncio.run(_run())


if __name__ == "__main__":
    main()
