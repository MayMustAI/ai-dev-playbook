"""Exercise the installed spec-flow CLI against disposable copies of its example."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "plugins/maymust/skills/spec-flow"
CHECK = SKILL / "scripts/check_specs.py"
ENTRY = "- [AUTH-0500 이메일 로그인](AUTH/AUTH-0500.md)"


class SpecFlowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = shutil.copytree(SKILL / "assets/example", Path(temp.name) / "specs")
        self.index = self.root / "index.md"
        self.feature = self.root / "AUTH/AUTH-0500.md"

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def check(self, valid):
        self.assertTrue(CHECK.is_file(), CHECK)
        before = self.snapshot()
        result = subprocess.run([sys.executable, "-B", CHECK, self.root], cwd=self.root.parent,
                                text=True, capture_output=True)
        self.assertEqual(self.snapshot(), before)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode == 0, valid, result.stdout + result.stderr)

    def test_example_and_fenced_headings(self):
        self.check(True)
        with self.feature.open("a", encoding="utf-8") as output:
            output.write("\n```markdown\n### AC-1 중복\n### TC-03 (TS-99, AC-9) 예시\n```\n")
        self.check(True)

    def test_index_requires_unique_local_entries_matching_the_files(self):
        index = self.index.read_text(encoding="utf-8")
        self.assertIn(ENTRY, index)
        for replacement in ("", ENTRY + "\n" + ENTRY, ENTRY.replace("AUTH/", "OTHER/"),
                            ENTRY + "\n- [AUTH-0600 로그아웃](https://example.invalid/AUTH-0600.md)"):
            with self.subTest(entry=replacement):
                self.index.write_text(index.replace(ENTRY, replacement), encoding="utf-8")
                self.check(False)

    def test_missing_feature(self):
        self.feature.unlink()
        self.check(False)

    def test_missing_index(self):
        self.index.unlink()
        self.check(False)

    def test_mismatched_id_duplicate_ids_and_malformed_headings(self):
        spec = self.feature.read_text(encoding="utf-8")
        self.feature.write_text(spec.replace("# AUTH-0500", "# AUTH-0600"), encoding="utf-8")
        self.check(False)
        for heading in ("AC-1", "TS-01", "TC-01 (TS-01, AC-1)", "TC-03 (TS-01)"):
            with self.subTest(heading=heading):
                self.feature.write_text(spec + f"\n### {heading} 추가 항목\n", encoding="utf-8")
                self.check(False)

    def test_markdown_spacing_cannot_hide_dangling_links(self):
        spec = self.feature.read_text(encoding="utf-8")
        for spaces in ("###  ", "   ### ", "###\t"):
            with self.subTest(prefix=spaces):
                self.feature.write_text(spec + f"\n{spaces}TC-03 (TS-01, AC-999) 추가\n", encoding="utf-8")
                self.check(False)

    def test_scenario_mentions_must_match_a_case_in_that_scenario(self):
        spec = self.feature.read_text(encoding="utf-8")
        self.assertIn("(AC-1)", spec)
        for ref in ("AC-999", "AC-2"):
            with self.subTest(ref=ref):
                self.feature.write_text(spec.replace("(AC-1)", f"({ref})"), encoding="utf-8")
                self.check(False)

    def test_link_cannot_leave_the_product_through_a_symlink(self):
        original = self.feature.rename(self.root.parent / "outside.md")
        try:
            self.feature.symlink_to(original)
        except OSError as error:
            self.skipTest(str(error))
        self.check(False)

    def test_every_condition_and_scenario_needs_a_case(self):
        spec = self.feature.read_text(encoding="utf-8")
        for refs in ("TS-01, AC-2", "TS-02, AC-1"):
            with self.subTest(refs=refs):
                self.feature.write_text(spec.replace("TS-02, AC-2", refs), encoding="utf-8")
                self.check(False)

    def test_subordinate_ids_can_repeat_but_cannot_resolve_across_features(self):
        spec = self.feature.read_text(encoding="utf-8")
        other = self.feature.with_name("AUTH-0600.md")
        other.write_text(spec.replace("AUTH-0500", "AUTH-0600"), encoding="utf-8")
        with self.index.open("a", encoding="utf-8") as output:
            output.write("\n" + ENTRY.replace("AUTH-0500", "AUTH-0600") + "\n")
        self.check(True)
        current = spec.replace("AC-2", "AC-3").replace("TS-02", "TS-03")
        for refs, valid in (("TS-01, AC-3", True), ("TS-02, AC-1", False), ("TS-01, AC-2", False)):
            with self.subTest(refs=refs):
                other_case = f"\n### TC-03 ({refs}) 별도 확인\n"
                self.feature.write_text(current + other_case, encoding="utf-8")
                self.check(valid)
