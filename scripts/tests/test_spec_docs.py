"""Test the installed v2 example and CLI without writing to a product repository."""

from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "plugins/maymust/skills/spec-flow"
CHECK = SKILL / "scripts/check_specs.py"


class ProductDocsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = shutil.copytree(SKILL / "assets/example-v2/docs", Path(tmp.name) / "docs")
        self.feature = self.root / "features/auth/AUTH-0500.md"
        self.test_doc = self.root / "tests/auth/AUTH-0500.md"
        self.index = self.root / "features/index.md"
        self.registry = self.root / "README.md"
        self.api = self.root / "api/auth.md"

    def check(self, *args, valid=True):
        result = subprocess.run(
            [sys.executable, "-B", CHECK, "docs", *args], cwd=self.root.parent,
            encoding="utf-8", capture_output=True, timeout=8,
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, 0 if valid else 1, result.stderr + result.stdout)
        return result.stdout if valid else result.stderr

    def invalid_variants(self, file, *pairs):
        text = file.read_text(encoding="utf-8")
        for old, new in pairs:
            with self.subTest(path=file.name, change=new):
                self.assertIn(old, text)
                file.write_text(text.replace(old, new), encoding="utf-8")
                self.check(valid=False)
        file.write_text(text, encoding="utf-8")

    def test_example_is_read_only_and_all_kinds_resolve_to_their_users(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

        before = snapshot()
        for item in ["API-AUTH-001", "API-AUTH", "MODULE-AUTH", "RULE-SESSION", "ADR-0001",
                     "PRODUCT-OVERVIEW", "ARCH-OVERVIEW", "RELEASE-1-0"]:
            self.assertIn(item + " → AUTH-0500", self.check("--related", item))
        self.check("--related", "API-AUTH-999", valid=False)
        self.assertEqual(snapshot(), before)

    def test_shared_operations_reverse_to_multiple_features_without_merging_their_conditions(self):
        for source in (self.feature, self.test_doc):
            text = source.read_text(encoding="utf-8").replace("AUTH-0500", "AUTH-0600")
            source.with_name("AUTH-0600.md").write_text(text, encoding="utf-8")
        with self.index.open("a", encoding="utf-8") as output:
            output.write("\n- [AUTH-0600 이메일 로그인](auth/AUTH-0600.md)\n")
        self.assertIn("AUTH-0500, AUTH-0600", self.check("--related", "API-AUTH-002"))
        self.invalid_variants(self.test_doc, ("AC-1)", "AC-9)"))

    def test_design_requires_condition_in_scenario_and_numbered_action_in_case(self):
        self.invalid_variants(
            self.test_doc,
            ("(AC-1)", ""),
            ("1. 로그인 화면에 활성 시험 고객의 유효한 정보를 입력한다.\n"
             "2. 양식을 제출하고 이동한 화면을 확인한다.", "시험 계정을 준비한다."),
        )

    def test_missing_product_readme_cannot_switch_to_legacy_index(self):
        shutil.copytree(SKILL / "assets/example", self.root, dirs_exist_ok=True)
        self.registry.unlink()
        self.check(valid=False)

    def test_bad_v2_does_not_load_legacy_documents(self):
        shutil.copytree(SKILL / "assets/example", self.root / "specs")
        self.invalid_variants(self.registry, ("spec-flow-v2", "spec-flow-v3"))
        self.test_doc.unlink()
        self.check(valid=False)

    def test_unregistered_legacy_files_are_not_read(self):
        (self.root / "rules/old.md").write_bytes(b"\xff")
        (self.feature.parent / "README.md").write_text("보조 목차", encoding="utf-8")
        self.check()

    def test_yaml_is_limited_to_exactly_seven_plain_fields(self):
        self.invalid_variants(
            self.feature, ("domain: auth", "domain: AUTH"), ("id: AUTH-0500", "id: NEW-0100"),
            ("status: active", "status: reviewed"), ("status: active", "id: AUTH-0500"),
            ("title: 이메일 로그인", 'title: "이메일 로그인"'), ("modules: [MODULE-AUTH]", "modules: *alias"),
            ("modules: [MODULE-AUTH]", "modules:\n  - MODULE-AUTH"), ("status: active", "status: active\nextra: 1"),
            ("[MODULE-AUTH]", "[MODULE-AUTH, MODULE-AUTH]"), ("[MODULE-AUTH]", "['MODULE-AUTH']"),
        )

    def test_lists_resolve_only_to_their_expected_types(self):
        self.invalid_variants(self.feature, ("API-AUTH-001,", "API-AUTH,"),
                              ("API-AUTH-002]", "API-AUTH-999]"), ("[MODULE-AUTH]", "[PRODUCT-OVERVIEW]"),
                              ("[PRODUCT-OVERVIEW,", "[AUTH-0500,"), ("[PRODUCT-OVERVIEW,", "[API-AUTH,"))
        self.feature.write_text(self.feature.read_text(encoding="utf-8").replace("[MODULE-AUTH]", "[]"), encoding="utf-8")
        self.assertIn("연결한 기능 없음", self.check("--related", "MODULE-AUTH"))

    def test_api_operation_must_have_unique_id_method_and_path(self):
        self.invalid_variants(self.api, ("API-AUTH-002", "API-AUTH-001"), ("API-AUTH-002", "API-OTHER-002"),
                              ("GET /auth/me", "QUERY /auth/me"), ("GET /auth/me", "GET /auth/me?q=a"),
                              ("# API-AUTH 인증 API", "# API-AUTH 새 제목"))

    def test_invalid_api_heading_reports_its_original_line(self):
        text = self.api.read_text(encoding="utf-8").replace("## API-AUTH-002 GET", "\n\n## API-AUTH-002 QUERY")
        self.api.write_text(text, encoding="utf-8")
        self.assertIn("api/auth.md:11 API 작업", self.check(valid=False))

    def test_invalid_targets_report_the_reordered_header_line(self):
        lines = self.feature.read_text(encoding="utf-8").splitlines()
        lines[1:8] = reversed(lines[1:8])
        for number, field, target in [(2, "refs", "PRODUCT-OVERVIEW"), (3, "modules", "MODULE-AUTH"),
                                      (4, "apis", "API-AUTH-002")]:
            with self.subTest(field=field):
                text = "\n".join(lines).replace(target, "MISSING", 1)
                self.feature.write_text(text, encoding="utf-8")
                self.assertIn(f"features/auth/AUTH-0500.md:{number} {field}의 MISSING", self.check(valid=False))

    def test_entry_api_mentions_must_be_in_the_header_before_reverse_lookup(self):
        source = self.feature.read_text(encoding="utf-8").replace(", API-AUTH-002]", "]")
        for mention in ["API-AUTH-002가", "`API-AUTH-002`가", "[API-AUTH-002](../../api/auth.md)가"]:
            with self.subTest(mention=mention):
                self.feature.write_text(source.replace("API-AUTH-002가", mention), encoding="utf-8")
                error = self.check("--related", "API-AUTH-002", valid=False)
                self.assertIn("features/auth/AUTH-0500.md:18 ", error)
                self.assertIn("API-AUTH-002", error)
                self.assertIn("apis", error)
        self.feature.write_text(source.replace("apis: [API-AUTH-001]", "apis: []"), encoding="utf-8")
        self.assertIn("API-AUTH-001", self.check(valid=False))

    def test_entry_only_requires_registered_operation_tokens(self):
        source = self.feature.read_text(encoding="utf-8").replace(", API-AUTH-002]", "]")
        source = source.replace("API-AUTH-002가", "API-AUTH 문서의 GET /auth/me가")
        source = source.replace("## 근거", "X-API-AUTH-002, API-AUTH-002-OTHER, API-AUTH-002A\n\n## 근거\n\nAPI-AUTH-002")
        self.feature.write_text(source, encoding="utf-8")
        self.assertIn("API-AUTH-002 → 연결한 기능 없음", self.check("--related", "API-AUTH-002"))
        self.feature.write_text(source.replace("API-AUTH-001이", "로그인 요청이"), encoding="utf-8")
        self.assertIn("API-AUTH-001 → AUTH-0500", self.check("--related", "API-AUTH-001"))

    def test_registry_category_and_file_name_must_agree(self):
        self.invalid_variants(self.registry, ("## MODULE 소스코드", "## ARCH 소스코드"),
                              ("[기능명세]", "[다른 이름]"), ("## MODULE 소스코드", "## MODULE " + "제" * 101),
                              ("modules/auth.md", "rules/session.md"),
                              ("modules/auth.md", "modules/../modules/auth.md"))
        self.invalid_variants(self.index, ("AUTH-0500 이메일 로그인", "AUTH-0500 새 이름"))
        self.feature.with_name("AUTH-0900.md").write_text("no index", encoding="utf-8")
        self.check(valid=False)

    def test_scenario_mentions_and_case_parents_are_feature_local(self):
        self.invalid_variants(self.test_doc, ("(AC-1)", "(AC-2)"), ("TS-02, AC-2", "TS-01, AC-2"),
                              ("### TC-01", "### TC-02"), ("### TS-02", "###  TS-01"),
                              ("# AUTH-0500", "# AUTH-0200"), ("### TC-01", "### TC-00"))
        self.invalid_variants(self.feature, ("### AC-2", "### AC-3"), ("## 근거", "## 추가"),
                              ("## 목적과 범위", "도입문\n## 목적과 범위"),
                              ("### AC-1", "### ACX 제목\n본문\n### AC-1"))

    def test_duplicate_headings_and_dangling_references_use_original_locations(self):
        feature = self.feature.read_text(encoding="utf-8").replace("# AUTH-0500", "\n\n# AUTH-0500")
        self.feature.write_text(feature.replace("### AC-2", "### AC-1"), encoding="utf-8")
        tests = self.test_doc.read_text(encoding="utf-8").replace("## 시나리오", "공통 준비\n\n## 시나리오")
        tests = tests.replace("(AC-1)", "(AC-2)").replace("### TC-02", "### TC-01")
        self.test_doc.write_text(tests, encoding="utf-8")
        error = self.check(valid=False)
        self.assertIn("features/auth/AUTH-0500.md:32 AC-1 중복", error)
        self.assertIn("tests/auth/AUTH-0500.md:26 TC-01 중복", error)
        self.assertIn("tests/auth/AUTH-0500.md:26 이 기능에 없는 AC-2 참조", error)
        self.assertIn("tests/auth/AUTH-0500.md:9 TS-01 본문의 AC-2", error)

    def test_malformed_headings_use_original_locations(self):
        for path, old, new, line in [(self.feature, "### AC-2", "### AC-0", 30),
                                     (self.test_doc, "### TS-02", "### TS-00", 9),
                                     (self.test_doc, "### TC-02", "### TC-00", 24)]:
            with self.subTest(heading=new):
                source = path.read_text(encoding="utf-8")
                path.write_text(source.replace(old, new), encoding="utf-8")
                self.assertIn(f"{path.relative_to(self.root)}:{line} AC·TS·TC 제목", self.check(valid=False))
                path.write_text(source, encoding="utf-8")

    def test_expectations_are_not_execution_results(self):
        self.invalid_variants(self.test_doc, *(("- [ ] E1", value) for value in (
            "- [x] E1", "[X] E1", "+ [x] E1", "* [x] E1", "- `[x]` E1", "- E1",
        )))
        original = self.test_doc.read_text(encoding="utf-8")
        self.test_doc.write_text(original.replace("- [ ] E1", "- [] E1"), encoding="utf-8")
        self.check()

    def test_checked_items_in_scenarios_and_before_cases_are_rejected(self):
        self.invalid_variants(
            self.test_doc,
            ("## 시나리오", "## 시나리오\n\n- [x] 설명"),
            ("### TS-01 정상 진입", "### TS-01 정상 진입\n\n+ `[X]` 확인"),
            ("## 테스트 케이스", "## 테스트 케이스\n\n[x] 준비"),
        )

    def test_test_intro_is_kept_separate_from_the_last_acceptance_criterion(self):
        intro = "공통 준비 사항은 시험 계정으로 로그인하는 것이다."
        raw = self.test_doc.read_text(encoding="utf-8").replace("## 시나리오", intro + "\n\n## 시나리오")
        self.test_doc.write_text(raw, encoding="utf-8")
        product_docs = runpy.run_path(str(CHECK.with_name("spec_v2.py")))["ProductDocs"]
        (_, _, records), = product_docs(self.root).features()
        rows = [line for _, line in records]
        self.assertLess(rows.index("### AC-2 인증 실패"), rows.index("## 테스트 안내"))
        self.assertLess(rows.index("## 테스트 안내"), rows.index(intro))
        self.assertLess(rows.index(intro), rows.index("## 시나리오"))
        self.check()
        self.invalid_variants(self.test_doc, (intro, "1. [x] " + intro), (intro, "1) [X] " + intro))
        ac = self.feature.read_text(encoding="utf-8").split("### AC-2")[0] + "### AC-2 인증 실패\n"
        self.feature.write_text(ac, encoding="utf-8")
        self.assertIn("features/auth/AUTH-0500.md:30 ", self.check(valid=False))

    def test_orphan_tests_and_extra_headings(self):
        extra = self.test_doc.with_name("AUTH-0910.md")
        extra.write_text("test without a feature", encoding="utf-8")
        self.assertIn("등록되지 않은 파일", self.check(valid=False))
        extra.unlink()
        self.invalid_variants(self.test_doc, ("## 시나리오", "# 잘못된 제목\n## 시나리오"),
                              ("## 테스트 케이스", "## 테스트 케이스\n### TS-03 제목\n설명"))
        self.invalid_variants(self.feature, ("## 근거", "## 근거\n### TS-05 잘못된 위치\n설명"))

    def test_line_length_matches_the_helpdev_reader(self):
        value = self.api.read_text(encoding="utf-8") + "\n" + "가" * 8190 + "🧩"
        self.api.write_text(value, encoding="utf-8")
        self.check()
        self.api.write_text(value + "나", encoding="utf-8")
        self.assertIn("8192", self.check(valid=False))

    def test_forbidden_syntax_and_sensitive_content_do_not_leak(self):
        content = self.test_doc.read_text(encoding="utf-8")
        for value in ["```", "~~~", "<p>", "hide@example.invalid", "token=never-print-me",
                      "https://example.invalid", "/Users/example/private", "[파일](../../../outside.md)"]:
            with self.subTest(value=value):
                self.test_doc.write_text(content + "\n" + value + "\n", encoding="utf-8")
                self.assertNotIn(value, self.check(valid=False))
        self.test_doc.write_text(content + "\n`PATCH /users/:id/access`에서 수정한다.\n", encoding="utf-8")
        self.check()

    def test_broken_link_reports_the_source_file_and_line(self):
        text = self.feature.read_text(encoding="utf-8")
        line = len(text.rstrip("\n").splitlines()) + 1
        self.feature.write_text(text.rstrip("\n") + "\n[안내](missing.md)\n", encoding="utf-8")
        self.assertIn(f"features/auth/AUTH-0500.md:{line} ", self.check(valid=False))

    def test_symlinks_are_not_followed(self):
        folder = self.test_doc.parent
        outside = folder.rename(self.root.parent / "outside")
        try:
            folder.symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(str(error))
        self.check(valid=False)

    def test_size_and_encoding(self):
        for value in (b"\xff", b"X" * (128 * 1024 + 1)):
            self.api.write_bytes(value)
            self.check(valid=False)
