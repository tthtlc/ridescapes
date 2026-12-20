package sg.ridescapes.app.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class LoginRequest(
    val email: String,
    val password: String,
    @SerialName("client_type") val clientType: String = "mobile",
)

@Serializable
data class TokenPayload(
    @SerialName("access_token") val accessToken: String,
    @SerialName("refresh_token") val refreshToken: String? = null,
    @SerialName("expires_at") val expiresAt: String? = null,
    val user: UserSummary,
)

@Serializable
data class UserSummary(
    val id: String,
    @SerialName("display_name") val displayName: String,
    val email: String? = null,
    val role: String,
)

@Serializable
data class RouteSummary(
    val id: String,
    val title: String,
    val kind: String,
    val summary: String,
    @SerialName("distance_m") val distanceM: Double? = null,
    @SerialName("estimated_duration_min_low") val durationMinLow: Int? = null,
    @SerialName("estimated_duration_min_high") val durationMinHigh: Int? = null,
    @SerialName("data_status") val dataStatus: String,
    @SerialName("route_version_id") val routeVersionId: String,
)

@Serializable
data class HeritageStopSummary(
    val id: String,
    val sequence: Int,
    val title: String,
    @SerialName("short_text") val shortText: String,
    @SerialName("long_text") val longText: String,
    val languages: List<String> = emptyList(),
    @SerialName("has_audio") val hasAudio: Boolean = false,
    @SerialName("audio_unlock_required") val audioUnlockRequired: Boolean = true,
    val location: GeoJsonPoint? = null,
    @SerialName("safe_stop") val safeStop: Boolean = false,
    @SerialName("stopping_guidance") val stoppingGuidance: String? = null,
)

@Serializable
data class HeritageRouteListItem(
    val id: String,
    val title: String,
    val summary: String,
    @SerialName("distance_m") val distanceM: Double? = null,
    @SerialName("duration_min_low") val durationMinLow: Int? = null,
    @SerialName("duration_min_high") val durationMinHigh: Int? = null,
    @SerialName("stop_count") val stopCount: Int = 0,
    @SerialName("data_status") val dataStatus: String = "demo_fixture",
    @SerialName("route_version_id") val routeVersionId: String,
)

@Serializable
data class HeritageRouteDetail(
    val route: RouteSummary,
    val stops: List<HeritageStopSummary> = emptyList(),
    @SerialName("review_before_departure") val reviewBeforeDeparture: Boolean = true,
    @SerialName("audio_policy") val audioPolicy: AudioPolicy? = null,
    @SerialName("content_note") val contentNote: String? = null,
)

@Serializable
data class AudioPolicy(
    @SerialName("requires_stopped_confirmation") val requiresStoppedConfirmation: Boolean = true,
    @SerialName("requires_stop_proximity_m") val requiresStopProximityM: Int = 75,
    @SerialName("playback_requires_explicit_tap") val playbackRequiresExplicitTap: Boolean = true,
)

@Serializable
data class GeoJsonPoint(
    val type: String = "Point",
    val coordinates: List<Double> = emptyList(),
) {
    val lat: Double get() = coordinates.getOrNull(1) ?: 0.0
    val lng: Double get() = coordinates.getOrNull(0) ?: 0.0
}

@Serializable
data class StopProgressRequest(
    val lat: Double,
    val lng: Double,
    val stopped: Boolean,
    @SerialName("stopped_seconds") val stoppedSeconds: Int,
)

@Serializable
data class StopProgressResponse(
    val status: String,
    @SerialName("playback_token") val playbackToken: String? = null,
    @SerialName("unlocked_until") val unlockedUntil: String? = null,
    @SerialName("distance_m") val distanceM: Double? = null,
    val message: String? = null,
    val safety: String? = null,
)

@Serializable
data class LocationShareRequest(
    val lat: Double,
    val lng: Double,
    @SerialName("share_precise") val sharePrecise: Boolean = false,
    val hours: Double = 2.0,
    @SerialName("consent_version") val consentVersion: String = "2026-11-01",
)

@Serializable
data class ApiErrorEnvelope(val error: ApiErrorBody)

@Serializable
data class ApiErrorBody(
    val code: String,
    val message: String,
    val details: kotlinx.serialization.json.JsonElement? = null,
    @SerialName("request_id") val requestId: String? = null,
)
