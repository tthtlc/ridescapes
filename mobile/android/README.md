# RideScapes Android client

Kotlin + Jetpack Compose client for the RideScapes API. It is a focused companion, not a full copy of the web app: review access, start a visible ride-location share, cache heritage text, and capture a photo only after stopping.

> The Android SDK is not installed in this repository's build environment, so no APK has been compiled or signed here. The source, manifest, permission policy and unit tests are provided so the app can be built in Android Studio or CI with the SDK.

## Build

Requirements: Android Studio Ladybug or newer, JDK 17, Android SDK 35, minSdk 26.

```bash
cd mobile/android
# Android Studio will generate the Gradle wrapper if gradlew is absent:
gradle wrapper --gradle-version 8.9
./gradlew :app:assembleDebug
./gradlew :app:testDebugUnitTest
./gradlew :app:connectedDebugAndroidTest   # requires emulator/device
```

Debug builds point to `http://10.0.2.2:8000/api/v1/` (the host from the Android emulator). Release defaults are placeholders; set a real HTTPS endpoint in `app/build.gradle.kts` or via a release property. Cleartext is allowed only for `10.0.2.2` and `localhost` in `network_security_config.xml`; all other traffic must be HTTPS.

Demo login: `chloe.rider@ridescapes.demo` / `RideSafe!2026` (seeded web database).

## Module map

```
app/src/main/java/sg/ridescapes/app/
  MainActivity.kt                 Compose entry point
  RideScapesApplication.kt        notification channels
  ui/
    RideScapesApp.kt              bottom navigation + NavHost
    theme/Theme.kt                RideScapes colours, no dynamic-colour override
    screens/                      Home, Permission, ActiveRide, Offline, Camera
  permission/
    LocationPermissionPolicy.kt   pure policy, separately tested
    PermissionState.kt            re-reads grants on every resume
  location/
    RideLocationService.kt        foreground-only location, visible notification
  geofence/
    GeofenceManager.kt            stop reminders only; never auto-unlocks audio
  camera/
    PhotoCapture.kt               CameraX capture + GPS EXIF removal
  offline/
    OfflinePackageStore.kt        text/citations cache; no tokens or audio
  data/
    RideApi.kt                    OkHttp + kotlinx.serialization, bearer/refresh flow
    SecureSessionStore.kt         Keystore-backed EncryptedSharedPreferences
    Models.kt                     API DTOs
```

## Permission flow

The app follows Android's foreground/background split:

| Permission | When | Behaviour if denied |
| --- | --- | --- |
| `ACCESS_FINE_LOCATION` / `ACCESS_COARSE_LOCATION` | Explicit “Choose foreground access” action | Maps and evidence still work; live sharing is disabled |
| `POST_NOTIFICATIONS` (Android 13+) | Alongside foreground access | Foreground-service notification still appears in system task manager where required; app remains usable |
| `ACCESS_BACKGROUND_LOCATION` | Separate, optional, after precise foreground is granted | Stop reminders and background sharing are unavailable; no repeated nag |
| `CAMERA` | Only when the photo-stop screen opens | Photo capture disabled; rest of app unaffected |

Rules enforced by `LocationPermissionPolicy` and the UI:

- Background location is **never** requested at the same time as foreground location.
- On Android 11+ the background upgrade sends the user to app settings, because a runtime dialog is not permitted.
- One-time grants and revocation are handled by re-reading permissions on every `ON_RESUME`; no “granted forever” boolean is cached.
- `RideLocationService` starts only from a visible Activity (Android 12+ background-start restrictions) and calls `startForeground` with `FOREGROUND_SERVICE_TYPE_LOCATION`.
- If permission is revoked while running, the service stops and clears the in-memory location bus.
- The service displays a visible, ongoing notification; there is no stealth tracking.
- Geofences are reminders only. They do not unlock audio, start navigation or write a trace. Audio still requires an explicit stopped confirmation and server proximity check.

## Secure storage and API

`SecureSessionStore` uses a Keystore-backed `MasterKey` with `EncryptedSharedPreferences` (AES-256-SIV keys, AES-256-GCM values). Access and refresh tokens are never written to logs, the offline cache or plain preferences. `RideApi` sends the bearer token, refreshes once on 401 using the hashed/rotated native refresh flow, and clears the session if refresh fails.

## Offline cache

`OfflinePackageStore` writes one JSON envelope per heritage route under app-private storage. It contains reviewed text and citations; it deliberately excludes audio, access tokens, precise locations and private notes. The API's offline package already excludes audio so stop-gated playback cannot be bypassed.

## Camera and privacy

CameraX captures after an explicit tap. GPS/EXIF location tags are removed locally before the file is offered for upload; the API strips EXIF again. Photos are not uploaded automatically and default to the private access policy.

## Tests

- `app/src/test/.../PermissionPolicyTest.kt` covers precise vs approximate, denial, the separate background path (API 29 vs 30+), notification request rules, and the rule that background is never in the foreground request array.
- Compose instrumentation tests can be added under `app/src/androidTest`; the UI test manifest is already wired.
- The policy is pure Kotlin, so it runs without a device.

## Production notes

- Play Store background-location policy requires a clear user benefit and declaration. Ship background access only for an active social ride, not general tracking.
- Replace the placeholder release API URL; use certificate pinning only with a rotation plan.
- Add Play Integrity/App Check, abuse controls and a privacy-preserving crash reporter if distributed.
- Test one-time grants, “While using the app”, approximate-only, revocation during a ride, notification denial, camera denial and process death.
- The APK must be built and signed on a machine with the Android SDK; this snapshot does not include a binary.
