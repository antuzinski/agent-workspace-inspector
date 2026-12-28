from decimal import Decimal as D
from pathlib import Path
import re
import runpy
import sys
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sync = runpy.run_path(str(ROOT / "scripts/sync-local.py"))
metrics = runpy.run_path(str(ROOT / "harness/tools/product-work/metrics.py"))
Fields = runpy.run_path(str(ROOT / "harness/tools/visual-review-page/serve.py"))["AnswerFields"]


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.files = sync["export"](ROOT / "harness")
        self.key = 'harness/' + sorted(sync['PAYLOAD'])[0]

    def test_documentation_links(self):
        for name in ("README.md", "README.en.md"):
            for target in re.findall(r"\]\(([^)# ]+)", (ROOT / name).read_text(encoding="utf8")):
                if "://" not in target:
                    self.assertTrue((ROOT / target).exists(), (name, target))

    def test_policies(self):
        for key in ("harness/AGENTS.md", "harness/claude/CLAUDE.md"):
            self.assertEqual(self.files[key].decode(), (ROOT / key).read_text(encoding="utf8"))
            self.assertNotIn(b"## GitHub synchronization", self.files[key])

    def test_malformed_skill(self):
        self.key = "harness/skills/sample/SKILL.md"
        valid = b"---\nname: sample\ndescription: Test\n---\n"
        payload = sync["PAYLOAD"]
        payload.add("skills/sample/SKILL.md")
        self.addCleanup(payload.remove, "skills/sample/SKILL.md")
        sync["check_payload"]({**self.files, self.key: valid})
        for data in (b"no metadata", valid + b"[bad](missing.md)", valid + b"/home/private/example"):
            with self.subTest(data=data[:10]), self.assertRaises(ValueError):
                sync["check_payload"]({**self.files, self.key: data})

    def test_private_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            shutil.copytree(ROOT / "harness", source)
            with (source / "AGENTS.md").open("a", encoding="utf8") as policy:
                policy.write("\n## GitHub synchronization\n/home/private/example")
            self.assertEqual(sync["export"](source), self.files)
            (source / Path(self.key).relative_to("harness").parent / "backup.txt").write_text("private")
            with self.assertRaises(ValueError):
                sync["export"](source)

    def test_manifest(self):
        with self.assertRaises(ValueError):
            sync["check_payload"]({**self.files, self.key + ".bak": b"private"})
        del self.files[self.key]
        with self.assertRaises(ValueError):
            sync["check_payload"](self.files)


class SkillTests(unittest.TestCase):
    def test_fields(self):
        Fields().feed((ROOT / "harness/tools/visual-review-page/page.html").read_text(encoding="utf8"))
        field = '<div class="answer optional" data-id="a"></div>'
        Fields().feed(field)
        for markup in (field * 2, '<div class="answer">', '<div class="answer" data-id=" ">'):
            with self.assertRaises(ValueError):
                Fields().feed(markup)

    def test_economics(self):
        self.assertEqual(metrics["gross_profit"](D(10), D(7)), D(3))
        self.assertEqual(metrics["contribution_margin"](D(10), D(6)), D("0.4"))
        self.assertEqual(metrics["cac"](D(9), 2), D("4.5"))
        with self.assertRaises(ValueError):
            metrics["cac"](D(9), 0)
        with self.assertRaises(ValueError):
            metrics["contribution_margin"](D(0), D(4))
        periods = [(D(4), D(1)), (D(2), D(1)), (D(0), D(3))]
        self.assertEqual(metrics["cohort"](periods, D(4)), (D(-3), 2))
        self.assertEqual(metrics["cohort"](periods, D(6)), (D(-5), None))
