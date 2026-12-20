package sg.ridescapes.app.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import java.text.DecimalFormat
import sg.ridescapes.app.location.RideLocationBus
import sg.ridescapes.app.location.RideLocationService
import sg.ridescapes.app.permission.LocationAccess
import sg.ridescapes.app.permission.evaluateLocation
import sg.ridescapes.app.permission.rememberPermissionSnapshot

@Composable
fun ActiveRideScreen() {
    val context = LocalContext.current
    val snapshot = rememberPermissionSnapshot()
    val location by RideLocationBus.location.collectAsStateWithLifecycle()
    var sharing by remember { mutableStateOf(false) }
    val precise = evaluateLocation(snapshot) == LocationAccess.PRECISE
    val formatter = remember { DecimalFormat("0.00000") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("Active ride", style = MaterialTheme.typography.headlineMedium)
        Text(
            "A glanceable stop card, not a navigation screen. Review the route before you leave; do not read or tap while moving.",
            style = MaterialTheme.typography.bodyMedium,
        )

        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(
                    if (sharing) "Location sharing is on" else "Location sharing is off",
                    style = MaterialTheme.typography.titleMedium,
                )
                Text(
                    if (precise) {
                        "A visible notification is required while sharing. Stop at any time."
                    } else {
                        "Precise foreground location is required for live sharing. The rest of the app still works without it."
                    },
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                if (location != null) {
                    Text(
                        "${formatter.format(location!!.lat)}, ${formatter.format(location!!.lng)}",
                        style = MaterialTheme.typography.headlineSmall,
                    )
                    Text(
                        "Accuracy ±${location!!.accuracyM.toInt()} m · in memory only",
                        style = MaterialTheme.typography.bodySmall,
                    )
                } else {
                    Text("No location received yet.", style = MaterialTheme.typography.bodyMedium)
                }
                if (!sharing) {
                    Button(
                        onClick = {
                            RideLocationService.start(context)
                            sharing = true
                        },
                        enabled = precise,
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) { Text("Start visible location sharing") }
                } else {
                    OutlinedButton(
                        onClick = {
                            RideLocationService.stop(context)
                            sharing = false
                        },
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) { Text("Stop sharing now") }
                }
            }
        }

        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Stop-first rule", style = MaterialTheme.typography.titleMedium)
                Text(
                    "Park safely off the path before opening a story, taking a photograph or sharing your location. " +
                        "Audio still requires the server-recorded stop confirmation; a geofence reminder never unlocks it.",
                    style = MaterialTheme.typography.bodyMedium,
                )
            }
        }

        Text(
            "RideScapes does not provide turn-by-turn navigation, a speed target or a safety rating.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}
