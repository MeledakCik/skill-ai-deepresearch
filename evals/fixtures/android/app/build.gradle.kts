plugins {
    id("com.android.application")
}

android {
    namespace = "dev.depup.agentfixture"
    compileSdk = 36

    defaultConfig {
        applicationId = "dev.depup.agentfixture"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
}

dependencies {
    androidTestImplementation("androidx.test.ext:junit:1.3.0")
    androidTestImplementation("androidx.test:runner:1.7.0")
    androidTestImplementation("androidx.test.uiautomator:uiautomator:2.4.0")
}
