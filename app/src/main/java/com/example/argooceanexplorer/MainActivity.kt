package com.example.argooceanexplorer

import android.content.pm.ApplicationInfo
import android.os.Bundle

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
        
        // Explicitly tell Arrow which allocator to use, bypassing ServiceLoader
        System.setProperty("arrow.memory.allocator", "org.apache.arrow.memory.netty.NettyAllocationManager")
        
        // Force load the class to ensure it's in the APK and initialized
        try {
            Class.forName("org.apache.arrow.memory.netty.NettyAllocationManager")
            android.util.Log.d("ArgoAllocator", "NettyAllocationManager found and loaded.")
        } catch (e: ClassNotFoundException) {
            android.util.Log.e("ArgoAllocator", "NettyAllocationManager NOT FOUND!", e)
        }
        
        // Google Maps SDK removed. OSMDroid does not strictly require manual initialization here
        // (Configuration load is handled in MapsScreen or App)

        val isDebuggable = (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0

        // Mock Server disabled in favor of real backend
        // if (isDebuggable) { ... }

        val repository = com.example.argooceanexplorer.data.repo.ArgoRepository(
            com.example.argooceanexplorer.data.network.RetrofitClient.api
        )
        val chatRepository = com.example.argooceanexplorer.data.repo.ChatRepository(
            com.example.argooceanexplorer.data.network.RetrofitClient.api
        )

        setContent {
            AppTheme {
                AppNavHost(repository, chatRepository)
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
