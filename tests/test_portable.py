import unittest
from pathlib import Path
import runpy

validate = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "portable.py"))["validate_text"]


class PortableText(unittest.TestCase):
    def reject(self, *samples):
        for text in samples:
            with self.subTest(text=text):
                with self.assertRaises(ValueError) as caught:
                    validate(text)
                self.assertNotIn("sensitive", str(caught.exception))

    def test_drive(self):
        self.reject(r"see D:\sensitive\x", "see c:/sensitive", "file:///F:/sensitive")

    def test_home(self):
        self.reject("(/Users/sensitive/a)", "x\n/home/sensitive", "/root/sensitive")

    def test_unc(self):
        self.reject(r"\\server\sensitive", r"path: `\\srv01\sensitive\a`")

    def test_urls(self):
        for s in ("https://example.org/home/page", "https://x/Users/doc", "https://example.org/root/a"):
            self.assertIsNone(validate(s))

    def test_relative(self):
        for s in ("docs/home/help.md", "./Users/name", "../root/a", "C:relative", "", "пример"):
            self.assertIsNone(validate(s))

    def test_stress(self):
        self.reject("x" * 100000 + "\n[link](file:///home/sensitive/a)", "https://x/home/a and /home/sensitive/b", "abc\n`Z:/sensitive`")

    def test_link_boundaries(self):
        self.assertIsNone(validate("https://example.org/a(b)/Users/alice"))
        self.reject("https://example.org,C:/sensitive", "file://localhost/home/sensitive")
