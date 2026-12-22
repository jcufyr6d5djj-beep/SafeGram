#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-only check for AGP's merged manifest and the same variant's BuildConfig.

Pass the generated XML, not a source manifest or a manifest-merger report.
This checks declarations only; it does not build, open, sign or run an APK.
"""
import argparse
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
TOOLS = "{http://schemas.android.com/tools}"
LIMIT = 2 * 1024 * 1024
APPLICATION_LOADER = {".ApplicationLoader", "org.telegram.messenger.ApplicationLoader"}
PRIVATE_WORKERS = {
    "io.safegram.plugins.PluginWorker": ":safegram_plugin",
    "io.safegram.plugins.SafeVisualPluginService": ":safegram_visual_parser",
}
PRIVATE_CALL_COMPONENTS = {
    "org.telegram.ui.VoIPPermissionActivity": "activity",
    "org.telegram.ui.VoIPFeedbackActivity": "activity",
    "org.telegram.messenger.CallReceiver": "receiver",
    "org.telegram.messenger.voip.VoIPActionsReceiver": "receiver",
    "org.telegram.messenger.voip.VoIPMediaButtonReceiver": "receiver",
    "org.telegram.messenger.voip.VoIPService": "service",
}
TELECOM_SERVICE = "org.telegram.messenger.voip.TelegramConnectionService"
TELECOM_PERMISSION = "android.permission.BIND_TELECOM_CONNECTION_SERVICE"
BUNDLED_CHECKER = "io.safegram.runner.CheckService"
RETIRED = {"FilesMigrationService", "HookInitProvider", "PluginAnalyzerService",
           "PluginWorker$Client"}
PACKAGE_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)+")


class VerificationError(Exception):
    """Only fixed diagnostics are reported; never echo declaration contents."""


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def read_input(path, label):
    try:
        with path.open("rb") as stream:
            raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT, f"{label} is too large.")
        return raw.decode("utf-8")
    except (OSError, UnicodeError):
        raise VerificationError(f"{label} is not readable UTF-8.") from None


def read_manifest(path):
    raw = read_input(path, "Merged manifest")
    require("<!DOCTYPE" not in raw and "<!ENTITY" not in raw, "Merged manifest contains unsupported declarations.")
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        raise VerificationError("Merged manifest XML is invalid.") from None


def resolved_name(name, package):
    if name.startswith("."):
        return package + name
    return package + "." + name if name and "." not in name else name


def check_manifest(tree):
    package = tree.get("package", "")
    require(tree.tag == "manifest" and PACKAGE_RE.fullmatch(package),
            "Expected an AGP merged AndroidManifest.xml with its resolved package.")
    require(not tree.get(ANDROID + "sharedUserId"), "Merged manifest must not request a shared UID.")
    apps = tree.findall("./application")
    require(len(apps) == 1, "Merged manifest must declare one application.")
    app = apps[0]
    require(app.get(ANDROID + "name") in APPLICATION_LOADER, "Unexpected application bootstrap class.")
    require(app.get(ANDROID + "allowBackup") == "false", "App backups must be disabled.")
    require(app.get(ANDROID + "fullBackupContent") == "@xml/safegram_no_backup",
            "Merged manifest must retain SafeGram's legacy backup rules.")
    require(app.get(ANDROID + "dataExtractionRules") == "@xml/safegram_no_transfer",
            "Merged manifest must retain SafeGram's Android 12+ extraction rules.")
    require(app.get(ANDROID + "debuggable", "false") == "false", "This variant must not be debuggable.")
    require(app.get(ANDROID + "testOnly", "false") == "false", "Test-only builds are not distributable.")

    # Until an independently reviewed vehicle integration exists, it must not be exported
    # (or declared at all). Check the merged result, including transitive manifests.
    for node in tree.iter():
        name = node.get(ANDROID + "name", "").lower()
        require(not (name.startswith(("androidx.car.", "com.google.android.gms.car."))
                     or name.endswith(".telegramcarappservice")),
                "Vehicle integration is disabled for this release.")

    processes = set(PRIVATE_WORKERS.values())
    processes |= {package + suffix for suffix in processes}
    components = {"service", "provider", "activity", "activity-alias", "receiver"}
    by_name = {}
    call_components = set()
    for component in app:
        if component.tag not in components:
            continue
        raw_name = component.get(ANDROID + "name", "")
        name = resolved_name(raw_name, package)
        leaf = name.rsplit(".", 1)[-1]
        require(leaf not in RETIRED, "A retired migration or plugin component is present.")
        # Check the actual merged names, including activity aliases supplied by overlays.
        if component.tag == "activity-alias":
            target = resolved_name(component.get(ANDROID + "targetActivity", ""), package)
            if target in PRIVATE_CALL_COMPONENTS:
                require(component.get(ANDROID + "exported") == "false",
                        "An alias exposes a private call screen.")
        if name in PRIVATE_CALL_COMPONENTS or name == TELECOM_SERVICE:
            require(name not in call_components and component.get(TOOLS + "node") is None,
                    "A call component is duplicated or carries a merge directive.")
            call_components.add(name)
            if name == TELECOM_SERVICE:
                require(component.tag == "service" and component.get(ANDROID + "exported") == "true"
                        and component.get(ANDROID + "permission") == TELECOM_PERMISSION,
                        "Android Telecom must retain its platform binding permission.")
                require(any(action.get(ANDROID + "name") == "android.telecom.ConnectionService"
                            for action in component.findall("./intent-filter/action")),
                        "The Android Telecom service must retain its platform binding action.")
            else:
                require(component.tag == PRIVATE_CALL_COMPONENTS[name]
                        and component.get(ANDROID + "exported") == "false",
                        "Internal call components must be explicitly private.")
        if component.get(ANDROID + "process") in processes:
            require(name in PRIVATE_WORKERS and component.tag == "service",
                    "An unexpected component shares a plugin worker process.")
        if name in PRIVATE_WORKERS or name == BUNDLED_CHECKER:
            require(name not in by_name and component.tag == "service" and component.get(TOOLS + "node") is None,
                    "A plugin service is duplicated or still carries a merge directive.")
            require(component.get(ANDROID + "exported") == "false", "Plugin services must be explicitly private.")
            require(component.find("./intent-filter") is None, "Plugin services must not be implicit intent targets.")
            by_name[name] = component
    require(call_components == set(PRIVATE_CALL_COMPONENTS) | {TELECOM_SERVICE},
            "An expected call component is missing or renamed.")
    require(set(by_name) == set(PRIVATE_WORKERS) | {BUNDLED_CHECKER}, "An expected plugin service is missing.")
    for name, process in PRIVATE_WORKERS.items():
        service = by_name[name]
        require(service.get(ANDROID + "isolatedProcess") == "true", "Plugin workers must use isolated UIDs.")
        require(service.get(ANDROID + "process") in {process, package + process},
                "Plugin workers must keep their separate declared processes.")
    checker = by_name[BUNDLED_CHECKER]
    require(checker.get(ANDROID + "isolatedProcess", "false") == "false"
            and not checker.get(ANDROID + "process"), "Bundled diagnostics must remain in the private app process.")
    return package


def check_build_config(text, package):
    # Only project-selected public fields are inspected. Never format the text or their values into errors.
    app_id = re.findall(r'^\s*public\s+static\s+final\s+String\s+APPLICATION_ID\s*=\s*"([^"\n]*)"\s*;', text, re.M)
    require(app_id == [package], "BuildConfig and the merged manifest must belong to the same application ID.")
    channel = re.findall(
        r"^\s*public\s+static\s+final\s+(\w+)\s+SAFEGRAM_PLUGIN_CHANNEL_ID\s*=\s*([^;\n]+);",
        text, re.M)
    require(len(channel) == 1 and channel[0][0] == "long"
            and re.fullmatch(r"(?:0|[1-9][0-9]{0,17})[lL]", channel[0][1].strip()),
            "BuildConfig must declare the pinned channel as a single non-negative long.")


    debug = re.findall(r"^\s*public\s+static\s+final\s+boolean\s+DEBUG_VERSION\s*=\s*([^;\n]+);", text, re.M)
    require([value.strip() for value in debug] == ["false"],
            "The distributed BuildConfig must disable the test-only flag.")


def check_updater(text):
    declarations = re.findall(
        r"^\s*public\s+static\s+final\s+boolean\s+SAFEGRAM_UPSTREAM_UPDATER\s*=\s*(\w+)\s*;",
        text, re.M)
    require(declarations == ["false"], "The retired upstream updater must remain disabled in BuildVars.")
    debug = re.findall(r"^\s*public\s+static\s+boolean\s+DEBUG_VERSION\s*=\s*([^;\n]+);", text, re.M)
    private = re.findall(r"^\s*public\s+static\s+boolean\s+DEBUG_PRIVATE_VERSION\s*=\s*([^;\n]+);", text, re.M)
    require([value.strip() for value in debug] == ["BuildConfig.DEBUG_VERSION"]
            and [value.strip() for value in private] == ["false"],
            "Distributed BuildVars must honor the disabled debug flag.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path, help="AGP merged AndroidManifest.xml")
    parser.add_argument("--build-config", required=True, type=Path, help="generated BuildConfig.java for that variant")
    parser.add_argument("--build-vars", required=True, type=Path, help="SafeGram source BuildVars.java")
    args = parser.parse_args()
    try:
        package = check_manifest(read_manifest(args.manifest))
        check_build_config(read_input(args.build_config, "BuildConfig"), package)
        check_updater(read_input(args.build_vars, "BuildVars"))
    except VerificationError as error:
        print(str(error), file=sys.stderr)
        return 1
    print("Release declaration checks passed (manifest, BuildConfig and upstream updater flag).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
