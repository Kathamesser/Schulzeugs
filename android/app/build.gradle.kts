// =====================================================================
//  app/build.gradle.kts – Bauplan für die Android-App
// =====================================================================
//
//  Die Idee: Wir schreiben die App NICHT neu. Stattdessen nehmen wir
//  main.py, database.py, templates/ und static/ so, wie sie sind, und
//  packen sie zusammen mit einem kleinen Python in die App.
//
//    Handy-App startet
//      → Python startet die Flask-App auf dem Handy (127.0.0.1:5123)
//      → ein WebView (eingebautes Browserfenster) zeigt diese Seite an
//
//  Chaquopy ist das Werkzeug, das Python in eine Android-App einbaut.
// =====================================================================

plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

android {
    namespace = "de.schulzeugs"
    compileSdk = 36

    defaultConfig {
        applicationId = "de.schulzeugs.vokabeltrainer"  // eindeutiger Name der App auf dem Handy
        minSdk = 24        // läuft ab Android 7
        targetSdk = 36

        // Jede neue APK braucht eine höhere versionCode, sonst lässt Android
        // das Update nicht über die alte Version installieren.
        // Auf GitHub nehmen wir einfach die laufende Nummer des Build-Laufs.
        versionCode = (System.getenv("GITHUB_RUN_NUMBER") ?: "1").toInt()
        versionName = "1.0." + (System.getenv("GITHUB_RUN_NUMBER") ?: "0")

        ndk {
            // Prozessor-Typen: arm64-v8a = so gut wie alle aktuellen Handys,
            // x86_64 = Android-Emulator auf dem PC (zum Testen)
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    // ---------- Signatur ----------
    // Android installiert nur signierte Apps. Ein Update wird nur angenommen,
    // wenn es mit DEMSELBEN Schlüssel signiert ist wie die installierte Version.
    // Deshalb liegt ein fester Schlüssel im Repo (schulzeugs.keystore).
    // Für eine App nur fürs eigene Handy ist das in Ordnung – für den Play Store nicht.
    signingConfigs {
        create("schulzeugs") {
            storeFile = file("schulzeugs.keystore")
            storePassword = "schulzeugs"
            keyAlias = "schulzeugs"
            keyPassword = "schulzeugs"
        }
    }

    buildTypes {
        getByName("debug") {
            signingConfig = signingConfigs.getByName("schulzeugs")
        }
        getByName("release") {
            signingConfig = signingConfigs.getByName("schulzeugs")
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

// ---------- Python-Code der Web-App in die App kopieren ----------
// Die Dateien liegen eine Ebene über dem android-Ordner (im Hauptordner des Repos).
// Vor jedem Bauen werden sie nach build/python-app kopiert, Chaquopy packt sie von dort ein.
val webAppKopieren by tasks.registering(Sync::class) {
    from(rootDir.parentFile) {
        include("main.py", "database.py", "templates/**", "static/**")
    }
    into(layout.buildDirectory.dir("python-app"))
}
// Chaquopys Einpack-Schritte (z. B. "mergeReleasePythonSources") müssen NACH dem Kopieren laufen
tasks.matching { it.name.startsWith("merge") && it.name.endsWith("PythonSources") }
    .configureEach { dependsOn(webAppKopieren) }

chaquopy {
    defaultConfig {
        version = "3.12"            // Python-Version in der App
        pip {
            // dieselben Pakete wie auf dem PC: "pip install -r requirements.txt"
            install("-r", rootDir.parentFile.resolve("requirements.txt").path)
        }
    }
    sourceSets {
        getByName("main") {
            // zusätzlich zu src/main/python (dort liegt android_start.py)
            srcDir("build/python-app")
        }
    }
}
