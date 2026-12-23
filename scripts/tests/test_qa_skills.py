"""Check the QA skill files as installed together by Claude Code and Codex."""

import json
from pathlib import Path
import re
import unittest


SKILLS = Path(__file__).resolve().parents[2] / "plugins/maymust/skills"
DESIGN = SKILLS / "qa-design"
REFERENCES = SKILLS / "qa-create/references"
HELPDEV = REFERENCES / "helpdev.md"
SPEC_REVIEW = DESIGN / "references/spec-review.md"
IMPACT = DESIGN / "references/impact.md"
PRODUCT = DESIGN / "references/product-analysis.md"
PROMPT = DESIGN / "references/product-analysis-prompt.md"


def linked_files(path):
    return [
        (path.parent / target).resolve()
        for target in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", path.read_text(encoding="utf-8"))
    ]


class QaSkillTests(unittest.TestCase):
    def test_design_is_self_contained_in_the_installed_skill_tree(self):
        entry = DESIGN / "SKILL.md"
        links = linked_files(entry)
        for name in ("specification.md", "test-design.md", "coverage.md", "impact.md", "spec-review.md"):
            self.assertIn(DESIGN / "references" / name, links)
        for reference in (PRODUCT, PROMPT):
            self.assertIn(reference, links)
        for path in DESIGN.rglob("*.md"):
            # The original QA Hub instructions also reference files in inline code.
            inline = re.findall(r"`([^`\s]+\.md)`", path.read_text(encoding="utf-8"))
            for target in linked_files(path) + [(path.parent / ref).resolve() for ref in inline]:
                with self.subTest(path=path, target=target):
                    self.assertTrue(target.is_relative_to(SKILLS) and target.is_file())

    def test_product_analysis_uses_the_existing_design_and_coverage_rules(self):
        links = linked_files(PRODUCT)
        for reference in (PROMPT, IMPACT, DESIGN / "SKILL.md"):
            self.assertIn(reference, links)
        for name in ("specification.md", "test-design.md", "coverage.md"):
            self.assertIn(DESIGN / "references" / name, links)
        # Reading a PR or making a product inventory must not start a different workflow.
        for source in (SKILLS / "pull-request/SKILL.md", IMPACT):
            self.assertTrue({PRODUCT, PROMPT}.isdisjoint(linked_files(source)))
        self.assertNotIn(SPEC_REVIEW, links)

    def test_product_prompt_is_short_standalone_text_for_both_analysis_steps(self):
        text = PROMPT.read_text(encoding="utf-8")
        self.assertLessEqual(len(text), 1100)
        self.assertEqual(linked_files(PROMPT), [])
        # The caller supplies the product, input data, and response schema.
        self.assertNotRegex(text, r"[`{}]|https?://|^---|HelpDev|Helpdesk|AUTH-0500")
        for term in ("최초 진입", "핵심 업무", "API", "인수 조건", "기대 결과", "식별자",
                     "실행하지 않는다", "인증값", "근거 부족"):
            self.assertIn(term, text)

    def test_product_example_links_each_case_to_one_declared_condition(self):
        text = PRODUCT.read_text(encoding="utf-8")
        conditions = set(re.findall(r"\*\*#(\d+) ", text))
        rows = [line for line in text.splitlines() if line.startswith("| TS-")]
        self.assertTrue(conditions)
        cases = set()
        scenarios = {}
        covered = set()
        for row in rows:
            scenario, case, condition, preparation, expected = (
                cell.strip() for cell in row.strip("|").split("|")
            )
            code, name = scenario.split(" ", 1)
            self.assertEqual(scenarios.setdefault(code, name), name)
            self.assertRegex(case, r"^TC-\d+$")
            self.assertNotIn(case, cases)
            self.assertRegex(condition, r"^#\d+$")
            self.assertTrue(preparation and expected)
            cases.add(case)
            covered.add(condition[1:])
        self.assertEqual(covered, conditions)
        self.assertGreater(len(cases), len(covered))

    def test_design_and_card_skills_link_to_each_other_before_card_lookup(self):
        entry = DESIGN / "SKILL.md"
        links = linked_files(entry)
        for name in ("qa-create", "qa-sync"):
            card = SKILLS / name / "SKILL.md"
            self.assertIn(card, links)
            targets = linked_files(card)
            self.assertLess(targets.index(entry), targets.index(REFERENCES / "projects.md"))

    def test_design_helpdev_examples_only_use_product_scoped_reads(self):
        entry = DESIGN / "SKILL.md"
        text = entry.read_text(encoding="utf-8")
        self.assertIn(REFERENCES / "projects.md", linked_files(entry))
        self.assertIn(HELPDEV, linked_files(entry))
        self.assertLess(text.index("(../qa-create/references/projects.md)"), text.index("`get_product "))
        calls = re.findall(r"`([a-z_]+) (\{.*?\})`", text)
        fields = {"get_product": set(), "find_specs": {"query"}, "read_spec": {"code"}, "list_specs": {"page"}}
        self.assertEqual({tool for tool, _ in calls}, set(fields))
        self.assertEqual(calls[0][0], "get_product")
        for tool, raw in calls:
            with self.subTest(tool=tool):
                args = json.loads(raw)
                self.assertEqual(set(args), fields[tool])
                if tool == "list_specs":
                    self.assertEqual(args, {"page": 1})
                else:
                    self.assertTrue(all(isinstance(v, str) and v.strip() for v in args.values()))
        # Explicit review is the only reference with proposals. The PR path stays read-only.
        for path in DESIGN.rglob("*.md"):
            if path != SPEC_REVIEW:
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"\b(?:propose_\w+|disconnect_helpdev)\b")

    def test_pr_runs_only_the_impact_reference_before_card_routing(self):
        pr = SKILLS / "pull-request/SKILL.md"
        targets = linked_files(pr)
        self.assertLess(targets.index(IMPACT), targets.index(SKILLS / "qa-sync/SKILL.md"))
        self.assertNotIn(IMPACT, linked_files(SKILLS / "merge/SKILL.md"))
        self.assertNotIn(SPEC_REVIEW, targets + linked_files(IMPACT))
        self.assertIn(DESIGN / "SKILL.md", linked_files(IMPACT))
        for path in (IMPACT, pr):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"\b(?:propose_\w+|connect_helpdev|find_qa|read_qa)\b")

    def test_design_proposal_examples_preserve_revisions_and_references(self):
        text = SPEC_REVIEW.read_text(encoding="utf-8")
        self.assertIn(DESIGN / "SKILL.md", linked_files(SPEC_REVIEW))
        self.assertEqual(set(re.findall(r"\bpropose_\w+", text)),
                         {"propose_spec", "propose_scenario", "propose_test_case"})
        create, edit, scenario, case = map(json.loads, re.findall(r"```json\n(.*?)\n```", text, re.S))

        def check_code(value):
            self.assertLessEqual(len(value), 40)
            self.assertRegex(value, r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")

        check_code(create["code"])
        self.assertEqual(set(create), {"code", "fields"})
        self.assertEqual(set(create["fields"]), {"title", "groupName", "design"})
        self.assertEqual(set(edit["fields"]), {"behavior"})
        for payload, field in [(edit, "fields"), (scenario, "scenario"), (case, "testCase")]:
            self.assertEqual(set(payload), {"code", "expectedVersion", field})
            check_code(payload["code"])
            self.assertGreater(payload["expectedVersion"], 0)
        design = create["fields"]["design"]
        self.assertEqual(set(design), {"precondition", "criteria", "scenarios", "cases"})
        self.assertEqual(set(design["criteria"][0]), {"number", "text", "source"})
        for item in design["scenarios"] + [scenario["scenario"]]:
            check_code(item["code"])
            self.assertEqual(set(item), {"code", "title", "flow"})
        for item in design["cases"] + [case["testCase"]]:
            self.assertEqual(set(item), {"code", "scenarioCode", "criterionNumber", "title",
                                         "preparation", "steps", "expected", "ready"})
            check_code(item["code"])
            check_code(item["scenarioCode"])
            self.assertIs(type(item["criterionNumber"]), int)
            self.assertTrue(1 <= item["criterionNumber"] <= 9999)
            self.assertIs(item["ready"], False)
        # Only the creation example includes a complete specification to resolve references in.
        for item in design["cases"]:
            self.assertIn(item["criterionNumber"], [c["number"] for c in design["criteria"]])
            self.assertIn(item["scenarioCode"], [s["code"] for s in design["scenarios"]])
        status = re.findall(r"`spec_review_status (\{.*?\})`", text)
        self.assertEqual([set(json.loads(raw)) for raw in status], [{"reviewId"}])

    def test_create_and_sync_share_product_routes_before_notion_workflow(self):
        routes = REFERENCES / "projects.md"
        workflow = SKILLS / "qa-sync/references/notion-workflow.md"
        for name in ("qa-create", "qa-sync"):
            with self.subTest(skill=name):
                links = linked_files(SKILLS / name / "SKILL.md")
                self.assertLess(links.index(routes), links.index(HELPDEV))
                self.assertLess(links.index(HELPDEV), links.index(workflow))
                for target in links:
                    self.assertTrue(target.is_relative_to(SKILLS) and target.is_file(), target)

        rows = routes.read_text(encoding="utf-8").splitlines()
        for product, target in [("Must Helpdesk", "helpdev.md"), ("Fractos Blue", "fractos-blue.md")]:
            matches = [line for line in rows if line.startswith(f"| {product}")]
            self.assertEqual(len(matches), 1, product)
            self.assertEqual(re.findall(r"\]\(([^)]+)\)", matches[0]), [target])
            self.assertTrue((REFERENCES / target).is_file())

    def test_existing_notion_card_edit_bypasses_registration(self):
        create = (SKILLS / "qa-create/SKILL.md").read_text(encoding="utf-8")
        description = create.splitlines()[2]
        self.assertRegex(description, r"HelpDev[^.]*기존 카드[^.]*수정")
        before_registration = create.split("## Notion QA 카드 등록", 1)[0]
        self.assertRegex(before_registration, r"Notion[^.]*기존 카드[^.]*수정[^\n]*\(\.\./qa-sync/SKILL.md\)")
        sync = (SKILLS / "qa-sync/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("요청한 필드만", sync.split("## 관련 카드 찾기", 1)[0])

    def test_pr_and_merge_route_before_notion_and_never_propose(self):
        for name in ("pull-request", "merge"):
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=name):
                self.assertLess(text.index("(../qa-sync/SKILL.md)"), text.index("HelpDev"))
                self.assertLess(text.index("HelpDev"), text.index("notion-workflow.md"))
                self.assertRegex(text, r"HelpDev 연동 대상은[^.]*건너뛴다")
                self.assertNotIn("propose_qa", text)
                self.assertNotIn("reviewUrl", text)

    def test_notion_updates_require_approval_and_confirmed_github_result(self):
        for name, result in (("pull-request", "PR이 실제로 열린"), ("merge", "실제 머지 상태와 머지 시각")):
            with self.subTest(skill=name):
                text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertRegex(
                    text,
                    rf"Notion (?:QA |카드 )?갱신이 승인(?:됐으면|된 경우)[^.\n]*{result}"
                    r"[^.\n]*확인[^.\n]*\(\.\./qa-sync/SKILL\.md#확인한-근거-반영\)",
                )

    def test_helpdev_connects_before_checking_product_and_investigating(self):
        text = HELPDEV.read_text(encoding="utf-8")
        product = text.index("`get_product {}`")
        connect = text.index("`connect_helpdev {}`")
        self.assertLess(text.index("결과 조회만", text.index("## 연결")), connect)
        self.assertLess(connect, product)
        self.assertLess(product, text.index("`find_specs "))
        self.assertLess(product, text.index("`find_qa "))

    def test_helpdev_examples_match_tool_arguments(self):
        text = HELPDEV.read_text(encoding="utf-8")
        calls = re.findall(r"`([a-z_]+) (\{.*?\})`", text)
        expected = {
            "connect_helpdev": set(), "get_product": set(), "disconnect_helpdev": set(),
            "find_specs": {"query"}, "read_spec": {"code"},
            "find_qa": {"query"}, "read_qa": {"number"}, "review_status": {"reviewId"},
        }
        self.assertEqual({name for name, _ in calls}, set(expected))
        for name, args in calls:
            with self.subTest(tool=name, args=args):
                self.assertEqual(set(json.loads(args)), expected[name])
        self.assertIn("`propose_qa`", text)
        create, edit = map(json.loads, re.findall(r"```json\n(.*?)\n```", text, re.S))
        self.assertEqual(set(create), {"title", "type", "symptom"})
        self.assertIn(create["type"], {"BUG", "IMPROVEMENT"})
        self.assertEqual(set(edit), {"number", "expectedVersion", "repro"})
        self.assertGreater(edit["number"], 0)
        self.assertGreater(edit["expectedVersion"], 0)
        self.assertTrue(all(create.values()) and all(edit.values()))

    def test_review_uses_status_response_for_saved_card(self):
        text = HELPDEV.read_text(encoding="utf-8")
        review, status = text.split("`review_status ", maxsplit=1)
        for field in ("reviewId", "reviewUrl"):
            self.assertIn(f"`{field}`", review)
        for field in ("pending", "cancelled", "saved", "number", "cardUrl"):
            self.assertIn(f"`{field}`", status)
        self.assertNotIn("`cardUrl`", review)
        self.assertRegex(status, r"`saved`일 때만[^.]*`number`[^.]*`cardUrl`")
        self.assertEqual(status.count("`cardUrl`"), 1)
