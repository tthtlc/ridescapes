package sg.ridescapes.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val Light = lightColorScheme(
    primary = Color(0xFF14201D),
    onPrimary = Color(0xFFF7F9F4),
    secondary = Color(0xFF2C6584),
    tertiary = Color(0xFFB94333),
    background = Color(0xFFEDF1EC),
    onBackground = Color(0xFF14201D),
    surface = Color(0xFFF7F9F4),
    onSurface = Color(0xFF14201D),
    surfaceVariant = Color(0xFFE3EAE2),
    onSurfaceVariant = Color(0xFF2B3A35),
    outline = Color(0xFFA9B7AB),
    error = Color(0xFFA8372A),
)

private val Dark = darkColorScheme(
    primary = Color(0xFFE8EEE7),
    onPrimary = Color(0xFF0E1614),
    secondary = Color(0xFF79B0CD),
    tertiary = Color(0xFFE2644F),
    background = Color(0xFF0E1614),
    onBackground = Color(0xFFE8EEE7),
    surface = Color(0xFF131E1B),
    onSurface = Color(0xFFE8EEE7),
    surfaceVariant = Color(0xFF1A2723),
    onSurfaceVariant = Color(0xFFC8D2CB),
    outline = Color(0xFF43544C),
    error = Color(0xFFE38A77),
)

@Composable
fun RideScapesTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    // Android 12+ dynamic colour is deliberately not used: evidence colours and
    // their meaning are part of the product, not a device preference.
    MaterialTheme(
        colorScheme = if (darkTheme) Dark else Light,
        content = content,
    )
}
