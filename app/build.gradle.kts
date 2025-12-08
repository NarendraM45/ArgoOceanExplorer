plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.example.argooceanexplorer"
    compileSdk {
        version = release(36)
    }

    packaging {
        resources {
            pickFirsts += listOf(
                "META-INF/INDEX.LIST",
                "META-INF/LICENSE",
                "META-INF/LICENSE.txt",
                "META-INF/NOTICE",
                "META-INF/NOTICE.txt",
                "META-INF/*.kotlin_module",
                "META-INF/io.netty.versions.properties",
                "arrow-git.properties",
                "META-INF/arrow-*.properties",
                "META-INF/DEPENDENCIES",
                "META-INF/AL2.0",
                "META-INF/LGPL2.1",
                "module-info.class",
                "META-INF/services/org.apache.arrow.memory.AllocationManager"
            )
        }
    }

    defaultConfig {
        applicationId = "com.example.argooceanexplorer"
        minSdk = 24
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        multiDexEnabled = true
    }

    composeOptions {
        // keep this in sync with the Compose BOM / Kotlin plugin
        kotlinCompilerExtensionVersion = "2.2.21"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions {
        jvmTarget = "11"
    }
    buildFeatures {
        compose = true
    }
}

dependencies {
    // --- Core Android ---
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.kotlinx.coroutines.android)

    // --- Compose & UI ---
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.ui)
    implementation(libs.ui.graphics)
    implementation(libs.androidx.ui.tooling.preview)
    implementation(libs.androidx.material3)

    // --- Navigation ---
    implementation(libs.androidx.navigation.compose)

    // --- Networking ---
    implementation(libs.retrofit)
    implementation(libs.okhttp)
    implementation(libs.logging.interceptor)
    implementation("com.squareup.retrofit2:converter-scalars:2.9.0")
    implementation("com.squareup.retrofit2:converter-gson:2.9.0")
    implementation("com.google.code.gson:gson:2.10.1")
    debugImplementation("com.squareup.okhttp3:mockwebserver:5.3.2")
    testImplementation("com.squareup.okhttp3:mockwebserver:5.3.2")
    implementation("androidx.compose.material:material-icons-extended:1.5.0")
    implementation("androidx.navigation:navigation-compose:2.7.0")

    // --- OSMDroid ---
    implementation("org.osmdroid:osmdroid-android:6.1.18")

    // --- Paging & Arrow (explicit artifacts to avoid alias confusion) ---
    implementation("androidx.paging:paging-runtime:3.2.0")            // runtime
    implementation("androidx.paging:paging-compose:1.0.0-alpha20")   // paging-compose extension
    implementation(libs.arrow.vector)
    implementation(libs.arrow.memory)
    implementation("org.apache.arrow:arrow-memory-netty:11.0.0") // Switching to Netty as Unsafe is failing to load

    // --- Third-party libs ---
    implementation(libs.core)          // Vico core
    implementation(libs.compose)       // Vico compose integration
    implementation(libs.coil.compose)

    // --- Debug / Test helpers ---
    debugImplementation("com.squareup.okhttp3:mockwebserver:5.3.2")   // in-app mock server (debug only)
    testImplementation(libs.junit)
    // Keep test mockwebserver only in test scope (optional)
    testImplementation("com.squareup.okhttp3:mockwebserver:5.3.2")

    // Android tests
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)

    // Debug tooling
    debugImplementation(libs.androidx.ui.tooling)
    debugImplementation(libs.androidx.compose.ui.test.manifest)

    // Desugaring
    coreLibraryDesugaring(libs.desugar.jdk.libs)
}
