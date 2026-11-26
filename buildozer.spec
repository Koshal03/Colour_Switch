[app]

title = Color Spin
package.name = colorswitch
package.domain = org.koshal
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,wav
source.include_patterns = assets/sounds/*.wav
version = 0.1

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions = INTERNET, ACCESS_NETWORK_STATE
# API 36 is required by Google Play for all new apps/updates as of
# 31 Aug 2026 (that deadline has already passed as of today) -- 35 will
# be rejected at submission time. If p4a's bundled SDK tools don't yet
# support 36 and the build fails, fall back to 35 for local testing only,
# and revisit this before you actually publish.
android.api = 36
android.minapi = 23
android.archs = arm64-v8a
android.enable_androidx = True

# Pulls in every .java file in java_src (AdsBridge, BillingBridge,
# PlayGamesBridge, PhoneAuthBridge) so they actually get compiled into
# the APK. Without this line, autoclass() in ads.py / iap.py /
# leaderboard.py / phone_auth.py silently fails and every one of those
# falls back to its desktop simulation -- which is exactly what was
# happening before this line existed.
android.add_src = java_src

# AdMob (rewarded ads) + Google Play Billing (remove-ads purchase,
# coin packs) + Play Games Services v2 (leaderboard + Google login) +
# Firebase Auth (phone OTP). Versions below are current as of writing --
# if Gradle reports it can't resolve one of these, use whichever version
# the error message suggests instead.
#
# NOTE on Firebase: normally you'd import com.google.firebase:firebase-bom
# as a Gradle "platform" and then add firebase-auth with no version
# number. Buildozer's android.gradle_dependencies only supports plain
# dependency coordinates, not that platform()/BOM syntax, so firebase-auth
# is pinned to an explicit version directly below instead -- this avoids
# needing the BOM at all, which keeps this working within Buildozer's
# simpler dependency mechanism.
android.gradle_dependencies = com.google.android.gms:play-services-ads:23.6.0, com.android.billingclient:billing:7.1.1, com.google.android.gms:play-services-games-v2:20.1.2, com.google.firebase:firebase-auth:23.0.0

# Required for the google-services Gradle plugin (see p4a_hook.py) to
# find your Firebase config at build time.
p4a.hook = p4a_hook.py

# Google's public TEST AdMob App ID -- always safe during development.
# Swap this for your own AdMob App ID (AdMob console > App settings)
# once you're fully ready to publish with real ads end to end.
android.meta_data = com.google.android.gms.ads.APPLICATION_ID=ca-app-pub-3940256099942544~3347511713

[buildozer]

log_level = 2
warn_on_root = 1
