#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise verifier gates on inert host files, not on an SDK installation."""
import hashlib
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("verify-android-toolchain.py")
CHECK = runpy.run_path(str(SCRIPT))
Error = CHECK["VerificationError"]


class ToolchainPreflightTest(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name) / "sdk"
        self.root.mkdir()
        for _, name, key, versions, data, binaries in CHECK["PACKAGES"]:
            pkg = self.root / name
            pkg.mkdir(parents=True)
            (pkg / "source.properties").write_text(f"# fixture\n{key} = {sorted(versions)[0]}\n", encoding="utf-8")
            for path in data + binaries:
                target = pkg / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"inert fixture")
                if path in binaries:
                    target.chmod(0o700)
        self.cli = Path(self.work.name) / "archive.zip"
        self.cli.write_bytes(b"not installed, unpacked or executed")

    def test_installed_fixture(self):
        CHECK["verify_sdk"](self.root)

    def test_missing_ndk(self):
        (self.root / "ndk/29.0.14206865/source.properties").unlink()
        with self.assertRaises(Error):
            CHECK["verify_sdk"](self.root)

    def test_mismatched_build_tools_revision(self):
        p = self.root / "build-tools/36.0.0/source.properties"
        p.write_text("Pkg.Revision = 36.0.1\n", encoding="utf-8")
        with self.assertRaises(Error):
            CHECK["verify_sdk"](self.root)

    def test_duplicate_cmake_revision(self):
        p = self.root / "cmake/4.1.2/source.properties"
        p.write_text("Pkg.Revision=4.1.2\nPkg.Revision=4.1.2\n", encoding="utf-8")
        with self.assertRaises(Error):
            CHECK["verify_sdk"](self.root)

    def test_missing_platform_jar(self):
        (self.root / "platforms/android-37.0/android.jar").unlink()
        with self.assertRaises(Error):
            CHECK["verify_sdk"](self.root)

    def test_nonexecutable_compiler(self):
        p = self.root / "ndk/29.0.14206865/toolchains/llvm/prebuilt/linux-x86_64/bin/clang"
        p.chmod(0o600)
        with self.assertRaises(Error):
            CHECK["verify_sdk"](self.root)

    def test_relative_tool_link_inside_sdk(self):
        tool = self.root / "cmake/4.1.2/bin/cmake"
        local = tool.with_name("cmake-fixture")
        tool.rename(local)
        tool.symlink_to(local.name)
        CHECK["verify_sdk"](self.root)

    def test_unrelated_file_outside_sdk_not_accepted(self):
        p = self.root / "platforms/android-37.0/android.jar"
        p.unlink()
        p.symlink_to(self.cli)
        with self.assertRaises(Error):
            CHECK["verify_sdk"](self.root)

    def test_cli_digest_mismatch(self):
        with self.assertRaises(Error):
            CHECK["verify_cli"](self.cli)

    def test_cli_digest_success_with_test_only_fingerprint(self):
        verifier = CHECK["verify_cli"]
        with patch.dict(verifier.__globals__, CLI_SHA256=hashlib.sha256(self.cli.read_bytes()).hexdigest()):
            verifier(self.cli)

    def test_archive_symlink_not_accepted(self):
        link = self.cli.with_name("unverified-link")
        link.symlink_to(self.cli)
        with self.assertRaises(Error):
            CHECK["verify_cli"](link)

    def test_cli_outputs_only_fixed_diagnostic(self):
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--cli-archive", str(self.cli), "--sdk-root", str(self.root)],
            capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("pinned SHA-256", completed.stderr)
        self.assertNotIn(str(self.root), completed.stdout + completed.stderr)
        self.assertNotIn("executable flags match", completed.stdout)


if __name__ == "__main__":
    unittest.main()
