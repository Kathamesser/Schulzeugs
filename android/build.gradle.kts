// =====================================================================
//  build.gradle.kts (oberste Ebene) – legt nur die Versionen der
//  Plugins fest. Die eigentlichen Einstellungen stehen in app/build.gradle.kts.
// =====================================================================

plugins {
    id("com.android.application") version "8.13.0" apply false  // baut Android-Apps
    id("com.chaquo.python") version "17.2.0" apply false         // packt Python mit in die App
}
