package sg.ridescapes.app.offline

import android.content.Context
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

@Serializable
data class CachedOfflinePackage(
    val routeId: String,
    val savedAt: Long,
    val payload: String,
)

/**
 * Text, citations and public image URLs only. Audio is never cached, and no
 * access/refresh tokens, precise locations or private notes are written here.
 */
class OfflinePackageStore(context: Context) {
    private val dir = File(context.filesDir, "offline-packages").apply { mkdirs() }
    private val json = Json { ignoreUnknownKeys = true; prettyPrint = false }
    private val safeId = Regex("^[0-9a-fA-F-]{36}$")

    suspend fun save(routeId: String, payload: String) = withContext(Dispatchers.IO) {
        require(safeId.matches(routeId)) { "Invalid route id" }
        val envelope = CachedOfflinePackage(routeId = routeId, savedAt = System.currentTimeMillis(), payload = payload)
        fileFor(routeId).writeText(json.encodeToString(CachedOfflinePackage.serializer(), envelope))
        Unit
    }

    suspend fun read(routeId: String): CachedOfflinePackage? = withContext(Dispatchers.IO) {
        if (!safeId.matches(routeId)) return@withContext null
        val file = fileFor(routeId)
        if (!file.exists()) return@withContext null
        runCatching { json.decodeFromString(CachedOfflinePackage.serializer(), file.readText()) }.getOrNull()
    }

    suspend fun list(): List<CachedOfflinePackage> = withContext(Dispatchers.IO) {
        dir.listFiles().orEmpty()
            .filter { it.extension == "json" }
            .mapNotNull { file ->
                runCatching { json.decodeFromString(CachedOfflinePackage.serializer(), file.readText()) }.getOrNull()
            }
            .sortedByDescending { it.savedAt }
    }

    suspend fun delete(routeId: String) = withContext(Dispatchers.IO) {
        if (safeId.matches(routeId)) fileFor(routeId).delete()
        Unit
    }

    private fun fileFor(routeId: String) = File(dir, "$routeId.json")
}
