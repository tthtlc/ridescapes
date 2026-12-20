package sg.ridescapes.app.ui.screens

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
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
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.camera.view.PreviewView
import java.io.File
import sg.ridescapes.app.camera.PhotoCaptureController

@Composable
fun CameraScreen() {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val controller = remember(context, lifecycleOwner) { PhotoCaptureController(context, lifecycleOwner) }
    var granted by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) ==
                PackageManager.PERMISSION_GRANTED,
        )
    }
    var error by remember { mutableStateOf<String?>(null) }
    var captured by remember { mutableStateOf<File?>(null) }
    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { allowed -> granted = allowed }

    DisposableEffect(controller) {
        onDispose { controller.unbind() }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Photo stop", style = MaterialTheme.typography.headlineMedium)
        Text(
            "Stop first. Park safely off the path. Do not photograph while moving, block a path or enter private property.",
            style = MaterialTheme.typography.bodyMedium,
        )
        Text(
            "Camera permission is requested only on this screen. Location EXIF is removed before the file can be uploaded; " +
                "the API strips it again. Photos remain private unless you explicitly publish a permission-checked itinerary.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )

        if (!granted) {
            Button(
                onClick = { permissionLauncher.launch(Manifest.permission.CAMERA) },
                modifier = Modifier.heightIn(min = 48.dp),
            ) { Text("Allow camera for this stop") }
        } else {
            AndroidView(
                factory = { viewContext ->
                    PreviewView(viewContext).also { preview ->
                        controller.bind(preview) { message -> error = message }
                    }
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(360.dp),
            )
            Button(
                onClick = {
                    error = null
                    controller.capture(
                        onSaved = { file -> captured = file },
                        onError = { message -> error = message },
                    )
                },
                modifier = Modifier.heightIn(min = 48.dp),
            ) { Text("Capture after stopping") }
        }

        error?.let {
            Card(Modifier.fillMaxWidth()) {
                Text(
                    it,
                    modifier = Modifier.padding(12.dp),
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
        }
        captured?.let { file ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("Photo ready", style = MaterialTheme.typography.titleSmall)
                    Text(
                        "GPS EXIF removed. ${file.length() / 1024} KB. Not uploaded automatically.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    OutlinedButton(onClick = { file.delete(); captured = null }) {
                        Text("Discard photo")
                    }
                }
            }
        }
    }
}
