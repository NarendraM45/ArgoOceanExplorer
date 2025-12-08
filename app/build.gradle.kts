plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.example.argooceanexplorer"
    compileSdk = 36 // Ensure this matches your libs.versions.toml

    defaultConfig {
        applicationId = "com.example.argooceanexplorer"
        minSdk = 26 // Netty often prefers 26+, but 24 might work
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        multiDexEnabled = true
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
            excludes += "META-INF/DEPENDENCIES"
            excludes += "META-INF/INDEX.LIST"
            excludes += "arrow-git.properties"

            // CRITICAL: Keep these files for Arrow to find the allocator
            pickFirsts += "META-INF/io.netty.versions.properties"
            pickFirsts += "META-INF/services/org.apache.arrow.memory.AllocationManager"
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

    buildTypes {
        debug {
            isMinifyEnabled = false
            isShrinkResources = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
}

dependencies {
    // --- Core Android ---
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.paging.runtime)
    implementation(libs.androidx.paging.compose)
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
    implementation("androidx.compose.material:material-icons-extended:1.6.0")

    // --- OSMDroid ---
    implementation("org.osmdroid:osmdroid-android:6.1.18")

    // --- Apache Arrow (STRICT VERSION MATCHING REQUIRED) ---
    // Ensure libs.arrow.vector is version 18.0.0 in your TOML
    implementation(libs.arrow.vector)
    implementation(libs.arrow.memory)

    // Use Netty allocator (v18.0.0) - More stable on Android
    implementation("org.apache.arrow:arrow-memory-netty:18.0.0")

    // DO NOT include arrow-memory-unsafe (v11.0.0) here to avoid conflicts

    // --- Third-party libs ---
    implementation(libs.core)          // Vico core
    implementation(libs.compose)       // Vico compose
    implementation(libs.coil.compose)

    // --- Debug / Test ---
    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    debugImplementation(libs.androidx.ui.tooling)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
    debugImplementation(libs.mockwebserver) // Fix unresolved references in DebugMockServer

    coreLibraryDesugaring(libs.desugar.jdk.libs)
}