package sg.ridescapes.app.location

import android.Manifest
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.location.Location
import android.os.Build
import android.os.IBinder
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import com.google.android.gms.location.FusedLocationProviderClient
import com.google.android.gms.location.LocationCallback
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationResult
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import sg.ridescapes.app.notifications.RideNotifications

data class SharedLocation(
    val lat: Double,
    val lng: Double,
    val accuracyM: Float,
    val recordedAt: Long,
)

/** In-process bus for the visible ride screen. Nothing is persisted here. */
object RideLocationBus {
    private val _location = MutableStateFlow<SharedLocation?>(null)
    val location: StateFlow<SharedLocation?> = _location.asStateFlow()

    internal fun publish(location: SharedLocation?) {
        _location.value = location
    }
}

/**
 * Foreground-only location sharing.
 *
 * There is no background tracking without this visible notification and the
 * location foreground-service type. The service stops when the user stops
 * sharing, when permission is revoked, or when the process is destroyed.
 */
class RideLocationService : Service() {
    private lateinit var fused: FusedLocationProviderClient
    private var callback: LocationCallback? = null

    override fun onCreate() {
        super.onCreate()
        fused = LocationServices.getFusedLocationProviderClient(this)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopSharing()
            return START_NOT_STICKY
        }
        if (!hasForegroundLocationPermission()) {
            stopSelf()
            return START_NOT_STICKY
        }
        val notification = RideNotifications.rideServiceNotification(
            this,
            "Visible while you share. Stop any time from the active ride screen.",
        )
        ServiceCompat.startForeground(
            this,
            RideNotifications.RIDE_NOTIFICATION_ID,
            notification,
            if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION else 0,
        )
        startUpdates()
        return START_STICKY
    }

    private fun startUpdates() {
        if (callback != null) return
        val request = LocationRequest.Builder(Priority.PRIORITY_BALANCED_POWER_ACCURACY, 15_000L)
            .setMinUpdateDistanceMeters(25f)
            .setWaitForAccurateLocation(false)
            .build()
        val newCallback = object : LocationCallback() {
            override fun onLocationResult(result: LocationResult) {
                result.lastLocation?.let(::publish)
            }
        }
        callback = newCallback
        try {
            fused.requestLocationUpdates(request, newCallback, mainLooper)
        } catch (_: SecurityException) {
            // Permission may have been revoked after the service started.
            stopSharing()
        }
    }

    private fun publish(location: Location) {
        RideLocationBus.publish(
            SharedLocation(
                lat = location.latitude,
                lng = location.longitude,
                accuracyM = location.accuracy,
                recordedAt = location.time,
            ),
        )
    }

    private fun stopSharing() {
        callback?.let { fused.removeLocationUpdates(it) }
        callback = null
        RideLocationBus.publish(null)
        stopForeground(Service.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    private fun hasForegroundLocationPermission(): Boolean =
        ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED

    override fun onDestroy() {
        callback?.let { fused.removeLocationUpdates(it) }
        callback = null
        RideLocationBus.publish(null)
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    companion object {
        private const val ACTION_STOP = "sg.ridescapes.app.location.STOP"

        /** Call only from a visible Activity; Android 12+ restricts background FGS starts. */
        fun start(context: Context) {
            val intent = Intent(context, RideLocationService::class.java)
            ContextCompat.startForegroundService(context, intent)
        }

        fun stop(context: Context) {
            val intent = Intent(context, RideLocationService::class.java).setAction(ACTION_STOP)
            context.startService(intent)
        }
    }
}
