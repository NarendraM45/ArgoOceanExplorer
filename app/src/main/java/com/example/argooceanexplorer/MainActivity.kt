package com.example.argooceanexplorer
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.lifecycleScope
import com.example.argooceanexplorer.debug.DebugMockServer
import com.example.argooceanexplorer.ui.AppNavHost
import com.example.argooceanexplorer.ui.theme.ArgoOceanExplorerTheme // Ensure this matches your actual Theme function name
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
class MainActivity : ComponentActivity() {
    private var debugServer: DebugMockServer? = null
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Arrow debugging removed to prevent crashes on startup.
        // Falling back to mock data if Arrow is unavailable.
        val repository = com.example.argooceanexplorer.data.repo.ArgoRepository(
            com.example.argooceanexplorer.data.network.RetrofitClient.api
        )
        val chatRepository = com.example.argooceanexplorer.data.repo.ChatRepository(
            com.example.argooceanexplorer.data.network.RetrofitClient.api
        )
        setContent {
            // Updated to use your correct Theme wrapper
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