"""Enumerations shared by models, schemas and domain services.

They are stored as constrained VARCHAR values (native_enum=False) so that
migrations remain straightforward and values are self-describing in exports.
"""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    rider = "rider"
    ride_leader = "ride_leader"
    content_editor = "content_editor"
    moderator = "moderator"
    admin = "admin"


class ConsentType(str, Enum):
    location_precise = "location_precise"
    location_history_recording = "location_history_recording"
    notifications = "notifications"
    public_profile = "public_profile"
    observation_publication = "observation_publication"
    social_location_sharing = "social_location_sharing"
    diagnostics = "diagnostics"
    marketing = "marketing"


class EvidenceCategory(str, Enum):
    official_mapped = "official_mapped"
    verified_connector = "verified_connector"
    user_observation = "user_observation"
    product_estimate = "product_estimate"
    manual_curation = "manual_curation"
    planning_information = "planning_information"


class EvidenceStatus(str, Enum):
    verified = "verified"
    unverified = "unverified"
    stale = "stale"
    unavailable = "unavailable"
    disputed = "disputed"
    not_reviewed = "not_reviewed"


class RouteKind(str, Enum):
    heritage = "heritage"
    nature = "nature"
    photo = "photo"
    social = "social"
    general = "general"


class RouteStatus(str, Enum):
    draft = "draft"
    in_review = "in_review"
    published = "published"
    archived = "archived"


class RouteSectionKind(str, Enum):
    mapped_cycling_path = "mapped_cycling_path"
    verified_connector = "verified_connector"
    unverified_connector = "unverified_connector"
    road_link = "road_link"
    park_shared_path = "park_shared_path"
    access_link = "access_link"


class RouteStopKind(str, Enum):
    start = "start"
    end = "end"
    heritage = "heritage"
    nature = "nature"
    viewpoint = "viewpoint"
    regroup = "regroup"
    rest = "rest"
    emergency = "emergency"
    photo = "photo"


class ReviewStatus(str, Enum):
    draft = "draft"
    in_review = "in_review"
    approved = "approved"
    rejected = "rejected"
    unpublished = "unpublished"


class ObservationReviewStatus(str, Enum):
    not_reviewed = "not_reviewed"
    pending_review = "pending_review"
    approved = "approved"
    rejected = "rejected"
    hidden = "hidden"


class SensitivityLevel(str, Enum):
    public = "public"
    approximate = "approximate"
    sensitive = "sensitive"
    restricted = "restricted"


class ViewpointStatus(str, Enum):
    draft = "draft"
    published = "published"
    archived = "archived"


class PhotoItineraryStatus(str, Enum):
    draft = "draft"
    private = "private"
    published = "published"


class SocialRideStatus(str, Enum):
    draft = "draft"
    published = "published"
    full = "full"
    cancelled = "cancelled"
    completed = "completed"
    hidden = "hidden"


class ParticipantStatus(str, Enum):
    requested = "requested"
    approved = "approved"
    declined = "declined"
    withdrawn = "withdrawn"
    removed = "removed"


class ParticipantRole(str, Enum):
    participant = "participant"
    co_leader = "co_leader"
    leader = "leader"


class ReportStatus(str, Enum):
    submitted = "submitted"
    triaged = "triaged"
    verified = "verified"
    resolved = "resolved"
    dismissed = "dismissed"
    appealed = "appealed"


class ReportTargetType(str, Enum):
    cycling_path_segment = "cycling_path_segment"
    route_section = "route_section"
    route_stop = "route_stop"
    point_of_interest = "point_of_interest"
    route = "route"


class ModerationActionKind(str, Enum):
    approve = "approve"
    reject = "reject"
    hide = "hide"
    restore = "restore"
    warn = "warn"
    suspend = "suspend"
    ban = "ban"
    dismiss = "dismiss"
    escalate = "escalate"
    resolve = "resolve"


class MediaKind(str, Enum):
    image = "image"
    audio = "audio"
    document = "document"


class MediaScanStatus(str, Enum):
    pending = "pending"
    clean = "clean"
    rejected = "rejected"
    skipped = "skipped"


class MediaAccessPolicy(str, Enum):
    public = "public"
    private = "private"
    stop_unlocked = "stop_unlocked"


class DatasetLayerType(str, Enum):
    cycling_paths = "cycling_paths"
    park_connectors = "park_connectors"
    lamp_posts = "lamp_posts"
    under_construction_paths = "under_construction_paths"
    planning_paths = "planning_paths"
    osm_supplementary = "osm_supplementary"
    heritage_content = "heritage_content"
    nature_content = "nature_content"
    viewpoints = "viewpoints"
    uav_flying_zones = "uav_flying_zones"
    nparks_reference = "nparks_reference"
    weather = "weather"
    other = "other"


class NparksDatasetKind(str, Enum):
    """Official NParks reference datasets displayed as contextual map layers.

    These layers describe parks, gardens, trees, habitats and park tracks. They
    are reference and planning context: they are never added to the operational
    cycling routing graph, and a mapped boundary or track is not a field
    verification of access, condition or cycling permission.
    """

    parks_and_nature_reserves = "parks_and_nature_reserves"
    nature_playgardens = "nature_playgardens"
    community_gardens = "community_gardens"
    nparks_tracks = "nparks_tracks"
    heritage_road_green_buffers = "heritage_road_green_buffers"
    coastal_marine_habitat = "coastal_marine_habitat"
    tree_conservation_areas = "tree_conservation_areas"
    heritage_trees = "heritage_trees"


class UavZoneKind(str, Enum):
    """Classification of an unmanned-aircraft airspace or flying area."""

    open_uafa = "open_uafa"
    community_uafa = "community_uafa"
    aerodrome_proximity = "aerodrome_proximity"
    prohibited_area = "prohibited_area"
    restricted_area = "restricted_area"
    danger_area = "danger_area"
    protected_area = "protected_area"
    nparks_prohibited = "nparks_prohibited"
    temporary_restricted_area = "temporary_restricted_area"


class UavRestrictionStatus(str, Enum):
    """How a mapped zone constrains unmanned-aircraft operations.

    ``recommended`` is a designated flying area, not a guarantee of permission.
    ``conditional`` requires operator or site-specific arrangements.
    """

    recommended = "recommended"
    conditional = "conditional"
    permit_required = "permit_required"
    prohibited = "prohibited"


class ImportJobStatus(str, Enum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    partial = "partial"
    failed = "failed"
    cancelled = "cancelled"


class NotificationKind(str, Enum):
    ride_join_request = "ride_join_request"
    ride_join_approved = "ride_join_approved"
    ride_join_declined = "ride_join_declined"
    ride_message = "ride_message"
    ride_updated = "ride_updated"
    report_resolved = "report_resolved"
    observation_reviewed = "observation_reviewed"
    moderation_action = "moderation_action"
    system = "system"


class HeritageProgressStatus(str, Enum):
    unlocked = "unlocked"
    visited = "visited"
    completed = "completed"


class ConnectorStatus(str, Enum):
    verified = "verified"
    unverified = "unverified"
    retired = "retired"


class MediaChannel(str, Enum):
    in_app = "in_app"
    email = "email"
    push = "push"
