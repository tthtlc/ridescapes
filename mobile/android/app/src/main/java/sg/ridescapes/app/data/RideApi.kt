package sg.ridescapes.app.data

import java.io.File
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import sg.ridescapes.app.BuildConfig

class ApiException(
    val statusCode: Int,
    val code: String,
    override val message: String,
    val requestId: String? = null,
) : IOException(message)

@Serializable
data class ItemsResponse<T>(val items: List<T> = emptyList())

@Serializable
private data class RefreshRequest(@kotlinx.serialization.SerialName("refresh_token") val refreshToken: String)

/**
 * Small native API client. It uses the bearer/refresh flow returned to native
 * clients by /auth/login; refresh tokens are stored only in SecureSessionStore.
 */
class RideApi(
    private val session: SecureSessionStore,
    private val baseUrl: String = BuildConfig.API_BASE_URL,
) {
    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true; explicitNulls = false }
    private val client = OkHttpClient.Builder()
        .callTimeout(25L, java.util.concurrent.TimeUnit.SECONDS)
        .connectTimeout(10L, java.util.concurrent.TimeUnit.SECONDS)
        .readTimeout(25L, java.util.concurrent.TimeUnit.SECONDS)
        .build()
    private val refreshMutex = Mutex()

    suspend fun login(email: String, password: String): TokenPayload {
        val body = json.encodeToString(LoginRequest(email = email, password = password))
        val payload = postPublic("auth/login", body, TokenPayload.serializer())
        session.save(payload)
        return payload
    }

    suspend fun refresh(): Boolean = refreshMutex.withLock {
        val token = session.refreshToken ?: return false
        val body = json.encodeToString(RefreshRequest.serializer(), RefreshRequest(token))
        return try {
            val payload = postPublic("auth/refresh", body, TokenPayload.serializer())
            session.save(payload)
            true
        } catch (_: Exception) {
            session.clear()
            false
        }
    }

    suspend fun heritageRoutes(): List<HeritageRouteListItem> =
        authorized("heritage/routes", ItemsResponse.serializer(HeritageRouteListItem.serializer())).items

    suspend fun heritageRoute(routeId: String): HeritageRouteDetail =
        authorized("heritage/routes/$routeId", HeritageRouteDetail.serializer())

    suspend fun unlockStop(stopId: String, lat: Double, lng: Double): StopProgressResponse {
        val request = json.encodeToString(
            StopProgressRequest.serializer(),
            StopProgressRequest(lat = lat, lng = lng, stopped = true, stoppedSeconds = 5),
        )
        return authorized(
            path = "heritage/stops/$stopId/progress",
            serializer = StopProgressResponse.serializer(),
            method = "POST",
            body = request,
        )
    }

    suspend fun shareRideLocation(rideId: String, lat: Double, lng: Double, precise: Boolean): String {
        val body = json.encodeToString(
            LocationShareRequest.serializer(),
            LocationShareRequest(lat = lat, lng = lng, sharePrecise = precise),
        )
        return authorizedRaw("social/rides/$rideId/location-share", method = "POST", body = body)
    }

    suspend fun uploadPhoto(file: File, altText: String): String {
        val part = MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("file", file.name, file.asRequestBody("image/jpeg".toMediaType()))
            .addFormDataPart("kind", "image")
            .addFormDataPart("access_policy", "private")
            .addFormDataPart("alt_text", altText)
            .build()
        return authorizedRaw("media", method = "POST", multipart = part)
    }

    private suspend fun <T> authorized(
        path: String,
        serializer: kotlinx.serialization.KSerializer<T>,
        method: String = "GET",
        body: String? = null,
    ): T = json.decodeFromString(serializer, authorizedRaw(path, method, body))

    private suspend fun authorizedRaw(
        path: String,
        method: String = "GET",
        body: String? = null,
        multipart: MultipartBody? = null,
        retried: Boolean = false,
    ): String = withContext(Dispatchers.IO) {
        val token = session.accessToken ?: throw ApiException(401, "not_authenticated", "Sign in is required.")
        val builder = Request.Builder()
            .url(url(path))
            .header("Authorization", "Bearer $token")
            .header("Accept", "application/json")
        val requestBody = multipart ?: body?.toRequestBody(JSON)
        when (method) {
            "POST" -> builder.post(requestBody ?: "".toRequestBody(JSON))
            "PATCH" -> builder.patch(requestBody ?: "".toRequestBody(JSON))
            else -> builder.get()
        }
        val response = client.newCall(builder.build()).execute()
        response.use {
            val text = it.body?.string().orEmpty()
            if (it.code == 401 && !retried && refresh()) {
                return@withContext authorizedRaw(path, method, body, multipart, retried = true)
            }
            if (!it.isSuccessful) throw parseError(it.code, text)
            text
        }
    }

    private suspend fun <T> postPublic(
        path: String,
        body: String,
        serializer: kotlinx.serialization.KSerializer<T>,
    ): T = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url(url(path))
            .post(body.toRequestBody(JSON))
            .header("Accept", "application/json")
            .build()
        client.newCall(request).execute().use { response ->
            val text = response.body?.string().orEmpty()
            if (!response.isSuccessful) throw parseError(response.code, text)
            json.decodeFromString(serializer, text)
        }
    }

    private fun parseError(status: Int, text: String): ApiException {
        val envelope = runCatching { json.decodeFromString(ApiErrorEnvelope.serializer(), text) }.getOrNull()
        return ApiException(
            statusCode = status,
            code = envelope?.error?.code ?: "http_$status",
            message = envelope?.error?.message ?: "The request could not be completed.",
            requestId = envelope?.error?.requestId,
        )
    }

    private fun url(path: String) = baseUrl.trimEnd('/') + "/" + path.trimStart('/')

    private companion object {
        val JSON = "application/json; charset=utf-8".toMediaType()
    }
}
