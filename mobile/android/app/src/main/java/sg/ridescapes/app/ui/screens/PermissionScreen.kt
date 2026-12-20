package sg.ridescapes.app.ui.screens

import android.Manifest
import android.content.Intent
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import sg.ridescapes.app.permission.BackgroundPath
import sg.ridescapes.app.permission.LocationAccess
import sg.ridescapes.app.permission.PermissionSnapshot
import sg.ridescapes.app.permission.backgroundRequestPath
import sg.ridescapes.app.permission.evaluateLocation
import sg.ridescapes.app.permission.foregroundRequestPermissions

@Composable
fun PermissionScreen() {
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    var snapshot by remember { mutableStateOf(PermissionSnapshot.from(context)) }
    var showBackgroundDialog by remember { mutableStateOf(false) }
    val refresh = { snapshot = PermissionSnapshot.from(context) }

    val foregroundLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions(),
    ) { refresh() }
    val notificationLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { refresh() }
    val backgroundLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { refresh() }

    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) refresh()
        }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("Location access", style = MaterialTheme.typography.headlineMedium)
        Text(
            "Choose what the app may use. Approximate or denied access still lets you read routes and evidence.",
            style = MaterialTheme.typography.bodyMedium,
        )

        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Foreground location", style = MaterialTheme.typography.titleMedium)
                Text(
                    when (evaluateLocation(snapshot)) {
                        LocationAccess.PRECISE -> "Precise while the screen is open."
                        LocationAccess.APPROXIMATE -> "Approximate only."
                        LocationAccess.DENIED -> "Not granted."
                    },
                    style = MaterialTheme.typography.titleSmall,
                )
                Text(
                    "Android may grant one-time access. RideScapes re-checks on every resume, so a denied or expired grant simply turns the feature off.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Button(
                    onClick = { foregroundLauncher.launch(foregroundRequestPermissions(snapshot)) },
                    modifier = Modifier.heightIn(min = 48.dp),
                ) { Text("Choose foreground access") }
            }
        }

        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Ride notifications", style = MaterialTheme.typography.titleMedium)
                Text(
                    if (snapshot.notificationsGranted) "Allowed." else "Not granted. The foreground service notification still appears in the system task manager where required.",
                    style = MaterialTheme.typography.titleSmall,
                )
                if (!snapshot.notificationsGranted && snapshot.sdkInt >= 33) {
                    OutlinedButton(
                        onClick = { notificationLauncher.launch(Manifest.permission.POST_NOTIFICATIONS) },
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) { Text("Allow notifications") }
                }
            }
        }

        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Background live sharing (optional)", style = MaterialTheme.typography.titleMedium)
                Text(
                    "Only needed if approved ride participants should see your location while the app is not open. " +
                        "It is requested separately, never at the same time as foreground location.",
                    style = MaterialTheme.typography.bodyMedium,
                )
                Text(
                    when (backgroundRequestPath(snapshot)) {
                        BackgroundPath.NOT_NEEDED ->
                            if (snapshot.backgroundGranted || snapshot.sdkInt < 29) "Not required or already granted."
                            else "Grant precise foreground location first."
                        BackgroundPath.RUNTIME_DIALOG -> "Android can show a separate background dialog."
                        BackgroundPath.APP_SETTINGS -> "Android 11+ requires this to be chosen in system settings."
                    },
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                val path = backgroundRequestPath(snapshot)
                if (path != BackgroundPath.NOT_NEEDED) {
                    OutlinedButton(
                        onClick = {
                            if (path == BackgroundPath.RUNTIME_DIALOG) {
                                backgroundLauncher.launch(Manifest.permission.ACCESS_BACKGROUND_LOCATION)
                            } else {
                                showBackgroundDialog = true
                            }
                        },
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) { Text("Explain background access") }
                }
            }
        }

        Text(
            "Camera permission is requested only when you open the photo-stop screen. It is never requested on launch.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }

    if (showBackgroundDialog) {
        AlertDialog(
            onDismissRequest = { showBackgroundDialog = false },
            title = { Text("Background location is optional") },
            text = {
                Text(
                    "RideScapes uses background location only for an active, approved social ride with a visible notification. " +
                        "Choose “Location” in system settings and select “Allow all the time”. You can revoke it at any time; " +
                        "the rest of the app keeps working. Audio and story content still require an explicit stop.",
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    showBackgroundDialog = false
                    context.startActivity(
                        Intent(
                            Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.fromParts("package", context.packageName, null),
                        ),
                    )
                }) { Text("Open settings") }
            },
            dismissButton = {
                TextButton(onClick = { showBackgroundDialog = false }) { Text("Not now") }
            },
        )
    }
}
