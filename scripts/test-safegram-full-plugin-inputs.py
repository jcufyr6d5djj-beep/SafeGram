# SPDX-License-Identifier: GPL-3.0-or-later
import os
from pathlib import Path
import tempfile
import unittest
import safegram_full_plugin_inputs as v


class SourceParity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = Path(self.tmp.name)
        self.full = self.src / "full" / v.SUBPATH
        self.lite = self.src / "lite" / v.SUBPATH
        for base in (self.full, self.lite):
            (base/"ui").mkdir(parents=True)
            (base/"ui/PluginsActivity.kt").write_text("class PluginsActivity")
            (base/"PluginsController.kt").write_text("class PluginsController")

    def test_exact(self):
        self.assertEqual(v.verify(self.src), 2)

    def test_stale_same_size(self):
        (self.full/"ui/PluginsActivity.kt").write_text("class PluginsActivitZ")
        with self.assertRaisesRegex(v.InputError, r"ui/PluginsActivity\.kt"):
            v.verify(self.src)

    def test_extra_file(self):
        (self.full/"Obsolete.java").write_text("class Obsolete {}")
        with self.assertRaises(v.InputError):
            v.verify(self.src)

    def test_missing_on_both_sides(self):
        for base in (self.lite, self.full):
            (base/"PluginsController.kt").unlink()
        with self.assertRaises(v.InputError):
            v.verify(self.src)

    def test_missing_optional(self):
        (self.lite/"Optional.java").write_text("class Optional {}")
        with self.assertRaises(v.InputError):
            v.verify(self.src)

    def test_special_files(self):
        path = self.full/"placeholder"
        path.symlink_to(self.lite/"PluginsController.kt")
        with self.assertRaises(v.InputError):
            v.verify(self.src)
        path.unlink()
        os.mkfifo(path)
        with self.assertRaises(v.InputError):
            v.verify(self.src)


if __name__ == "__main__":
    unittest.main()
