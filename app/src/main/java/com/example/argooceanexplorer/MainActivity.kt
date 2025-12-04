package com.example.argooceanexplorer

import android.content.pm.ApplicationInfo
import android.os.Bundle
// add imports at top
import com.google.android.gms.maps.MapsInitializer

import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.lifecycleScope
import com.example.argooceanexplorer.debug.DebugMockServer
import com.example.argooceanexplorer.ui.AppNavHost
import com.example.argooceanexplorer.ui.theme.AppTheme
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {

    private var debugServer: DebugMockServer? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // initialize maps SDK so CameraUpdateFactory is safe to call later
        try {
            MapsInitializer.initialize(applicationContext)
        } catch (t: Throwable) {
            android.util.Log.w("MainActivity", "MapsInitializer failed", t)
        }

        val isDebuggable = (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0

        if (isDebuggable) {
            debugServer = DebugMockServer(applicationContext)
            lifecycleScope.launch(Dispatchers.IO) {
                try {
                    debugServer?.start { baseUrl ->
                        lifecycleScope.launch { android.util.Log.i("DebugMock", "Mock server started at $baseUrl") }
                    }
                } catch (t: Throwable) {
                    android.util.Log.w("DebugMock", "Failed to start mock server", t)
                }
            }
        }

        setContent {
            // Use the AppTheme you already have in the project
            AppTheme {
                AppNavHost()
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        lifecycleScope.launch(Dispatchers.IO) {
            try {
                debugServer?.close()
            } catch (t: Throwable) {
                t.printStackTrace()
            } finally {
                debugServer = null
            }
        }
    }
}
