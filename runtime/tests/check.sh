#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
src="${1:-$root/SafeGram-src}/TMessagesProj/src/main"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
p="$src/java/io/safegram/plugins"
javac -d "$out" "$p"/{PluginProgram,SafeDexEnvelope,SafeVisualPolicy,SafePluginReview,SafeHookPolicy,SafeAbilityPolicy,SafeDraftTools,SafeVisualCapabilities}.java \
    "$src/java/io/safegram/SafeGramOwnerIdentity.java" "$root/runtime/tests/PluginProgramTest.java"
args=("$root/examples/Hello.py")
if [[ -n "${ANDROID_HOME:-}" && -x "$ANDROID_HOME/build-tools/36.0.0/d8" && -f "$ANDROID_HOME/platforms/android-36/android.jar" ]]; then
    android="$ANDROID_HOME/platforms/android-36/android.jar"
    mkdir "$out/dex" "$out/aidl"
    tools="$ANDROID_HOME/build-tools/36.0.0"
    for interface in IPluginOutput IPluginWorker; do
        "$tools/aidl" -I"$src/aidl" -o"$out/aidl" "$src/aidl/io/safegram/plugins/$interface.aidl"
    done
    javac -cp "$android" -d "$out" "$out/aidl/io/safegram/plugins/"*.java
    javac -cp "$android" -d "$out" "$root/examples/Entry.java"
    "$ANDROID_HOME/build-tools/36.0.0/d8" --lib "$android" --min-api 28 --output "$out/dex" "$out/safegram/plugin/Entry.class"
    args+=("$out/dex/classes.dex")
else
    echo 'Android SDK 36 unavailable. Skipping D8 sample.'
fi
java -ea -cp "$out" io.safegram.plugins.PluginProgramTest "${args[@]}"
python3 -B "$root/runtime/tests/test_entry.py"
python3 -B "$root/runner/tests/test_runner.py"
