plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.denberg28.digitalaquarium"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.denberg28.digitalaquarium"
        minSdk = 24
        targetSdk = 35
        versionCode = 12
        versionName = "0.2.0-rc.12"
    }

    buildTypes {
        debug {
            isMinifyEnabled = false
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            // Sign with standard Android debug key if no release keystore is supplied,
            // so test-candidate APKs produced in CI are immediately sideloadable on Android.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}
