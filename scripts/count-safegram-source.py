#!/usr/bin/env python3
"""Count net Android application source growth in ordered SafeGram overlay patches."""
from pathlib import Path
from argparse import ArgumentParser
import re

SOURCE = re.compile(r"(?:TMessagesProj/src/(?:main|lite|full|safeFull)/java/|runtime/(?:java|python)/).+\.(?:java|kt|py)$")
FILE = re.compile(r"^(---|\+\+\+) [ab]/([^\t\n]+)(?:\t.*)?$")
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")

def count(path):
    old = new = ""
    reading = False
    add = delete = 0
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not reading:
                m = FILE.match(line)
                if line.startswith("--- "):
                    old, new = (m[2] if m else ""), ""
                elif line.startswith("+++ "):
                    new = m[2] if m else ""
                else:
                    h = HUNK.match(line)
                    if h:
                        left, right = (int(x or 1) for x in h.groups())
                        reading = left != 0 or right != 0
                continue
            marker = line[:1]
            if marker == "+":
                right -= 1
                add += bool(SOURCE.fullmatch(new))
            elif marker == "-":
                left -= 1
                delete += bool(SOURCE.fullmatch(old))
            elif marker == " ":
                left -= 1
                right -= 1
            elif marker != "\\":
                raise ValueError(f"{path}: malformed patch")
            if left < 0 or right < 0:
                raise ValueError(f"{path}: malformed hunk counts")
            reading = left != 0 or right != 0
    if reading:
        raise ValueError(f"{path}: incomplete patch")
    return add, delete

def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("patches", type=Path, nargs="+", help="Pass each applied patch once, in order")
    args = cli.parse_args()
    paths = {path.resolve(): path for path in args.patches}
    if len(paths) != len(args.patches):
        cli.error("pass each patch once")
    plus = minus = 0
    try:
        for p in paths.values():
            a, d = count(p)
            plus += a
            minus += d
            print(f"{p.name}: +{a}/-{d}, net {a-d:+d}")
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    print(f"Total: +{plus}/-{minus}, net {plus-minus:+d}")

if __name__ == "__main__":
    main()
