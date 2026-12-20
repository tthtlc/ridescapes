package sg.ridescapes.app.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import java.text.DateFormat
import java.util.Date
import kotlinx.coroutines.launch
import sg.ridescapes.app.offline.CachedOfflinePackage
import sg.ridescapes.app.offline.OfflinePackageStore

@Composable
fun OfflineScreen() {
    val context = LocalContext.current
    val store = remember { OfflinePackageStore(context) }
    val scope = rememberCoroutineScope()
    var items by remember { mutableStateOf<List<CachedOfflinePackage>>(emptyList()) }
    var loaded by remember { mutableStateOf(false) }
    suspend fun reload() {
        items = store.list()
        loaded = true
    }
    LaunchedEffect(Unit) { reload() }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("Offline heritage", style = MaterialTheme.typography.headlineMedium)
        Text(
            "Cached text, citations and public image references remain readable without a connection. " +
                "Heritage audio is never cached: it requires on-site unlock, so offline playback cannot bypass the stop rule.",
            style = MaterialTheme.typography.bodyMedium,
        )
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Storage rule", style = MaterialTheme.typography.titleMedium)
                Text(
                    "No access tokens, precise locations, private notes or audio are written to the offline cache. " +
                        "Delete a package at any time.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
        if (loaded && items.isEmpty()) {
            Text("No packages saved yet.", style = MaterialTheme.typography.titleSmall)
            Text(
                "Open a heritage route while online and choose “Save offline”. The package keeps reviewed text and sources, not audio.",
                style = MaterialTheme.typography.bodyMedium,
            )
        }
        items.forEach { cached ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("Route ${cached.routeId.take(8)}…", style = MaterialTheme.typography.titleSmall)
                    Text(
                        DateFormat.getDateTimeInstance().format(Date(cached.savedAt)),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Row {
                        TextButton(onClick = {
                            scope.launch {
                                store.delete(cached.routeId)
                                reload()
                            }
                        }) { Text("Delete package") }
                    }
                }
            }
        }
    }
}
