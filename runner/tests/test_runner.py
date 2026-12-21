# SPDX-License-Identifier: GPL-3.0-or-later
"""Run from any directory with Python 3.12 and a JDK on PATH."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src/main/python"))
from profile_check import check


def main():
    src = root / "src/main/java/io/safegram/runner"
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(["javac", "-d", out, src / "Protocol.java", src / "ProfileCheck.java", src / "Diagnostics.java",
                        root / "tests/RunnerTest.java"], check=True)
        lines = subprocess.check_output(["java", "-cp", out, "io.safegram.runner.RunnerTest"],
                                        text=True).splitlines()
    if len(lines) != 99:
        raise AssertionError("incomplete matrix")
    for line in lines:
        name, login, http, result = line.split(",")
        name = None if name == "null" else name
        login, http = int(login), int(http)
        expected = (name == "") + 2 * (login == 0) + 4 * (http in range(200) or http >= 400)
        if check(name, login, http) != expected or int(result) != expected:
            raise AssertionError(line)
    print(f"Runner protocol checks and {len(lines)} Python/Java cases passed.")


if __name__ == "__main__":
    main()
