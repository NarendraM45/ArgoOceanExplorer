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
            // Keep first occurrence of commonly duplicated metadata files across jars
            pickFirsts += listOf(
                "META-INF/INDEX.LIST",
                "META-INF/LICENSE",
                "META-INF/LICENSE.txt",
                "META-INF/NOTICE",
                "META-INF/NOTICE.txt",
                "META-INF/*.kotlin_module",
                // Arrow-specific metadata duplicates
                "arrow-git.properties",
                "META-INF/arrow-*.properties",
                // okhttp/okio/logging transitive duplicates (if any)
                "META-INF/DEPENDENCIES",
                "META-INF/AL2.0",
                "META-INF/LGPL2.1"
            )

            // Optionally exclude gigantic or irrelevant metadata files entirely:
            // excludes += listOf("META-INF/DEPENDENCIES", "META-INF/NOTICE", "META-INF/LICENSE")
        }
    }

    defaultConfig {
        applicationId = "com.example.argooceanexplorer"
        minSdk = 24
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    composeOptions {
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
    implementation(libs.androidx.core.ktx) // Uses 1.17.0 (Remove the v1120 line)
    implementation(libs.androidx.lifecycle.runtime.ktx) // Uses 2.10.0 (Remove v262 line)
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

    // --- Google Maps (The Fix) ---
    // Now this will correctly pull 6.12.2 from your updated TOML
    implementation(libs.maps.compose)
    implementation(libs.play.services.maps)
    // Optional: Add utils if you need clustering
    // implementation("com.google.maps.android:maps-compose-utils:6.12.2")

    // --- Networking ---
    implementation(libs.retrofit)
    implementation(libs.okhttp)
    implementation(libs.logging.interceptor)

    // --- Paging & Data ---
    implementation(libs.androidx.paging.runtime)
    implementation(libs.androidx.paging.compose)
    implementation(libs.arrow.vector)
    implementation(libs.arrow.memory)

    // --- 3rd Party ---
    implementation(libs.core) // Vico Charts
    implementation(libs.compose) // Vico Charts
    implementation(libs.coil.compose)

    // --- Testing ---
    testImplementation(libs.junit)
    testImplementation(libs.mockwebserver)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    debugImplementation(libs.androidx.ui.tooling)
    debugImplementation(libs.androidx.compose.ui.test.manifest)

    // Desugaring
    coreLibraryDesugaring(libs.desugar.jdk.libs)
}