package sg.ridescapes.app.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import sg.ridescapes.app.permission.LocationAccess
import sg.ridescapes.app.permission.evaluateLocation
import sg.ridescapes.app.permission.rememberPermissionSnapshot

@Composable
fun HomeScreen(onNavigate: (String) -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("RideScapes", style = MaterialTheme.typography.headlineLarge)
        Text(
            "Singapore cycling, with evidence.",
            style = MaterialTheme.typography.titleMedium,
            color = MaterialTheme.colorScheme.secondary,
        )
        Text(
            "Every route separates mapped geometry, verified connectors, rider observations and estimates. " +
                "A mapped line is not a safety, accessibility or lighting assessment.",
            style = MaterialTheme.typography.bodyMedium,
        )

        Card(modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Before you ride", style = MaterialTheme.typography.titleMedium)
                Text(
                    "Review the route and stop sequence at home. The active ride screen is minimal; " +
                        "story, photography and observations happen only after you stop safely off the path.",
                    style = MaterialTheme.typography.bodyMedium,
                )
                Button(onClick = { onNavigate("permissions") }) { Text("Review location access") }
            }
        }

        PermissionSummaryCard()

        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            OutlinedButton(onClick = { onNavigate("ride") }) { Text("Active ride") }
            OutlinedButton(onClick = { onNavigate("camera") }) { Text("Photo stop") }
        }
        Spacer(Modifier.height(8.dp))
        Text(
            "No turn-by-turn navigation, speed targets or leaderboards. Do not operate the phone while moving.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
private fun PermissionSummaryCard() {
    val snapshot = rememberPermissionSnapshot()
    val access = when (evaluateLocation(snapshot)) {
        LocationAccess.PRECISE -> "Precise foreground location granted"
        LocationAccess.APPROXIMATE -> "Approximate location only"
        LocationAccess.DENIED -> "Location not granted"
    }
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Privacy defaults", style = MaterialTheme.typography.titleMedium)
            Text(access, style = MaterialTheme.typography.titleSmall)
            Text(
                "Browser and native location are opt-in. Background sharing is a separate permission, " +
                    "and live sharing always shows a visible notification.",
                style = MaterialTheme.typography.bodyMedium,
            )
            Text(
                "Observation publication, precise location and social sharing each require their own consent record.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}
