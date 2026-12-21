#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only Linux host check. Does not download, extract or execute tools."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import sys

# Google's Linux row for exactly this file; do not follow "latest" to another artifact.
# https://developer.android.com/studio/#command-line-tools-only
CLI_NAME = "commandlinetools-linux-15859902_latest.zip"
CLI_SHA256 = "4e4c464f145a7512b57d088ac6c278c03c9eea610886b35a5e0804e74eedf583"
MAX_ARCHIVE = 256 * 1024 * 1024
MAX_PROPERTIES = 16 * 1024
# API, NDK, Build Tools and CMake coordinates requested by the existing SafeGram ARM64 CI.
PACKAGES = (
    ("Android SDK 36", "platforms/android-36", "AndroidVersion.ApiLevel", {"36", "36.0"}, ("android.jar",), ()),
    ("Android SDK 37.0", "platforms/android-37.0", "AndroidVersion.ApiLevel", {"37", "37.0"}, ("android.jar",), ()),
    ("Android Build Tools", "build-tools/36.0.0", "Pkg.Revision", {"36.0.0"}, (), ("aapt2", "apksigner")),
    ("Android NDK", "ndk/29.0.14206865", "Pkg.Revision", {"29.0.14206865"}, (),
     ("toolchains/llvm/prebuilt/linux-x86_64/bin/clang",)),
    ("Android CMake", "cmake/4.1.2", "Pkg.Revision", {"4.1.2"}, (), ("bin/cmake",)),
)


class VerificationError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def verify_cli(archive):
    try:
        require(not archive.is_symlink() and archive.is_file(), "Expected a regular Google CLI archive.")
        with archive.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            require(0 < size <= MAX_ARCHIVE, "CLI archive size is out of bounds.")
            digest = hashlib.sha256()
            remaining = size
            while remaining:
                block = stream.read(min(remaining, 1024 * 1024))
                require(bool(block), "CLI archive changed while being read.")
                digest.update(block)
                remaining -= len(block)
            require(not stream.read(1), "CLI archive changed while being read.")
        require(digest.hexdigest() == CLI_SHA256, "CLI archive does not match Google's pinned SHA-256.")
    except OSError:
        raise VerificationError("CLI archive could not be read.") from None


def sdk_file(root, rel, executable, label):
    try:
        path = (root / rel).resolve(strict=True)
        require(path.is_relative_to(root), f"{label}: required file resolves outside the selected SDK.")
        require(path.is_file() and path.stat().st_size > 0, f"{label}: required file is missing.")
        if executable:
            require(os.access(path, os.X_OK), f"{label}: required binary is not executable.")
        return path
    except (OSError, RuntimeError):
        raise VerificationError(f"{label}: required file could not be resolved.") from None


def read_version(properties, key, label):
    try:
        with properties.open("rb") as stream:
            raw = stream.read(MAX_PROPERTIES + 1)
        require(len(raw) <= MAX_PROPERTIES, f"{label}: package metadata is too large.")
        field = re.compile(r"\s*" + re.escape(key) + r"\s*=\s*([^\s#]+)\s*")
        values = []
        for line in raw.decode("utf-8").splitlines():
            match = field.fullmatch(line)
            if match is not None:
                values.append(match.group(1))
        require(len(values) == 1, f"{label}: required package metadata is missing or duplicated.")
        return values[0]
    except (OSError, UnicodeError):
        raise VerificationError(f"{label}: package metadata could not be read.") from None


def verify_sdk(sdk_root):
    try:
        root = sdk_root.resolve(strict=True)
        require(root.is_dir(), "SDK root is not a directory.")
    except (OSError, RuntimeError):
        raise VerificationError("SDK root could not be resolved.") from None
    for label, rel, key, accepted, data, executable in PACKAGES:
        path = Path(rel)
        properties = sdk_file(root, path / "source.properties", False, label)
        require(read_version(properties, key, label) in accepted, f"{label}: package version does not match SafeGram CI.")
        for name in data:
            sdk_file(root, path / name, False, label)
        for name in executable:
            sdk_file(root, path / name, True, label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli-archive", type=Path, help=f"local copy of Google's {CLI_NAME}")
    parser.add_argument("--sdk-root", type=Path, help="installed Linux SDK root; checks locations and package metadata")
    args = parser.parse_args()
    if args.cli_archive is None and args.sdk_root is None:
        parser.error("provide --cli-archive, --sdk-root, or both")
    results = []
    try:
        if args.cli_archive is not None:
            verify_cli(args.cli_archive)
            results.append("Google Linux command-line tools archive: pinned SHA-256 matches.")
        if args.sdk_root is not None:
            verify_sdk(args.sdk_root)
            results.append("Installed SDK: expected package metadata, file locations and executable flags match.")
    except VerificationError as error:
        print(str(error), file=sys.stderr)
        return 1
    print("\n".join(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
