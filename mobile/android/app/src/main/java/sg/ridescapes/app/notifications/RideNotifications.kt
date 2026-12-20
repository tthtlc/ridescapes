package sg.ridescapes.app.notifications

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import androidx.core.app.NotificationCompat
import sg.ridescapes.app.MainActivity
import sg.ridescapes.app.R

object RideNotifications {
    const val RIDE_CHANNEL = "active_ride_location"
    const val GEOFENCE_CHANNEL = "stop_reminders"
    const val RIDE_NOTIFICATION_ID = 4101

    fun createChannels(context: Context) {
        val manager = context.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(
            NotificationChannel(
                RIDE_CHANNEL,
                context.getString(R.string.ride_location_channel),
                NotificationManager.IMPORTANCE_LOW,
            ).apply {
                description = context.getString(R.string.ride_location_channel_description)
                setShowBadge(false)
            },
        )
        manager.createNotificationChannel(
            NotificationChannel(
                GEOFENCE_CHANNEL,
                context.getString(R.string.geofence_channel),
                NotificationManager.IMPORTANCE_DEFAULT,
            ).apply {
                description = context.getString(R.string.geofence_channel_description)
            },
        )
    }

    fun rideServiceNotification(context: Context, text: String): Notification {
        return NotificationCompat.Builder(context, RIDE_CHANNEL)
            .setSmallIcon(android.R.drawable.ic_menu_mylocation)
            .setContentTitle("RideScapes location sharing is active")
            .setContentText(text)
            .setOngoing(true)
            .setSilent(true)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .setContentIntent(openApp(context, 4101))
            .build()
    }

    fun stopReminder(context: Context, stopId: String, stopTitle: String) {
        val notification = NotificationCompat.Builder(context, GEOFENCE_CHANNEL)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("Near $stopTitle")
            .setContentText("Stop safely off the path before opening the story. Audio still requires an explicit stop confirmation.")
            .setStyle(
                NotificationCompat.BigTextStyle().bigText(
                    "You are near a designated stop. Park safely off the path, then open RideScapes and confirm you have stopped. " +
                        "Do not read or tap while riding.",
                ),
            )
            .setAutoCancel(true)
            .setCategory(NotificationCompat.CATEGORY_REMINDER)
            .setContentIntent(openApp(context, stopId.hashCode()))
            .build()
        context.getSystemService(NotificationManager::class.java)
            .notify(stopId.hashCode(), notification)
    }

    private fun openApp(context: Context, requestCode: Int): PendingIntent {
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        return PendingIntent.getActivity(
            context,
            requestCode,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
    }
}
