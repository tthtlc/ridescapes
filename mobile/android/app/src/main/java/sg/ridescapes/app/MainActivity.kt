package sg.ridescapes.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import sg.ridescapes.app.ui.RideScapesApp
import sg.ridescapes.app.ui.theme.RideScapesTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            RideScapesTheme {
                RideScapesApp()
            }
        }
    }
}
