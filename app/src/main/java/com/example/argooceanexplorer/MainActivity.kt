package com.example.argooceanexplorer

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.lifecycleScope
import com.example.argooceanexplorer.debug.DebugMockServer
import com.example.argooceanexplorer.ui.AppNavHost
import com.example.argooceanexplorer.ui.theme.ArgoOceanExplorerTheme
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private var debugServer: DebugMockServer? = null

    // --- PERMANENT CRASH FIX ---
    // This 'init' block runs the instant the class is loaded,
    // guaranteeing the property is set before Arrow tries to start.
    companion object {
        init {
            System.setProperty("arrow.memory.allocator", "org.apache.arrow.memory.netty.NettyAllocationManager")
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val repository = com.example.argooceanexplorer.data.repo.ArgoRepository(
            com.example.argooceanexplorer.data.network.RetrofitClient.api
        )
        val chatRepository = com.example.argooceanexplorer.data.repo.ChatRepository(
            com.example.argooceanexplorer.data.network.RetrofitClient.api
        )

        setContent {
            ArgoOceanExplorerTheme {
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