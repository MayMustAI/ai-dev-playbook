"""Cross-check one product/release's reviewed links against a Git diff and spec revisions."""

import argparse
from datetime import datetime
import json
import subprocess
import sys


def changed_paths(base, head):
    def git(*args):
        return subprocess.check_output(["git", *args])

    def commit(ref):
        return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()

    diff = git("diff", "--name-only", "-z", "--no-relative", "--no-renames", "--no-textconv", "--no-ext-diff",
               commit(base) + "..." + commit(head), "--")
    return set(diff.decode().split("\0")) - {""}


def index(items, field):
    result = {}
    for item in items:
        key = item[field]
        if key in result or not key:
            raise ValueError(f"Duplicate or empty {field}")
        result[key] = item
    return result


def timestamp(value):
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.tzinfo is None:
        raise ValueError("Time zone required for release comparison")
    return instant


def design_rows(design):
    for field in ("criteria", "scenarios", "cases"):
        if not isinstance(design[field], list) or len(design[field]) > 100:
            raise ValueError(f"Expected up to 100 {field}")
    conditions = index(design["criteria"], "number")
    scenarios = index(design["scenarios"], "code")
    cases = index(design["cases"], "code")
    if scenarios.keys() & cases.keys():
        raise ValueError("Scenario and case codes must be distinct")
    numbers = list(conditions) + [case["criterionNumber"] for case in cases.values()]
    if any(type(n) is not int or not 1 <= n <= 9999 for n in numbers):
        raise ValueError("Expected a criterion number from 1 to 9999")
    rows = {n: {"number": n, "ready": [], "draft": []} for n in conditions}
    return rows, scenarios, cases


def spec_codes(item):
    codes = item["specCodes"]
    if not isinstance(codes, list) or any(not isinstance(code, str) or not code.strip() for code in codes):
        raise ValueError("Expected a list of nonblank spec codes")
    return codes


def valid_qa_number(number):
    return type(number) is int and number > 0


def summarize(data, paths):
    # Each batch contains only the revisions in scope, never "the latest" by default.
    specs = index(data["specs"], "code")
    pinned = index(data.get("releaseSpecs", []), "code")
    groups, unresolved, seen = {}, [], set()

    def include(source, code, version):
        spec = specs.get(code)
        fixed = pinned.get(code, {}).get("version", version)
        if (not spec or type(version) is not int or version < 1 or type(fixed) is not int
                or type(spec["version"]) is not int or spec["version"] != version or fixed != version):
            unresolved.append({"source": source, "code": code, "version": version})
            return
        group = groups.setdefault(code, {"version": version, "sources": [], "criteria": []})
        if source not in group["sources"]:
            group["sources"].append(source)

    for change in data.get("changes", []):
        path = change["path"]
        if paths is None or path not in paths:
            raise ValueError("Path outside the selected Git diff")
        seen.add(path)
        include({"path": path}, change.get("code"), change.get("version"))

    # A recorded release can include specs with no Git path or completed request.
    for item in pinned.values():
        numbers = item["qaNumbers"]
        if not isinstance(numbers, list) or any(not valid_qa_number(n) for n in numbers):
            raise ValueError("Expected active QA numbers from the same product")
        source = {"releaseSpec": item["code"], "qaNumbers": sorted(set(numbers))}
        include(source, item["code"], item["version"])

    previous = data.get("previousReleaseAt")
    cutoff = timestamp(previous) if previous is not None else None
    for request in data.get("requests", []):
        if request["status"] != "DONE":
            continue
        if cutoff is not None:
            if not request.get("doneAt"):
                unresolved.append({"source": {"request": request["id"]}, "reason": "missing-done-at"})
                continue
            completed = timestamp(request["doneAt"])
            if completed <= cutoff:
                continue
        # A request can link different QA cards to different features.
        links = {code: [] for code in spec_codes(request)}
        for qa in request.get("qa", []):
            if not valid_qa_number(qa["number"]):
                raise ValueError("Expected a positive integer QA number")
            for code in spec_codes(qa) or [None]:
                numbers = links.setdefault(code, [])
                if qa["number"] not in numbers:
                    numbers.append(qa["number"])
        for code, numbers in (links or {None: []}).items():
            source = {"request": request["id"], "qaNumbers": numbers}
            include(source, code, pinned.get(code, specs.get(code, {})).get("version"))

    for code, group in groups.items():
        design = specs[code].get("design")
        if design is None:
            continue
        rows, scenarios, cases = design_rows(design)
        for case in cases.values():
            row = rows.get(case["criterionNumber"])
            if not row or case["scenarioCode"] not in scenarios:
                unresolved.append({"code": code, "version": group["version"], "case": case["code"]})
                continue
            key = "ready" if case["ready"] is True else "draft"
            row[key].append([case["scenarioCode"], case["code"]])
        group["criteria"] = list(rows.values())

    return {"candidates": groups, "unresolved": unresolved, "uncheckedPaths": sorted((paths or set()) - seen)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Compare a local base ref with HEAD or --head")
    parser.add_argument("--head")
    args = parser.parse_args()
    if args.head and not args.base:
        parser.error("--head requires --base")
    try:
        paths = changed_paths(args.base, args.head or "HEAD") if args.base else None
        print(json.dumps(summarize(json.load(sys.stdin), paths), ensure_ascii=False))
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.CalledProcessError) as error:
        print(f"Impact check incomplete: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
