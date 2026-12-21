# SPDX-License-Identifier: GPL-3.0-or-later
import pathlib
import sys
import unittest

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "python"))
from safegram_entry import run


class ScriptTests(unittest.TestCase):
    def test_example(self):
        example = (root.parent / "examples/Hello.py").read_text(encoding="utf-8")
        self.assertEqual(run(example), "Python · изолированный процесс\n")

        class SampleClient:
            def getPackageName(self):
                return "test.client"

        self.assertEqual(run(example, SampleClient()), "Python · test.client\n")

    def test_limits_and_encoding(self):
        self.assertEqual(run("\ufeffprint('🟠' * 3000)"), "🟠" * 2048)
        self.assertEqual(run("x = 4"), "")
        self.assertEqual(run("print(__name__, 'Привет')"), "__main__ Привет\n")

    def test_no_reuse(self):
        run("flag = 17")
        with self.assertRaises(NameError):
            run("print(flag)")

    def test_failure(self):
        saved = sys.stdout, sys.stderr
        with self.assertRaises(SyntaxError):
            run("print(")
        with self.assertRaises(RuntimeError):
            run("raise RuntimeError('test')")
        self.assertEqual(saved, (sys.stdout, sys.stderr))


if __name__ == "__main__":
    unittest.main()
