package com.example.argooceanexplorer

import android.content.pm.ApplicationInfo
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.lifecycleScope
import com.example.argooceanexplorer.debug.DebugMockServer
import com.example.argooceanexplorer.ui.ArgoLandingScreen
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {

    private var debugServer: DebugMockServer? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Reliable runtime check: whether app is debuggable
        val isDebuggable = (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0

        if (isDebuggable) {
            // start mock server on background thread inside debug source set helper
            debugServer = DebugMockServer(applicationContext).apply {
                start { baseUrl ->
                    // this callback is invoked from IO coroutine in DebugMockServer
                    android.util.Log.i("DebugMock", "Mock server started at $baseUrl")
                }
            }
        }

        setContent {
            ArgoLandingScreen()
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        // close mock server off main thread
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
