# SPDX-License-Identifier: GPL-3.0-or-later
import pathlib
import sys
import unittest

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "python"))
from safegram_entry import run, run_extera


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

    def test_extera(self):
        example = (root.parent / "examples/Local-Settings.plugin").read_text(encoding="utf-8")
        result = run_extera(example)
        self.assertIn("Включено · вкл", result)
        self.assertIn("Стиль · Тёмный", result)
        self.assertNotIn("Плагин не применён", result)
        for source in (
            "import os\n" + example,
            example.replace("self.log(", "self.hook_all_methods("),
            example.replace("self.log(", "self.get_private_field("),
            example.replace("default=1", "default=200"),
            example + "\nprint('outside')",
            example.replace("self.log(", "self.__class__("),
        ):
            self.assertTrue(run_extera(source).startswith("Плагин не применён"), source)
        self.assertTrue(run_extera("a" * 131073).startswith("Файл слишком большой"))

    def test_extera_static_settings_annotation(self):
        example = (root.parent / "examples/Local-Settings.plugin").read_text(encoding="utf-8")
        typed = "from typing import List, Any\n" + example.replace(
            "def create_settings(self):", "def create_settings(self) -> List[Any]:")
        self.assertIn("Включено · вкл", run_extera(typed))
        self.assertTrue(run_extera(typed.replace("List[Any]", "List[callback()]"))
                        .startswith("Плагин не применён"))
        self.assertTrue(run_extera(typed.replace("List, Any", "List, cast"))
                        .startswith("Плагин не применён"))

    def test_extera_reports_syntax_line_without_source(self):
        for ending in ("\n", "\r\n"):
            self.assertEqual(run_extera(ending.join(("x = 1", "PRIVATE_EXAMPLE = )", ""))),
                "Плагин не применён: ошибка синтаксиса, строка 2.")

    def test_failure(self):
        saved = sys.stdout, sys.stderr
        with self.assertRaises(SyntaxError):
            run("print(")
        with self.assertRaises(RuntimeError):
            run("raise RuntimeError('test')")
        self.assertEqual(saved, (sys.stdout, sys.stderr))


if __name__ == "__main__":
    unittest.main()
