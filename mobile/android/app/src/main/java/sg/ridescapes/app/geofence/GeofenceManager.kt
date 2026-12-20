package sg.ridescapes.app.geofence

import android.Manifest
import android.annotation.SuppressLint
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat
import com.google.android.gms.location.Geofence
import com.google.android.gms.location.GeofencingClient
import com.google.android.gms.location.GeofencingRequest
import com.google.android.gms.location.LocationServices
import kotlinx.coroutines.tasks.await
import sg.ridescapes.app.notifications.RideNotifications

sealed interface GeofenceResult {
    data class Registered(val stopId: String) : GeofenceResult
    data class Denied(val reason: String) : GeofenceResult
    data class Failed(val reason: String) : GeofenceResult
}

/**
 * Stop reminders only. A geofence never unlocks audio, never starts navigation
 * and never writes a location trace. The server still requires an explicit
 * stopped confirmation at the stop.
 */
class GeofenceManager(private val context: Context) {
    private val client: GeofencingClient = LocationServices.getGeofencingClient(context)

    @SuppressLint("MissingPermission")
    suspend fun registerStopReminder(stopId: String, title: String, lat: Double, lng: Double, radiusM: Float = 75f): GeofenceResult {
        if (ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            return GeofenceResult.Denied("Foreground precise location is required to register a stop reminder.")
        }
        if (Build.VERSION.SDK_INT >= 29 && ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.ACCESS_BACKGROUND_LOCATION,
            ) != PackageManager.PERMISSION_GRANTED
        ) {
            return GeofenceResult.Denied(
                "Background location is a separate optional permission. The app keeps working without stop reminders.",
            )
        }
        val geofence = Geofence.Builder()
            .setRequestId(stopId)
            .setCircularRegion(lat, lng, radiusM)
            .setExpirationDuration(Geofence.NEVER_EXPIRE)
            .setTransitionTypes(Geofence.GEOFENCE_TRANSITION_ENTER)
            .build()
        val request = GeofencingRequest.Builder()
            .setInitialTrigger(GeofencingRequest.INITIAL_TRIGGER_ENTER)
            .addGeofence(geofence)
            .build()
        val pending = PendingIntent.getBroadcast(
            context,
            stopId.hashCode(),
            Intent(context, GeofenceReceiver::class.java).apply {
                putExtra(GeofenceReceiver.EXTRA_STOP_ID, stopId)
                putExtra(GeofenceReceiver.EXTRA_STOP_TITLE, title)
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE,
        )
        return try {
            client.addGeofences(request, pending).await()
            GeofenceResult.Registered(stopId)
        } catch (exc: Exception) {
            GeofenceResult.Failed(exc.message ?: "The stop reminder could not be registered.")
        }
    }

    fun clearStopReminder(stopId: String) {
        client.removeGeofences(listOf(stopId))
    }

    suspend fun clearAll() {
        runCatching { client.removeAllGeofences().await() }
    }
}

class GeofenceReceiver : android.content.BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val stopId = intent.getStringExtra(EXTRA_STOP_ID) ?: return
        val title = intent.getStringExtra(EXTRA_STOP_TITLE) ?: "a designated stop"
        RideNotifications.stopReminder(context, stopId, title)
    }

    companion object {
        const val EXTRA_STOP_ID = "stop_id"
        const val EXTRA_STOP_TITLE = "stop_title"
    }
}
