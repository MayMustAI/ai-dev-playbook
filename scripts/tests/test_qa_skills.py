"""Check the QA skill files as installed together by Claude Code and Codex."""

import json
from pathlib import Path
import re
import unittest


SKILLS = Path(__file__).resolve().parents[2] / "plugins/maymust/skills"
REFERENCES = SKILLS / "qa-create/references"
HELPDEV = REFERENCES / "helpdev.md"


def linked_files(path):
    return [
        (path.parent / target).resolve()
        for target in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", path.read_text(encoding="utf-8"))
    ]


class QaSkillTests(unittest.TestCase):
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
