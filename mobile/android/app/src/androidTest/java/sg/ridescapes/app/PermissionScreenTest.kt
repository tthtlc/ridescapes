package sg.ridescapes.app

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import sg.ridescapes.app.ui.screens.PermissionScreen
import sg.ridescapes.app.ui.theme.RideScapesTheme

@RunWith(AndroidJUnit4::class)
class PermissionScreenTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun backgroundAccessIsExplainedSeparately() {
        compose.setContent { RideScapesTheme { PermissionScreen() } }
        compose.onNodeWithText("Location access").assertIsDisplayed()
        compose.onNodeWithText("Background live sharing (optional)").assertIsDisplayed()
        compose.onNodeWithText("Choose foreground access").assertIsDisplayed()
        compose.onNodeWithText("Explain background access").assertDoesNotExist()
    }
}
