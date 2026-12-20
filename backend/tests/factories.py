"""Seeded test data builders for the RideScapes test suite."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from geoalchemy2.elements import WKTElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.enums import (
    ConsentType,
    DatasetLayerType,
    EvidenceCategory,
    EvidenceStatus,
    MediaAccessPolicy,
    MediaKind,
    MediaScanStatus,
    ParticipantRole,
    ParticipantStatus,
    ReportStatus,
    ReportTargetType,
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
from app.models.experience import (
    HeritageStop,
    HeritageStopSource,
    NatureStop,
    ObservationCategory,
    Viewpoint,
)
from app.models.media import MediaAsset
from app.models.moderation import Report, ReportCategory
from app.models.network import (
    CyclingPathSegment,
    CyclingPathVersion,
    DataSource,
    LampPost,
    PlannedPath,
)
from app.models.route import Route, RouteEvidence, RouteSection, RouteStop
from app.models.social import RideLeader, RideParticipant, SocialRide
from app.models.user import Profile, RiderPreference, User
from app.services.consents import set_consent
from app.services.geo import line_length_m

PASSWORD = "RideSafe!2026"


def point(lng: float, lat: float) -> WKTElement:
    return WKTElement(f"POINT({lng} {lat})", srid=4326)


def line(coords: list[list[float]]) -> WKTElement:
    return WKTElement(
        "LINESTRING(" + ", ".join(f"{lng} {lat}" for lng, lat in coords) + ")",
        srid=4326,
    )


async def create_user(
    db: AsyncSession,
    email: str,
    *,
    role: UserRole = UserRole.rider,
    display_name: str | None = None,
    password: str = PASSWORD,
) -> User:
    user = User(
        email=email.lower(),
        password_hash=hash_password(password),
        display_name=display_name or email.split("@")[0].replace(".", " ").title(),
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    db.add(Profile(user_id=user.id, public_profile=False, languages=["en"]))
    db.add(RiderPreference(user_id=user.id))
    await db.commit()
    return user


async def grant_consent(
    db: AsyncSession, user: User, consent_type: ConsentType, *, granted: bool = True
) -> None:
    await set_consent(
        db,
        user,
        consent_type,
        granted=granted,
        consent_version="2026-11-01",
        context={"test": True},
    )
    await db.commit()


async def make_route(
    db: AsyncSession,
    *,
    kind: RouteKind,
    title: str = "Test route",
    slug: str | None = None,
    coords: list[list[float]] | None = None,
    status: RouteStatus = RouteStatus.published,
    evidence: bool = True,
    sections: bool = True,
) -> Route:
    coords = coords or [[103.8270, 1.2840], [103.8290, 1.2845], [103.8310, 1.2850]]
    distance = line_length_m(coords)
    route = Route(
        slug=slug or f"test-{uuid.uuid4().hex[:10]}",
        title=title,
        kind=kind,
        themes=["test"],
        summary="A sourced test route for automated verification.",
        description="Test-only route fixture. It makes no safety claim.",
        status=status,
        is_loop=False,
        is_demo=True,
        distance_m=round(distance, 1),
        estimated_duration_min_low=8,
        estimated_duration_min_high=15,
        geometry=line(coords),
        start_point=point(*coords[0]),
        end_point=point(*coords[-1]),
        route_version_id=uuid.uuid4(),
        current_version_number=1,
        evidence_summary="Test evidence summary. Mapped geometry is not a safety assessment.",
        source_note="Synthetic test fixture.",
        data_status="demo_fixture",
        published_at=datetime.now(UTC) if status == RouteStatus.published else None,
    )
    db.add(route)
    await db.flush()
    if sections:
        db.add(
            RouteSection(
                route_id=route.id,
                sequence=1,
                name="Mapped path section",
                section_kind=RouteSectionKind.mapped_cycling_path,
                source_category=EvidenceCategory.official_mapped,
                evidence_status=EvidenceStatus.unverified,
                distance_m=round(distance * 0.8, 1),
                source_segment_ids=["test-segment"],
                unverified=False,
                lighting_proximity={},
                notes="Mapped geometry only; not field verified.",
                geom=line(coords[:2]),
            )
        )
        db.add(
            RouteSection(
                route_id=route.id,
                sequence=2,
                name="Connector requiring review",
                section_kind=RouteSectionKind.unverified_connector,
                source_category=EvidenceCategory.product_estimate,
                evidence_status=EvidenceStatus.unverified,
                distance_m=round(distance * 0.2, 1),
                source_segment_ids=[],
                unverified=True,
                lighting_proximity={},
                notes="Inferred or manually curated connector.",
                geom=line(coords[1:]),
            )
        )
    if evidence:
        db.add(
            RouteEvidence(
                route_id=route.id,
                evidence_category=EvidenceCategory.manual_curation,
                evidence_status=EvidenceStatus.verified,
                title="Curated test record",
                description="Dated editorial review for the test route.",
                source_url="https://example.invalid/test-source",
                confidence="medium",
                limitations="Fixture evidence only.",
            )
        )
    await db.commit()
    return route


async def make_heritage_setup(db: AsyncSession) -> dict[str, Any]:
    route = await make_route(db, kind=RouteKind.heritage, title="Test heritage loop")
    stop_geometry = point(103.8270, 1.2840)
    route_stop = RouteStop(
        route_id=route.id,
        sequence=1,
        stop_kind=RouteStopKind.heritage,
        title="Test heritage stop",
        description="A safe stopping point for the test.",
        location=stop_geometry,
        ride_line_point=stop_geometry,
        safe_stop=True,
        stopping_guidance="Park off the path before listening.",
        is_public_location=True,
    )
    db.add(route_stop)
    await db.flush()
    audio = MediaAsset(
        kind=MediaKind.audio,
        storage_key=f"tests/{uuid.uuid4().hex}.wav",
        mime_type="audio/wav",
        byte_size=1024,
        sha256="a" * 64,
        duration_seconds=30,
        license="CC BY 4.0",
        attribution="RideScapes test fixture",
        access_policy=MediaAccessPolicy.stop_unlocked,
        scan_status=MediaScanStatus.skipped,
    )
    db.add(audio)
    await db.flush()
    stop = HeritageStop(
        route_id=route.id,
        route_stop_id=route_stop.id,
        sequence=1,
        title="Test heritage stop",
        short_text="A short sourced account for testing.",
        long_text="A longer sourced account. Every factual statement carries a test source.",
        transcript="Synthetic test transcript.",
        languages=["en"],
        audio_media_id=audio.id,
        review_status=ReviewStatus.approved,
        published_at=datetime.now(UTC),
    )
    db.add(stop)
    await db.flush()
    db.add(
        HeritageStopSource(
            stop_id=stop.id,
            title="Test source",
            publisher="Test publisher",
            url="https://example.invalid/heritage-source",
            citation="Test citation.",
            supports_claim="Supports the test narrative.",
            accessed_at=datetime.now(UTC),
            is_primary=True,
        )
    )
    await db.commit()
    return {"route": route, "route_stop": route_stop, "stop": stop, "audio": audio}


async def make_nature_setup(db: AsyncSession) -> dict[str, Any]:
    route = await make_route(db, kind=RouteKind.nature, title="Test nature loop")
    location = point(103.8400, 1.3600)
    route_stop = RouteStop(
        route_id=route.id,
        sequence=1,
        stop_kind=RouteStopKind.nature,
        title="Test observation stop",
        description="A designated stop-and-observe place.",
        location=location,
        ride_line_point=location,
        safe_stop=True,
        stopping_guidance="Stop clear of the path.",
        sensitivity=SensitivityLevel.public,
        public_area_label="Test park",
        is_public_location=True,
    )
    db.add(route_stop)
    await db.flush()
    nature_stop = NatureStop(
        route_id=route.id,
        route_stop_id=route_stop.id,
        sequence=1,
        name="Test observation stop",
        habitat="Freshwater pond edge",
        observation_prompt="What do you notice without leaving the path?",
        seasonal_notes="Activity varies with weather.",
        conservation_notes="Observe from a distance.",
        sensitivity=SensitivityLevel.public,
        public_location=True,
        public_area_label="Test park",
        source_url="https://example.invalid/nature-source",
    )
    db.add(nature_stop)
    category = ObservationCategory(
        slug="dragonflies",
        name="Dragonflies and damselflies",
        description="Test category.",
        sensitivity_default=SensitivityLevel.approximate,
        requires_review=True,
        is_active=True,
    )
    sensitive_category = ObservationCategory(
        slug="nesting-birds",
        name="Nesting birds",
        description="Sensitive test category.",
        sensitivity_default=SensitivityLevel.sensitive,
        requires_review=True,
        is_active=True,
    )
    restricted_category = ObservationCategory(
        slug="restricted-wildlife",
        name="Restricted wildlife",
        description="Private-only test category.",
        sensitivity_default=SensitivityLevel.restricted,
        requires_review=True,
        is_active=True,
    )
    db.add_all([category, sensitive_category, restricted_category])
    await db.commit()
    return {
        "route": route,
        "route_stop": route_stop,
        "nature_stop": nature_stop,
        "category": category,
        "sensitive_category": sensitive_category,
        "restricted_category": restricted_category,
    }


async def make_photo_setup(db: AsyncSession) -> dict[str, Any]:
    coords = [[103.8500, 1.2800], [103.8550, 1.2850], [103.8600, 1.2900]]
    route = await make_route(db, kind=RouteKind.photo, title="Test photo route", coords=coords)
    viewpoints = []
    for index, (lng, lat) in enumerate([(103.8510, 1.2810), (103.8550, 1.2850), (103.8590, 1.2890)], start=1):
        viewpoint = Viewpoint(
            slug=f"test-viewpoint-{index}",
            name=f"Test viewpoint {index}",
            description="A curated photography viewpoint for testing.",
            themes=["test"],
            subject_tags=["water"],
            location=point(lng, lat + 0.00035),
            ride_line_point=point(lng, lat),
            access_hours={},
            entrance_notes="Use the public entrance.",
            photography_permissions="Public outdoor area. Check venue rules.",
            drone_notes="No drone without CAAS approval.",
            tripod_notes="Do not obstruct the walkway.",
            private_property_notes="Do not enter private property.",
            safety_notes="Stop first and park off the path.",
            best_light_notes="Early evening.",
            status=ViewpointStatus.published,
            source_url="https://example.invalid/viewpoint",
            source_attribution="Test curation",
            evidence_status="verified",
        )
        db.add(viewpoint)
        viewpoints.append(viewpoint)
    await db.commit()
    return {"route": route, "viewpoints": viewpoints}


async def make_social_setup(db: AsyncSession) -> dict[str, Any]:
    leader = await create_user(
        db, "leader@example.com", role=UserRole.ride_leader, display_name="Test Leader"
    )
    db.add(
        RideLeader(
            user_id=leader.id,
            bio="Test leader profile.",
            languages=["en"],
            verified_at=datetime.now(UTC),
        )
    )
    rider = await create_user(db, "rider@example.com", display_name="Test Rider")
    route = await make_route(db, kind=RouteKind.general, title="Test social route")
    start = datetime.now(UTC) + timedelta(days=7)
    ride = SocialRide(
        host_id=leader.id,
        leader_id=leader.id,
        route_id=route.id,
        title="Test beginner social ride",
        description="A relaxed test ride that makes no safety claim.",
        theme="neighbourhood",
        meet_area_label="Test park area (approximate)",
        meet_area=point(103.9000, 1.3000),
        exact_meeting_point=point(103.9004, 1.3004),
        exact_meeting_notes="Meet at the test bicycle rack.",
        start_time=start,
        end_time=start + timedelta(hours=2),
        pace_preference="conversational",
        experience_level="new",
        distance_km=18,
        break_frequency_minutes=30,
        group_size_max=8,
        beginner_friendly=True,
        no_drop=True,
        accessibility_notes="Test access notes are information, not a promise.",
        expectations="We start together, regroup and do not leave anyone behind.",
        fallback_route_notes="Turn back at the next safe point if conditions change.",
        regroup_points=["Test start", "Test midpoint"],
        visibility="public_approximate",
        status=SocialRideStatus.published,
        chat_enabled=True,
        approved_at=datetime.now(UTC),
    )
    db.add(ride)
    await db.flush()
    db.add(
        RideParticipant(
            ride_id=ride.id,
            user_id=leader.id,
            role=ParticipantRole.leader,
            status=ParticipantStatus.approved,
            joined_at=datetime.now(UTC),
            approved_by=leader.id,
            approved_at=datetime.now(UTC),
        )
    )
    await db.commit()
    return {"leader": leader, "rider": rider, "route": route, "ride": ride}


async def make_report_setup(db: AsyncSession, reporter: User) -> dict[str, Any]:
    route = await make_route(db, kind=RouteKind.general, title="Reported test route")
    category = ReportCategory(
        slug="blocked_path",
        name="Blocked path",
        description="A path is obstructed.",
        applies_to=["route_section", "route_stop", "route"],
        requires_verification=True,
        default_severity=3,
        is_active=True,
    )
    db.add(category)
    await db.flush()
    report = Report(
        reporter_id=reporter.id,
        category_id=category.id,
        target_type=ReportTargetType.route,
        target_id=route.id,
        route_id=route.id,
        description="The test path was blocked by construction hoarding.",
        observed_at=datetime.now(UTC) - timedelta(hours=2),
        location=point(103.8280, 1.2842),
        public_location=point(103.8280, 1.2842),
        status=ReportStatus.submitted,
        severity=3,
        is_public=True,
        verification_status=EvidenceStatus.not_reviewed,
    )
    db.add(report)
    await db.commit()
    return {"route": route, "category": category, "report": report}


async def make_network(db: AsyncSession) -> dict[str, Any]:
    source = DataSource(
        slug="lta-test",
        name="LTA test cycling paths",
        publisher="Land Transport Authority",
        is_official=True,
        license="Test licence",
    )
    db.add(source)
    await db.flush()
    version = CyclingPathVersion(
        data_source_id=source.id,
        version_label="test-2026-01-01",
        retrieved_at=datetime.now(UTC),
        checksum="b" * 64,
        feature_count=3,
        status="active",
        provenance={"fixture": True},
    )
    db.add(version)
    await db.flush()
    # A continuous east-west mapped line, split into three shared-endpoint segments.
    segment_coords = [
        [[103.8000, 1.3000], [103.8020, 1.3000]],
        [[103.8020, 1.3000], [103.8040, 1.3000]],
        [[103.8040, 1.3000], [103.8060, 1.3000]],
    ]
    segments = []
    for index, coords in enumerate(segment_coords, start=1):
        segment = CyclingPathSegment(
            version_id=version.id,
            source_objectid=f"seg-{index}",
            source_class="Test",
            name=f"Test segment {index}",
            agency_maint="Land Transport Authority",
            source_attributes={},
            source_geometry=line(coords),
            derived_geometry=line(coords),
            length_m=line_length_m(coords),
            is_operational=True,
        )
        db.add(segment)
        segments.append(segment)
    lamp_source = DataSource(
        slug="lta-lamps-test",
        name="LTA test lamps",
        publisher="Land Transport Authority",
        is_official=True,
    )
    db.add(lamp_source)
    await db.flush()
    lamps = []
    for index, lng in enumerate([103.8008, 103.8048], start=1):
        lamp = LampPost(
            data_source_id=lamp_source.id,
            source_record_id=f"lamp-{index}",
            source_variant="lta",
            location=point(lng, 1.30015),
            source_attributes={},
            version_label="test-lamps",
        )
        db.add(lamp)
        lamps.append(lamp)
    planned = PlannedPath(
        data_source_id=source.id,
        name="Test under-construction path",
        layer_type=DatasetLayerType.under_construction_paths,
        version_label="test-planned",
        status_text="Under Construction",
        expected_completion="2027",
        public_note="Under construction or planned. Not a currently rideable route.",
        geom=WKTElement(
            "POLYGON((103.801 1.299, 103.803 1.299, 103.803 1.301, 103.801 1.301, 103.801 1.299))",
            srid=4326,
        ),
    )
    db.add(planned)
    await db.commit()
    return {
        "source": source,
        "version": version,
        "segments": segments,
        "lamps": lamps,
        "planned": planned,
        "start": (1.3000, 103.8000),
        "end": (1.3000, 103.8060),
    }


async def make_t_junction_network(db: AsyncSession) -> dict[str, Any]:
    """Two mapped segments whose geometries meet at a T-junction.

    The north-south segment ends in the middle of the east-west segment. The
    source does not emit an explicit junction node, which is how the real LTA
    snapshot is segmented.
    """
    source = DataSource(
        slug="lta-t-junction-test",
        name="LTA T-junction test paths",
        publisher="Land Transport Authority",
        is_official=True,
        license="Test licence",
    )
    db.add(source)
    await db.flush()
    version = CyclingPathVersion(
        data_source_id=source.id,
        version_label="test-t-junction-2026-01-01",
        retrieved_at=datetime.now(UTC),
        checksum="c" * 64,
        feature_count=2,
        status="active",
        provenance={"fixture": True},
    )
    db.add(version)
    await db.flush()
    segment_coords = [
        [[103.8000, 1.3000], [103.8040, 1.3000]],
        [[103.8020, 1.3020], [103.8020, 1.3000]],
    ]
    segments = []
    for index, coords in enumerate(segment_coords, start=1):
        segment = CyclingPathSegment(
            version_id=version.id,
            source_objectid=f"t-seg-{index}",
            source_class="Test",
            name=f"T-junction segment {index}",
            agency_maint="Land Transport Authority",
            source_attributes={},
            source_geometry=line(coords),
            derived_geometry=line(coords),
            length_m=line_length_m(coords),
            is_operational=True,
        )
        db.add(segment)
        segments.append(segment)
    await db.commit()
    return {
        "source": source,
        "version": version,
        "segments": segments,
        "start": (1.3020, 103.8020),
        "end": (1.3000, 103.8040),
    }


def photo_itinerary_payload(route_id: str, *, day: date | None = None) -> dict[str, Any]:
    target = day or (datetime.now(UTC).date() + timedelta(days=1))
    return {
        "title": "Test photo itinerary",
        "theme": "test",
        "subject": "Water and architecture",
        "itinerary_date": target.isoformat(),
        "start_time": time(6, 30).isoformat(),
        "direction": "forward",
        "stop_count": 3,
        "route_id": route_id,
        "dwell_minutes": 20,
        "is_private": True,
    }
