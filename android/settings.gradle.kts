// =====================================================================
//  settings.gradle.kts – sagt Gradle, woher es Bausteine holen darf
//  und welche Teilprojekte es gibt (hier nur eins: "app").
// =====================================================================

pluginManagement {
    repositories {
        google()               // Android-Werkzeuge von Google
        mavenCentral()         // u. a. Chaquopy (Python für Android)
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "Schulzeugs"
include(":app")
