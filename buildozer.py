"""
python-for-android build hook: wires Firebase's google-services Gradle
plugin into the generated Android project, and copies google-services.json
into place.

WHY THIS FILE EXISTS
---------------------
Buildozer's android.gradle_dependencies only adds plain library
dependencies. Firebase additionally needs:
  1. google-services.json physically present in the generated Android
     project (next to its build.gradle).
  2. A `classpath 'com.google.gms:google-services:...'` line in the
     top-level build.gradle.
  3. An `apply plugin: 'com.google.gms.google-services'` line in the
     (only, single-module) build.gradle p4a generates.
None of that has a first-class buildozer.spec option, so this hook does
it by hand, right before Gradle actually runs -- which also means it
survives `buildozer android clean` (unlike hand-editing the generated
files directly, which get wiped on the next build).

IMPORTANT -- THIS IS UNVERIFIED
---------------------------------
I have no way to run a real Buildozer/python-for-android build in the
environment I'm writing this in, so this hook has never actually been
executed. The concept (a p4a.hook script patching build.gradle before
assembly) is a real, documented community pattern, but the exact
attribute names on the `build` object (`dist_dir` etc.) can differ
between python-for-android versions. If this hook throws an
AttributeError or doesn't find your files, tell me the exact error and
I'll adjust it -- or see the MANUAL FALLBACK note at the bottom of this
file for what to do by hand as a stopgap.
"""

import os
import shutil


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
GOOGLE_SERVICES_JSON = os.path.join(PROJECT_ROOT, "google-services.json")

CLASSPATH_LINE = "        classpath 'com.google.gms:google-services:4.4.2'\n"
APPLY_PLUGIN_LINE = "\napply plugin: 'com.google.gms.google-services'\n"


def _find_dist_dir(build):
    """p4a has used a few different attribute names for this across
    versions -- try the ones seen in the wild, then fall back to
    scanning for a build.gradle under the current working directory."""
    for attr in ("dist_dir", "build_dir", "dest_dir"):
        path = getattr(build, attr, None)
        if path and os.path.isdir(path):
            return path

    for root, dirs, files in os.walk(os.getcwd()):
        if "build.gradle" in files and "AndroidManifest.xml" in files:
            return root
    return None


def _patch_top_level_build_gradle(dist_dir):
    path = os.path.join(dist_dir, "build.gradle")
    if not os.path.exists(path):
        print("[p4a_hook] WARNING: no top-level build.gradle found at", path)
        return
    text = open(path).read()
    if "google-services" in text:
        return   # already patched (e.g. re-running the same build)
    if "dependencies {" not in text:
        print("[p4a_hook] WARNING: couldn't find a dependencies block to patch in", path)
        return
    text = text.replace("dependencies {", "dependencies {\n" + CLASSPATH_LINE, 1)
    open(path, "w").write(text)
    print("[p4a_hook] Added google-services classpath to", path)


def _patch_app_build_gradle(dist_dir):
    path = os.path.join(dist_dir, "build.gradle")
    # p4a's sdl2 bootstrap generates a single build.gradle for the whole
    # app (there's no separate app/build.gradle like a normal Android
    # Studio project) -- the plugin line goes at the end of that same file.
    if not os.path.exists(path):
        return
    text = open(path).read()
    if "apply plugin: 'com.google.gms.google-services'" in text:
        return
    open(path, "a").write(APPLY_PLUGIN_LINE)
    print("[p4a_hook] Applied google-services plugin in", path)


def _copy_google_services_json(dist_dir):
    if not os.path.exists(GOOGLE_SERVICES_JSON):
        print("[p4a_hook] WARNING: google-services.json not found at",
              GOOGLE_SERVICES_JSON, "-- Firebase will fail to initialize.")
        return
    dest = os.path.join(dist_dir, "google-services.json")
    shutil.copy(GOOGLE_SERVICES_JSON, dest)
    print("[p4a_hook] Copied google-services.json to", dest)


def before_apk_build(build):
    dist_dir = _find_dist_dir(build)
    if not dist_dir:
        print("[p4a_hook] WARNING: could not locate the generated Android "
              "project directory -- Firebase will not be wired in. See the "
              "MANUAL FALLBACK note in p4a_hook.py.")
        return
    _copy_google_services_json(dist_dir)
    _patch_top_level_build_gradle(dist_dir)
    _patch_app_build_gradle(dist_dir)


# Some p4a versions call this hook name instead -- defined as an alias so
# whichever one your installed version actually calls, it works.
before_apk_assemble = before_apk_build


# ============================================================
# MANUAL FALLBACK (only needed if this hook doesn't fire, or throws)
# ============================================================
# 1. Run your build once (it may fail at the Firebase step, that's fine).
# 2. Find the generated project folder -- something like:
#      .buildozer/android/platform/build-<arch>/dists/<appname>/
#    It contains build.gradle and AndroidManifest.xml.
# 3. Copy your google-services.json into that exact folder.
# 4. Open build.gradle there and add, inside the existing
#    `dependencies { ... }` block near the top of the file:
#      classpath 'com.google.gms:google-services:4.4.2'
# 5. At the very end of that same build.gradle file, add a new line:
#      apply plugin: 'com.google.gms.google-services'
# 6. Re-run the build WITHOUT `buildozer android clean` (clean wipes this
#    folder and you'd have to redo steps 3-5 every time).
