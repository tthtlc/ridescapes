package sg.ridescapes.app.permission

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat

/**
 * Pure permission policy shared by Compose screens, the foreground service and tests.
 *
 * Rules encoded here:
 *  - Never request background location at the same time as foreground location.
 *  - Background location is an optional, separately explained upgrade; the app
 *    remains useful with approximate or foreground-only access.
 *  - Android 11+ (API 30+) sends the user to system settings for background
 *    location; a runtime dialog cannot be used.
 *  - Permission state can be one-time or revoked at any time, so callers
 *    re-evaluate on every resume instead of caching a boolean.
 */
data class PermissionSnapshot(
    val sdkInt: Int,
    val fineGranted: Boolean,
    val coarseGranted: Boolean,
    val notificationsGranted: Boolean,
    val backgroundGranted: Boolean,
) {
    companion object {
        fun from(context: Context): PermissionSnapshot {
            fun granted(permission: String): Boolean =
                ContextCompat.checkSelfPermission(context, permission) == PackageManager.PERMISSION_GRANTED

            return PermissionSnapshot(
                sdkInt = Build.VERSION.SDK_INT,
                fineGranted = granted(Manifest.permission.ACCESS_FINE_LOCATION),
                coarseGranted = granted(Manifest.permission.ACCESS_COARSE_LOCATION),
                notificationsGranted = Build.VERSION.SDK_INT < 33 ||
                    granted(Manifest.permission.POST_NOTIFICATIONS),
                backgroundGranted = Build.VERSION.SDK_INT < 29 ||
                    granted(Manifest.permission.ACCESS_BACKGROUND_LOCATION),
            )
        }
    }
}

enum class LocationAccess { PRECISE, APPROXIMATE, DENIED }

enum class BackgroundPath { NOT_NEEDED, RUNTIME_DIALOG, APP_SETTINGS }

fun evaluateLocation(snapshot: PermissionSnapshot): LocationAccess = when {
    snapshot.fineGranted -> LocationAccess.PRECISE
    snapshot.coarseGranted -> LocationAccess.APPROXIMATE
    else -> LocationAccess.DENIED
}

fun canShareLiveLocation(snapshot: PermissionSnapshot): Boolean =
    evaluateLocation(snapshot) == LocationAccess.PRECISE && snapshot.backgroundGranted

fun backgroundRequestPath(snapshot: PermissionSnapshot): BackgroundPath = when {
    snapshot.sdkInt < 29 -> BackgroundPath.NOT_NEEDED
    snapshot.backgroundGranted -> BackgroundPath.NOT_NEEDED
    evaluateLocation(snapshot) != LocationAccess.PRECISE -> BackgroundPath.NOT_NEEDED
    snapshot.sdkInt >= 30 -> BackgroundPath.APP_SETTINGS
    else -> BackgroundPath.RUNTIME_DIALOG
}

fun notificationRationaleNeeded(snapshot: PermissionSnapshot): Boolean =
    snapshot.sdkInt >= 33 && !snapshot.notificationsGranted

/** Foreground permissions to request together. Background is never in this list. */
fun foregroundRequestPermissions(snapshot: PermissionSnapshot): Array<String> = buildList {
    add(Manifest.permission.ACCESS_FINE_LOCATION)
    add(Manifest.permission.ACCESS_COARSE_LOCATION)
    if (notificationRationaleNeeded(snapshot)) add(Manifest.permission.POST_NOTIFICATIONS)
}.toTypedArray()
