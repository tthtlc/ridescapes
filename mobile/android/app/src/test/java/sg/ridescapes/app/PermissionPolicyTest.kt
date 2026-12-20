package sg.ridescapes.app

import android.Manifest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import sg.ridescapes.app.permission.BackgroundPath
import sg.ridescapes.app.permission.LocationAccess
import sg.ridescapes.app.permission.PermissionSnapshot
import sg.ridescapes.app.permission.backgroundRequestPath
import sg.ridescapes.app.permission.canShareLiveLocation
import sg.ridescapes.app.permission.evaluateLocation
import sg.ridescapes.app.permission.foregroundRequestPermissions

class PermissionPolicyTest {
    private fun snapshot(
        sdk: Int = 34,
        fine: Boolean = false,
        coarse: Boolean = false,
        notifications: Boolean = true,
        background: Boolean = false,
    ) = PermissionSnapshot(sdk, fine, coarse, notifications, background)

    @Test
    fun `fine grant is precise access`() {
        assertEquals(LocationAccess.PRECISE, evaluateLocation(snapshot(fine = true, coarse = true)))
    }

    @Test
    fun `coarse-only grant is approximate, never treated as precise`() {
        val access = evaluateLocation(snapshot(fine = false, coarse = true))
        assertEquals(LocationAccess.APPROXIMATE, access)
        assertFalse(canShareLiveLocation(snapshot(fine = false, coarse = true, background = true)))
    }

    @Test
    fun `denial is explicit`() {
        assertEquals(LocationAccess.DENIED, evaluateLocation(snapshot()))
    }

    @Test
    fun `live sharing requires precise foreground and background`() {
        assertTrue(canShareLiveLocation(snapshot(fine = true, coarse = true, background = true)))
        assertFalse(canShareLiveLocation(snapshot(fine = true, coarse = true, background = false)))
    }

    @Test
    fun `background is a separate settings path on Android 11 plus`() {
        assertEquals(
            BackgroundPath.APP_SETTINGS,
            backgroundRequestPath(snapshot(sdk = 30, fine = true, background = false)),
        )
        assertEquals(
            BackgroundPath.RUNTIME_DIALOG,
            backgroundRequestPath(snapshot(sdk = 29, fine = true, background = false)),
        )
    }

    @Test
    fun `background is never requested before foreground access`() {
        assertEquals(
            BackgroundPath.NOT_NEEDED,
            backgroundRequestPath(snapshot(sdk = 34, fine = false, coarse = true, background = false)),
        )
    }

    @Test
    fun `foreground request never contains background location`() {
        val permissions = foregroundRequestPermissions(snapshot(fine = false, notifications = false))
        assertFalse(permissions.contains(Manifest.permission.ACCESS_BACKGROUND_LOCATION))
        assertTrue(permissions.contains(Manifest.permission.ACCESS_FINE_LOCATION))
        assertTrue(permissions.contains(Manifest.permission.ACCESS_COARSE_LOCATION))
        assertTrue(permissions.contains(Manifest.permission.POST_NOTIFICATIONS))
    }

    @Test
    fun `notification permission is not requested below Android 13`() {
        val permissions = foregroundRequestPermissions(snapshot(sdk = 32, notifications = false))
        assertFalse(permissions.contains(Manifest.permission.POST_NOTIFICATIONS))
    }
}
