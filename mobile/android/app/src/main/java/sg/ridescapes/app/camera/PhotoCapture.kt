package sg.ridescapes.app.camera

import android.content.Context
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.core.content.ContextCompat
import androidx.exifinterface.media.ExifInterface
import androidx.lifecycle.LifecycleOwner
import java.io.File
import java.util.UUID

/**
 * CameraX capture for a stop-first photo workflow. GPS EXIF is removed before
 * the file can be uploaded; the server separately strips EXIF again.
 */
class PhotoCaptureController(
    private val context: Context,
    private val lifecycleOwner: LifecycleOwner,
) {
    private var provider: ProcessCameraProvider? = null
    private var imageCapture: ImageCapture? = null

    fun bind(previewView: PreviewView, onError: (String) -> Unit) {
        val future = ProcessCameraProvider.getInstance(context)
        future.addListener(
            {
                try {
                    val cameraProvider = future.get()
                    provider = cameraProvider
                    val preview = Preview.Builder().build().also {
                        it.setSurfaceProvider(previewView.surfaceProvider)
                    }
                    val capture = ImageCapture.Builder()
                        .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
                        .build()
                    imageCapture = capture
                    cameraProvider.unbindAll()
                    cameraProvider.bindToLifecycle(
                        lifecycleOwner,
                        CameraSelector.DEFAULT_BACK_CAMERA,
                        preview,
                        capture,
                    )
                } catch (exc: Exception) {
                    onError(exc.message ?: "The camera could not be started.")
                }
            },
            ContextCompat.getMainExecutor(context),
        )
    }

    fun capture(onSaved: (File) -> Unit, onError: (String) -> Unit) {
        val capture = imageCapture ?: run {
            onError("The camera is not ready yet.")
            return
        }
        val file = File(context.cacheDir, "ridescapes-${UUID.randomUUID()}.jpg")
        val options = ImageCapture.OutputFileOptions.Builder(file).build()
        capture.takePicture(
            options,
            ContextCompat.getMainExecutor(context),
            object : ImageCapture.OnImageSavedCallback {
                override fun onImageSaved(outputFileResults: ImageCapture.OutputFileResults) {
                    runCatching { stripGpsExif(file) }
                        .onFailure {
                            file.delete()
                            onError("The photo could not be privacy-cleaned, so it was not saved.")
                        }
                        .onSuccess { onSaved(file) }
                }

                override fun onError(exception: ImageCaptureException) {
                    file.delete()
                    onError(exception.message ?: "The photo could not be captured.")
                }
            },
        )
    }

    fun unbind() {
        provider?.unbindAll()
        provider = null
        imageCapture = null
    }

    private fun stripGpsExif(file: File) {
        val exif = ExifInterface(file.absolutePath)
        listOf(
            ExifInterface.TAG_GPS_LATITUDE,
            ExifInterface.TAG_GPS_LATITUDE_REF,
            ExifInterface.TAG_GPS_LONGITUDE,
            ExifInterface.TAG_GPS_LONGITUDE_REF,
            ExifInterface.TAG_GPS_ALTITUDE,
            ExifInterface.TAG_GPS_ALTITUDE_REF,
            ExifInterface.TAG_GPS_TIMESTAMP,
            ExifInterface.TAG_GPS_DATESTAMP,
            ExifInterface.TAG_GPS_PROCESSING_METHOD,
        ).forEach { tag -> exif.setAttribute(tag, null) }
        exif.saveAttributes()
    }
}
