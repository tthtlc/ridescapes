package sg.ridescapes.app

import android.app.Application
import sg.ridescapes.app.notifications.RideNotifications

class RideScapesApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        RideNotifications.createChannels(this)
    }
}
