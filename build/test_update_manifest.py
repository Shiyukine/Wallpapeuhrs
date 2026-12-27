import os
import tempfile
import unittest

import update_manifest as um

SOURCE = 'static string versionName = "v1.2.24";\r\n        static int versionNumber = 77;\r\n'
LIVE = "76 [|] v1.2.23\n- Réglage d'un problème"


class ReadVersion(unittest.TestCase):
    def test_reads_name_and_number(self):
        self.assertEqual(um.read_version(SOURCE), ("v1.2.24", 77))

    def test_name_with_suffix(self):
        self.assertEqual(um.read_version(SOURCE.replace("1.2.24", "1.2.24-1")), ("v1.2.24-1", 77))

    def test_real_file(self):
        with open(um.UPDATE_CS, encoding="utf-8-sig") as f:
            name, number = um.read_version(f.read())
        self.assertRegex(name, r"^v\d+\.\d+\.\d+(-[\w.]+)?$")
        self.assertGreaterEqual(number, 77)

    def test_missing_version(self):
        with self.assertRaises(ValueError):
            um.read_version("nothing here")


class MakeManifest(unittest.TestCase):
    def test_same_format_as_the_live_one(self):
        self.assertEqual(um.make_manifest("v1.2.23", 76, "- Réglage d'un problème"), LIVE)

    def test_github_line_endings_and_outer_blank_lines(self):
        self.assertEqual(um.make_manifest("v1.2.24", 77, "\r\n- a\r\n- b\r\n\r\n"), "77 [|] v1.2.24\n- a\n- b")

    def test_empty_notes(self):
        for notes in ("", " \r\n "):
            with self.assertRaises(ValueError):
                um.make_manifest("v1.2.24", 77, notes)

    def test_notes_the_app_would_cut(self):
        with self.assertRaises(ValueError):
            um.make_manifest("v1.2.24", 77, "- a [|] b")

    def test_notes_php_would_run(self):
        with self.assertRaises(ValueError):
            um.make_manifest("v1.2.24", 77, "- a <?php b")


class CheckLive(unittest.TestCase):
    def test_newer(self):
        um.check_live("v1.2.24", 77, LIVE)

    def test_suffix_needs_its_own_number(self):
        live = um.make_manifest("v1.2.24", 77, "- a")
        um.check_live("v1.2.24-1", 78, live)
        with self.assertRaises(ValueError):
            um.check_live("v1.2.24-1", 77, live)

    def test_same_release_again(self):
        um.check_live("v1.2.23", 76, LIVE)

    def test_number_not_raised(self):
        with self.assertRaises(ValueError):
            um.check_live("v1.2.24", 76, LIVE)

    def test_older(self):
        with self.assertRaises(ValueError):
            um.check_live("v1.2.22", 75, LIVE)

    def test_unreadable_live_manifest(self):
        with self.assertRaises(ValueError):
            um.check_live("v1.2.24", 77, "<html>error</html>")


class CheckTag(unittest.TestCase):
    def test_match(self):
        um.check_tag("v1.2.24", "v1.2.24")

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            um.check_tag("v1.2.24", "v1.2.25")


class TagVersion(unittest.TestCase):
    def test_same_name(self):
        self.assertEqual(um.tag_version("v1.2.24", "v1.2.24"), "1.2.24")

    def test_suffix(self):
        for tag in ("v1.2.24-1", "v1.2.24-test.1"):
            self.assertEqual(um.tag_version("v1.2.24", tag), tag[1:])

    def test_other_version(self):
        for tag in ("v1.2.25", "v1.2.25-1", "v1.2.240", "v1.2.24-"):
            with self.assertRaises(ValueError):
                um.tag_version("v1.2.24", tag)


class WriteManifest(unittest.TestCase):
    def test_utf8_without_bom_and_unix_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "update.php")
            um.write_manifest(path, LIVE)
            with open(path, "rb") as f:
                self.assertEqual(f.read(), LIVE.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
