package sg.ridescapes.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

/**
 * Tokens live in Android Keystore-backed EncryptedSharedPreferences.
 * Access/refresh tokens are never written to plain SharedPreferences, logs or
 * the offline content cache. A logout clears both.
 */
class SecureSessionStore(context: Context) {
    private val prefs: SharedPreferences = run {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
        EncryptedSharedPreferences.create(
            context,
            "ridescapes_session",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM,
        )
    }

    var accessToken: String?
        get() = prefs.getString(KEY_ACCESS, null)
        set(value) = prefs.edit().putString(KEY_ACCESS, value).apply()

    var refreshToken: String?
        get() = prefs.getString(KEY_REFRESH, null)
        set(value) = prefs.edit().putString(KEY_REFRESH, value).apply()

    val isSignedIn: Boolean get() = !accessToken.isNullOrBlank() && !refreshToken.isNullOrBlank()

    fun save(payload: TokenPayload) {
        prefs.edit()
            .putString(KEY_ACCESS, payload.accessToken)
            .putString(KEY_REFRESH, payload.refreshToken)
            .putString(KEY_DISPLAY_NAME, payload.user.displayName)
            .putString(KEY_USER_ID, payload.user.id)
            .apply()
    }

    val displayName: String? get() = prefs.getString(KEY_DISPLAY_NAME, null)

    fun clear() {
        prefs.edit().clear().apply()
    }

    private companion object {
        const val KEY_ACCESS = "access_token"
        const val KEY_REFRESH = "refresh_token"
        const val KEY_DISPLAY_NAME = "display_name"
        const val KEY_USER_ID = "user_id"
    }
}
