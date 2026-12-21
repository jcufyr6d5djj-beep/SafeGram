# Secured host preflight for Android tools

This optional host check does not run Android tools, contact a download server,
build/sign an APK, or publish an artifact. It is not wired into the existing workflows.

1. Before extracting a previously downloaded official Linux archive, run:
   `python3 scripts/verify-android-toolchain.py --cli-archive /path/to/commandlinetools-linux-15859902_latest.zip`
2. For an SDK already installed on a Linux x86-64 runner, run:
   `python3 scripts/verify-android-toolchain.py --sdk-root /path/to/android-sdk`

The archive's pinned SHA-256 matches the
[official Google command-line tools table](https://developer.android.com/studio/#command-line-tools-only).
The SDK mode checks the layout and reported package versions for the packages
selected by SafeGram's existing CI. That mode does **not** verify every installed byte,
validate a signing certificate, or prove which executable Gradle will choose. In the
existing workflow, a preinstalled SDK manager is trusted by the workflow and the
archive integrity check applies only to the downloaded fallback. Also, the project
currently allows a CMake version range; this check is not a CMake selection change.

The [official NDK r29 archive entry](https://github.com/android/ndk/wiki/Unsupported-Downloads#r29)
lists the existing revision and a legacy SHA-1 checksum. It is not accepted as
strong verification of the installed NDK. This preflight does not change any
toolchain versions, build settings, credentials, signing configuration, or workflows.

Host fixtures: `python3 scripts/test-android-toolchain-preflight.py`.
