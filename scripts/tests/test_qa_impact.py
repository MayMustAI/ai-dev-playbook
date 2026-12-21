"""Exercise the installed skill's example data and local Git helper, without a remote or MCP."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


DESIGN = Path(__file__).resolve().parents[2] / "plugins/maymust/skills/qa-design"
COMMAND = [sys.executable, "-B", DESIGN / "scripts/impact.py"]


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        example = (DESIGN / "references/impact.md").read_text(encoding="utf-8")
        self.data = json.loads(re.search(r"```json\n(.*?)\n```", example, re.S)[1])

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                                        "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false",
                                        *args], cwd=self.repo, env=self.env, text=True)

    def commit(self, name):
        path = self.repo / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("synthetic")
        self.git("add", "--", name)
        self.git("commit", "-qm", "fixture")

    def run_tool(self, *args, error=False):
        result = subprocess.run(COMMAND + list(args), cwd=self.repo, env=self.env,
                                input=json.dumps(self.data), text=True, capture_output=True)
        if error:
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("Impact check incomplete", result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

    def test_request_qa_numbers_require_positive_integers_before_deduplication(self):
        del self.data["changes"]
        cards = self.data["requests"][0]["qa"]
        cards.append(dict(cards[0], number=1))
        for number in (True, 1.0, 0, -1, "1", None):
            with self.subTest(number=number):
                cards[0]["number"] = number
                self.run_tool(error=True)

    def test_request_and_qa_spec_codes_require_lists_of_nonblank_strings(self):
        del self.data["changes"]
        request = self.data["requests"][0]
        for name, item in (("request", request), ("qa", request["qa"][0])):
            original = item["specCodes"]
            for codes in ("AB", "", None, {}, [1], [" "], ["AUTH-0500", None]):
                with self.subTest(source=name, codes=codes):
                    item["specCodes"] = codes
                    self.run_tool(error=True)
            item["specCodes"] = original

    def test_whole_branch_missing_mapping_and_done_links_without_mutation(self):
        self.git("init", "-qb", "base")
        self.commit("initial")
        self.git("switch", "-qc", "work")
        self.commit("src/login.ts")
        self.commit("src/export.ts")
        self.commit("src/기타 기능.ts")
        self.git("switch", "-q", "base")
        self.commit("base-only")
        self.git("switch", "-q", "work")
        (self.repo / "uncommitted").write_text("keep")
        before = (self.git("show-ref"), self.git("status", "--porcelain"))
        report = self.run_tool("--base", "base")
        self.assertEqual(report["uncheckedPaths"], ["src/기타 기능.ts"])
        self.assertEqual([r["source"] for r in report["unresolved"]], [{"path": "src/export.ts"}])
        self.assertEqual(report["candidates"], {"AUTH-0500": {
            "version": 3, "sources": [{"path": "src/login.ts"}, {"request": "D-17", "qaNumbers": [7]}],
            "criteria": [{"number": 1, "ready": [["S-01", "C-01"]], "draft": []},
                         {"number": 2, "ready": [], "draft": []}],
        }})
        self.assertEqual(before, (self.git("show-ref"), self.git("status", "--porcelain")))
        self.assertEqual((self.repo / "uncommitted").read_text(), "keep")
        self.run_tool("--base", "bad-ref", error=True)
        self.data["changes"].append({"path": "base-only"})
        self.run_tool("--base", "base", error=True)

    def test_missing_and_stale_revisions_never_use_current_cases(self):
        self.git("init", "-qb", "base")
        self.commit("initial")
        self.git("switch", "-qc", "work")
        self.commit("src/login.ts")
        self.data["changes"] = [{"path": "src/login.ts", "code": "AUTH-0500", "version": 2}]
        del self.data["previousReleaseAt"]
        self.data["requests"] = [{"id": "D-17", "status": "IN_PROGRESS", "specCodes": ["AUTH-0500"]},
                                 {"id": "D-18", "status": "DONE", "specCodes": []}]
        report = self.run_tool("--base", "base", "--head", "work")
        self.assertEqual(report["candidates"], {})
        self.assertEqual(report["unresolved"][0]["version"], 2)
        self.assertEqual(report["unresolved"][1]["source"]["request"], "D-18")

    def test_qa_only_links_keep_their_own_evidence_and_flag_unlinked_cards(self):
        del self.data["changes"]
        request = self.data["requests"][0]
        request["qa"].extend([{"number": 8, "specCodes": ["SECOND"]}, {"number": 9, "specCodes": []}])
        self.data["specs"].append({"code": "SECOND", "version": 1})
        report = self.run_tool()
        groups = report["candidates"]
        self.assertEqual(groups["AUTH-0500"]["sources"], [{"request": "D-17", "qaNumbers": [7]}])
        self.assertEqual(groups["SECOND"]["sources"], [{"request": "D-17", "qaNumbers": [8]}])
        self.assertEqual([r["source"] for r in report["unresolved"]], [{"request": "D-17", "qaNumbers": [9]}])

    def test_release_spec_revision_without_a_request_keeps_its_qa_and_cases(self):
        self.data.update(changes=[], requests=[], releaseSpecs=[
            {"code": "AUTH-0500", "version": 3, "qaNumbers": [9, 7, 9]},
        ])
        item = self.run_tool()["candidates"]["AUTH-0500"]
        self.assertEqual(item["sources"], [{"releaseSpec": "AUTH-0500", "qaNumbers": [7, 9]}])
        self.assertEqual(item["criteria"][0]["ready"], [["S-01", "C-01"]])
        self.data["releaseSpecs"][0]["version"] = 2
        stale = self.run_tool()
        self.assertFalse(stale["candidates"])
        self.assertEqual(stale["unresolved"][0]["version"], 2)

    def test_release_rejects_boolean_or_float_as_snapshot_revision(self):
        self.data.update(changes=[], requests=[], releaseSpecs=[
            {"code": "AUTH-0500", "version": 1, "qaNumbers": []},
        ])
        for version in (True, 1.0):
            with self.subTest(version=version):
                self.data["specs"][0]["version"] = version
                report = self.run_tool()
                self.assertFalse(report["candidates"])
                self.assertEqual(report["unresolved"][0]["code"], "AUTH-0500")

    def test_release_revision_cannot_be_replaced_by_done_or_diff(self):
        self.git("init", "-q")
        self.commit("base")
        self.commit("src/login.ts")
        self.data["changes"] = self.data["changes"][:1]
        self.data["releaseSpecs"] = [{"code": "AUTH-0500", "version": 2, "qaNumbers": [7]}]
        report = self.run_tool("--base", "HEAD^")
        self.assertFalse(report["candidates"])
        self.assertEqual(len(report["unresolved"]), 3)
        self.assertIn({"request": "D-17", "qaNumbers": [7]}, [x["source"] for x in report["unresolved"]])

    def test_release_uses_actual_done_transition_not_memo_edit_or_equal_timestamp(self):
        del self.data["changes"]
        request = self.data["requests"][0]
        request["qa"].append({"number": 7, "specCodes": ["AUTH-0500"]})
        self.data["requests"] += [
            dict(request, id="memo", doneAt="2026-05-01T00:00:00Z", updatedAt="2026-06-15T00:00:00Z"),
            dict(request, id="equal", doneAt="2026-06-10T21:00:00+09:00"),
            dict(request, id="reopened", status="IN_PROGRESS"),
            dict(request, id="unknown", doneAt=None),
        ]
        report = self.run_tool()
        self.assertEqual(report["candidates"]["AUTH-0500"]["sources"], [{"request": "D-17", "qaNumbers": [7]}])
        self.assertEqual(report["unresolved"], [{"source": {"request": "unknown"}, "reason": "missing-done-at"}])
        self.data["previousReleaseAt"] = None
        del request["doneAt"]
        first = self.run_tool()
        self.assertEqual(first["unresolved"], [])
        sources = first["candidates"]["AUTH-0500"]["sources"]
        self.assertEqual([source["request"] for source in sources], ["D-17", "memo", "equal", "unknown"])
        self.data["previousReleaseAt"] = "2026-06-10T12:00:00"
        self.run_tool(error=True)

    def test_design_rejects_shared_codes_and_out_of_range_or_noninteger_numbers(self):
        del self.data["changes"]
        design = self.data["specs"][0]["design"]
        case = design["cases"][0]
        case["code"] = design["scenarios"][0]["code"]
        self.run_tool(error=True)
        case["code"] = "C-01"
        for item, key in [(case, "criterionNumber"), (design["criteria"][0], "number")]:
            for bad in (0, -1, 10000, "1", 1.5, True):
                with self.subTest(key=key, bad=bad):
                    item[key] = bad
                    self.run_tool(error=True)
            item[key] = 1

    def test_design_accepts_100_of_each_and_rejects_101(self):
        del self.data["changes"]
        design = self.data["specs"][0]["design"]
        numbers = [*range(1, 100), 9999]
        design["criteria"] = [{"number": n} for n in numbers]
        design["scenarios"] = [{"code": f"S-{n}"} for n in numbers]
        design["cases"] = [{"code": f"C-{n}", "scenarioCode": f"S-{n}", "criterionNumber": n,
                            "ready": True} for n in numbers]
        rows = self.run_tool()["candidates"]["AUTH-0500"]["criteria"]
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[-1]["ready"], [["S-9999", "C-9999"]])
        for key, extra in [("criteria", {"number": 100}), ("scenarios", {"code": "S-100"}),
                           ("cases", dict(design["cases"][0], code="C-100"))]:
            with self.subTest(key=key):
                design[key].append(extra)
                self.run_tool(error=True)
                design[key].pop()

    def test_snapshot_only_deduplicates_and_separates_draft_broken_and_flat(self):
        del self.data["changes"]
        self.data["requests"][0]["specCodes"] += ["AUTH-0500", "LEGACY"]
        self.data["specs"].append({"code": "LEGACY", "version": 1})
        cases = self.data["specs"][0]["design"]["cases"]
        cases[0]["ready"] = False
        cases.append(dict(cases[0], code="C-02", scenarioCode="NO-SUCH-SCENARIO"))
        cases.append(dict(cases[0], code="C-03", criterionNumber=99))
        report = self.run_tool()
        spec = report["candidates"]["AUTH-0500"]
        self.assertEqual(len(spec["sources"]), 1)
        self.assertEqual(spec["criteria"][0], {"number": 1, "ready": [], "draft": [["S-01", "C-01"]]})
        self.assertEqual([r["case"] for r in report["unresolved"]], ["C-02", "C-03"])
        self.assertEqual(report["candidates"]["LEGACY"]["criteria"], [])
        self.data["specs"].append({"code": "LEGACY", "version": 2})
        self.run_tool(error=True)
