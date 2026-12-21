# SPDX-License-Identifier: GPL-3.0-or-later
"""One explicitly selected UTF-8 script per worker. Android supplies the isolation."""

import sys


class _Output:
    def __init__(self):
        self.text = ""

    def write(self, value):
        self.text += value[:2048 - len(self.text)]
        return len(value)

    def flush(self):
        pass


def run(source, client=None):
    output = _Output()
    saved = sys.stdout, sys.stderr
    try:
        sys.stdout = sys.stderr = output
        scope = {"__name__": "__main__", "client": client}
        exec(compile(source.removeprefix("\ufeff"), "<SafeGram>", "exec"), scope)
        return output.text
    finally:
        sys.stdout, sys.stderr = saved
