#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check release-gate behavior using text-only Android declaration fixtures."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT = Path(__file__).with_name("verify-release-declarations.py")
CHECK = runpy.run_path(str(SCRIPT))
ANDROID = CHECK["ANDROID"]
PACKAGE = "example.safegram"
WORKER = "io.safegram.plugins.PluginWorker"
PARSER = "io.safegram.plugins.SafeVisualPluginService"
CHECKER = "io.safegram.runner.CheckService"
VARIANT = f"""<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{PACKAGE}">
  <application android:name="org.telegram.messenger.ApplicationLoader" android:allowBackup="false" android:debuggable="false"
      android:fullBackupContent="@xml/safegram_no_backup" android:dataExtractionRules="@xml/safegram_no_transfer">
    <service android:name="{WORKER}" android:isolatedProcess="true" android:exported="false" android:process=":safegram_plugin" />
    <service android:name="{PARSER}" android:isolatedProcess="true" android:exported="false" android:process=":safegram_visual_parser" />
    <service android:name="{CHECKER}" android:exported="false" />
    <activity android:name="org.telegram.ui.VoIPPermissionActivity" android:exported="false" />
    <activity android:name="org.telegram.ui.VoIPFeedbackActivity" android:exported="false" />
    <receiver android:name="org.telegram.messenger.CallReceiver" android:exported="false" />
    <receiver android:name="org.telegram.messenger.voip.VoIPActionsReceiver" android:exported="false" />
    <receiver android:name="org.telegram.messenger.voip.VoIPMediaButtonReceiver" android:exported="false" />
    <service android:name="org.telegram.messenger.voip.VoIPService" android:exported="false" />
    <service android:name="org.telegram.messenger.voip.TelegramConnectionService" android:exported="true"
        android:permission="android.permission.BIND_TELECOM_CONNECTION_SERVICE">
      <intent-filter><action android:name="android.telecom.ConnectionService" /></intent-filter>
    </service>
  </application>
</manifest>"""
CONFIG = f"""package example;
public final class BuildConfig {{
    public static final String APPLICATION_ID = "{PACKAGE}";
    public static final long SAFEGRAM_PLUGIN_CHANNEL_ID = 42L;
    public static final boolean DEBUG_VERSION = false;
}}
"""
UPDATER = ("public static final boolean SAFEGRAM_UPSTREAM_UPDATER = false;\n"
           "public static boolean DEBUG_VERSION = BuildConfig.DEBUG_VERSION;\n"
           "public static boolean DEBUG_PRIVATE_VERSION = false;\n")


class ReleaseDeclarationsTest(unittest.TestCase):
    def setUp(self):
        self.tree = ET.fromstring(VARIANT)
        self.app = self.tree.find("application")

    def service(self, name):
        return next(node for node in self.app.findall("service") if node.get(ANDROID + "name") == name)

    def reject(self, operation, *args):
        with self.assertRaises(CHECK["VerificationError"]):
            CHECK[operation](*args)

    def test_current_public_shape(self):
        self.assertEqual(CHECK["check_manifest"](self.tree), PACKAGE)
        CHECK["check_build_config"](CONFIG, PACKAGE)
        CHECK["check_build_config"](CONFIG.replace("42L", "0L"), PACKAGE)
        CHECK["check_updater"](UPDATER)

    def test_expanded_worker_process_names(self):
        self.service(WORKER).set(ANDROID + "process", PACKAGE + ":safegram_plugin")
        self.assertEqual(CHECK["check_manifest"](self.tree), PACKAGE)

    def test_vehicle_integration_must_stay_absent(self):
        for tag, name in (
            ("service", "org.telegram.messenger.car.TelegramCarAppService"),
            ("meta-data", "androidx.car.app.minCarApiLevel"),
            ("meta-data", "com.google.android.gms.car.application"),
        ):
            with self.subTest(tag=tag):
                node = ET.SubElement(self.app, tag, {ANDROID + "name": name})
                self.reject("check_manifest", self.tree)
                self.app.remove(node)
        self.assertEqual(CHECK["check_manifest"](self.tree), PACKAGE)

    def test_call_endpoints_require_explicit_privacy(self):
        for node in self.app:
            if node.get(ANDROID + "name") not in CHECK["PRIVATE_CALL_COMPONENTS"]:
                continue
            with self.subTest(tag=node.tag, name=node.get(ANDROID + "name")):
                node.set(ANDROID + "exported", "true")
                self.reject("check_manifest", self.tree)
                node.attrib.pop(ANDROID + "exported")
                self.reject("check_manifest", self.tree)
                node.set(ANDROID + "exported", "false")

    def test_explicit_activity_alias_cannot_reexport_internal_screen(self):
        alias = ET.SubElement(self.app, "activity-alias", {
            ANDROID + "name": ".CallScreenAlias", ANDROID + "exported": "false",
            ANDROID + "targetActivity": "org.telegram.ui.VoIPFeedbackActivity"})
        self.assertEqual(CHECK["check_manifest"](self.tree), PACKAGE)
        alias.set(ANDROID + "exported", "true")
        self.reject("check_manifest", self.tree)

    def test_platform_telecom_contract(self):
        service = self.service(CHECK["TELECOM_SERVICE"])
        for attr, wrong in (("permission", ""), ("permission", "example.permission.OTHER"), ("exported", "false")):
            with self.subTest(attribute=attr):
                previous = service.get(ANDROID + attr)
                service.set(ANDROID + attr, wrong)
                self.reject("check_manifest", self.tree)
                service.set(ANDROID + attr, previous)
        service.remove(service.find("intent-filter"))
        self.reject("check_manifest", self.tree)

    def test_missing_call_component_fails(self):
        self.app.remove(self.service("org.telegram.messenger.voip.VoIPService"))
        self.reject("check_manifest", self.tree)

    def test_distributed_debug_defaults(self):
        self.app.set(ANDROID + "testOnly", "true")
        self.reject("check_manifest", self.tree)
        self.reject("check_build_config", CONFIG.replace("DEBUG_VERSION = false", "DEBUG_VERSION = true"), PACKAGE)
        self.reject("check_build_config", CONFIG.replace("    public static final boolean DEBUG_VERSION = false;", ""), PACKAGE)
        self.reject("check_updater", UPDATER.replace("BuildConfig.DEBUG_VERSION", "true"))

    def test_missing_worker(self):
        self.app.remove(self.service(WORKER))
        self.reject("check_manifest", self.tree)

    def test_weakened_isolation(self):
        self.service(WORKER).set(ANDROID + "isolatedProcess", "false")
        self.reject("check_manifest", self.tree)

    def test_weakened_privacy(self):
        self.service(PARSER).set(ANDROID + "exported", "true")
        self.reject("check_manifest", self.tree)

    def test_missing_explicit_privacy_flag(self):
        self.service(PARSER).attrib.pop(ANDROID + "exported")
        self.reject("check_manifest", self.tree)

    def test_same_worker_process(self):
        self.service(PARSER).set(ANDROID + "process", ":safegram_plugin")
        self.reject("check_manifest", self.tree)

    def test_extra_component_in_worker(self):
        provider = ET.SubElement(self.app, "provider")
        provider.set(ANDROID + "name", ".UnexpectedProvider")
        provider.set(ANDROID + "process", ":safegram_plugin")
        self.reject("check_manifest", self.tree)

    def test_unexpected_bundled_checker_variant(self):
        self.service(CHECKER).set(ANDROID + "isolatedProcess", "true")
        self.reject("check_manifest", self.tree)

    def test_duplicate_service(self):
        self.app.append(ET.fromstring(ET.tostring(self.service(WORKER))))
        self.reject("check_manifest", self.tree)

    def test_dead_service_cannot_return(self):
        for old in (".FilesMigrationService", "org.telegram.messenger.FilesMigrationService",
                    "com.exteragram.messenger.plugins.analyzer.PluginAnalyzerService", "io.safegram.plugins.PluginWorker$Client"):
            with self.subTest(known_retired_component=True):
                retired = ET.SubElement(self.app, "service", {ANDROID + "name": old})
                self.reject("check_manifest", self.tree)
                self.app.remove(retired)

    def test_dead_hook_provider_cannot_return(self):
        ET.SubElement(self.app, "provider", {ANDROID + "name": "com.exteragram.hook.runtime.HookInitProvider"})
        self.reject("check_manifest", self.tree)

    def test_debug_and_backup_guards(self):
        for attr, value in (("allowBackup", "false"), ("debuggable", "false")):
            self.app.set(ANDROID + attr, "true")
            self.reject("check_manifest", self.tree)
            self.app.set(ANDROID + attr, value)

    def test_both_backup_rule_references_are_explicit(self):
        for attr in ("fullBackupContent", "dataExtractionRules"):
            with self.subTest(attribute=attr):
                previous = self.app.attrib.pop(ANDROID + attr)
                self.reject("check_manifest", self.tree)
                self.app.set(ANDROID + attr, previous)

    def test_unexpected_backup_rule_references_are_not_accepted(self):
        for attr, wrong in (("fullBackupContent", "@xml/safegram_no_transfer"),
                            ("dataExtractionRules", "@xml/unrelated_transfer_rules")):
            with self.subTest(attribute=attr):
                previous = self.app.get(ANDROID + attr)
                self.app.set(ANDROID + attr, wrong)
                self.reject("check_manifest", self.tree)
                self.app.set(ANDROID + attr, previous)

    def test_variant_mismatch(self):
        self.reject("check_build_config", CONFIG, "example.other")

    def test_bad_build_channel_declarations(self):
        for invalid in ('"42"', "-42L", "42", "1000000000000000000L"):
            self.reject("check_build_config", CONFIG.replace("42L", invalid), PACKAGE)
        duplicate = CONFIG + '\npublic static final String SAFEGRAM_PLUGIN_CHANNEL_ID = "fixture";\n'
        self.reject("check_build_config", duplicate, PACKAGE)

    def test_unclear_build_vars(self):
        self.reject("check_updater", UPDATER.replace("false", "true"))
        self.reject("check_updater", UPDATER * 2)

    def test_cli_does_not_print_input_values(self):
        marker = "inert-fixture-marker-not-for-logs"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [root / name for name in ("merged.xml", "BuildConfig.java", "BuildVars.java")]
            config = CONFIG.replace("42L", "malformed") + f'\n// ignored {marker}\n'
            for file, content in zip(paths, (VARIANT, config, UPDATER)):
                file.write_text(content, encoding="utf-8")
            cmd = [sys.executable, str(SCRIPT), "--manifest", str(paths[0]), "--build-config", str(paths[1]),
                   "--build-vars", str(paths[2])]
            failed = subprocess.run(cmd, capture_output=True, text=True, check=False)
            self.assertEqual(failed.returncode, 1)
            self.assertNotIn(marker, failed.stdout + failed.stderr)
            self.assertNotIn(PACKAGE, failed.stdout + failed.stderr)
            paths[1].write_text(CONFIG + f"\n// ignored {marker}\n", encoding="utf-8")
            passed = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertNotIn(marker, passed.stdout + passed.stderr)
            self.assertNotIn(PACKAGE, passed.stdout + passed.stderr)


if __name__ == "__main__":
    unittest.main()
