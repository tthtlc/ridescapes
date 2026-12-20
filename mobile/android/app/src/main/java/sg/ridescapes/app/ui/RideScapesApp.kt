package sg.ridescapes.app.ui

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.CameraAlt
import androidx.compose.material.icons.outlined.CloudOff
import androidx.compose.material.icons.outlined.DirectionsBike
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import sg.ridescapes.app.ui.screens.ActiveRideScreen
import sg.ridescapes.app.ui.screens.CameraScreen
import sg.ridescapes.app.ui.screens.HomeScreen
import sg.ridescapes.app.ui.screens.OfflineScreen
import sg.ridescapes.app.ui.screens.PermissionScreen

private data class Destination(
    val route: String,
    val label: String,
    val icon: androidx.compose.ui.graphics.vector.ImageVector,
)

private val destinations = listOf(
    Destination("home", "Home", Icons.Outlined.Home),
    Destination("permissions", "Access", Icons.Outlined.Lock),
    Destination("ride", "Ride", Icons.Outlined.DirectionsBike),
    Destination("offline", "Offline", Icons.Outlined.CloudOff),
    Destination("camera", "Camera", Icons.Outlined.CameraAlt),
)

@Composable
fun RideScapesApp() {
    val navController = rememberNavController()
    val backStack by navController.currentBackStackEntryAsState()
    val current = backStack?.destination

    Scaffold(
        bottomBar = {
            NavigationBar {
                destinations.forEach { destination ->
                    val selected = current?.hierarchy?.any { it.route == destination.route } == true
                    NavigationBarItem(
                        selected = selected,
                        onClick = {
                            navController.navigate(destination.route) {
                                popUpTo(navController.graph.startDestinationId) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        icon = { Icon(destination.icon, contentDescription = null) },
                        label = { Text(destination.label) },
                    )
                }
            }
        },
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = "home",
            modifier = Modifier.padding(padding),
        ) {
            composable("home") {
                HomeScreen(onNavigate = { navController.navigate(it) })
            }
            composable("permissions") { PermissionScreen() }
            composable("ride") { ActiveRideScreen() }
            composable("offline") { OfflineScreen() }
            composable("camera") { CameraScreen() }
        }
    }
}
