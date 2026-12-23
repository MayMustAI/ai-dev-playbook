"""Read-only link checks for the bundled spec-flow Markdown layout."""

import argparse
from pathlib import Path
import re
import sys

from spec_v2 import CODE, ENTRY, GROUP, ProductDocs

ITEM = re.compile(r"### (AC-[1-9][0-9]*|TS-0*[1-9][0-9]*) \S.*")
CASE = re.compile(r"### (TC-0*[1-9][0-9]*) \((TS-0*[1-9][0-9]*), (AC-[1-9][0-9]*)\) \S.*")


def lines(path):
    """Ignore fenced examples when reading the flat headings and index."""
    fence = ""
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if fence:
            marker = line.strip()
            if len(marker) >= len(fence) and set(marker) == {fence[0]}:
                fence = ""
        elif match := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = match[1]
        else:
            yield n, re.sub(r"^ {0,3}(#{1,3}|-)[ \t]+", r"\1 ", line.rstrip())
    if fence:
        raise ValueError(f"{path}: 코드 블록을 닫아 주세요.")


def check_feature(path, title, content=None):
    ids, used, mentions = {}, {}, {}
    pairs, headings = set(), []
    scenario = None
    cases_location = path
    if content is None:
        content = ((f"{path}:{n}", line) for n, line in lines(path))
    for location, line in content:
        if line.startswith(("# ", "## ", "### ")):
            scenario = None
        if line == "## 테스트 케이스":
            cases_location = location
        if scenario:
            for ac in re.findall(r"(?<![A-Za-z0-9-])AC-[0-9]+(?![A-Za-z0-9-])", line):
                mentions.setdefault((scenario, ac), location)
        if line.startswith("# "):
            headings.append(line[2:])
        if not line.startswith(("### AC-", "### TS-", "### TC-")):
            continue
        match = ITEM.fullmatch(line) or CASE.fullmatch(line)
        if not match:
            yield f"{location} AC·TS·TC 제목 형식을 확인하세요."
            continue
        code, *refs = match.groups()
        if code in ids:
            yield f"{location} {code} 중복"
        ids.setdefault(code, location)
        if code.startswith("TS-"):
            scenario = code
        elif refs:
            pairs.add(tuple(refs))
            for ref in refs:
                used.setdefault(ref, location)
    for ts, ac in sorted(mentions.keys() - pairs):
        yield f"{mentions[ts, ac]} {ts} 본문의 {ac}에 대응하는 TC가 없습니다."
    if headings != [title]:
        yield f"{path} 제목은 목차와 같은 '# {title}' 한 개여야 합니다."
    if not used:
        yield f"{cases_location} 연결된 TC가 없습니다."
    for code in sorted(used.keys() - ids.keys()):
        yield f"{used[code]} 이 기능에 없는 {code} 참조"
    for code in sorted(ids.keys() - used.keys()):
        if not code.startswith("TC-"):
            yield f"{ids[code]} {code}에 연결된 TC가 없습니다."


def check_legacy(root):
    index = root / "index.md"
    if root.is_symlink() or index.is_symlink() or not index.is_file():
        yield f"{index} 제품 목차 파일을 찾을 수 없습니다."
        return
    group = None
    features, paths = set(), set()
    for n, line in lines(index):
        if line.startswith("## "):
            heading = GROUP.fullmatch(line)
            group = heading[1] if heading else None
        if not line.startswith("- ["):
            continue
        entry = ENTRY.fullmatch(line)
        if not group or not entry:
            yield f"{index}:{n} 상위 기능 제목과 세부 기능 링크 형식을 확인하세요."
            continue
        code, name, target = entry.groups()
        if not name.strip():
            yield f"{index}:{n} {code}에 기능 이름이 필요합니다."
        if code in features:
            yield f"{index}:{n} {code} 중복"
            continue
        features.add(code)
        # Only read the expected product-local path. Never follow links in the document.
        if target != f"{group}/{code}.md":
            yield f"{index}:{n} {code}의 경로는 {group}/{code}.md 입니다."
            continue
        path = root / group / f"{code}.md"
        if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
            yield f"{index}:{n} {target} 파일을 찾을 수 없거나 심볼릭 링크입니다."
            continue
        paths.add(path)
        yield from check_feature(path, f"{code} {name}")
    if not paths:
        yield f"{index} 확인 가능한 세부 기능이 없습니다."
    for folder in sorted(root.iterdir()):
        if folder.is_symlink() or not folder.is_dir() or not re.fullmatch(CODE, folder.name):
            continue
        for path in sorted(folder.glob("*.md")):
            if re.fullmatch(CODE, path.stem) and path not in paths:
                yield f"{path} 목차에서 연결되지 않은 기능입니다."


def validate(root, related):
    if root.is_symlink():
        raise ValueError("명세 루트에 심볼릭 링크를 지정할 수 없습니다.")
    # When invoked at the docs root we never fall back to old data on a v2 error.
    legacy_index = (root / "index.md").is_file() and not (root / "README.md").exists()
    if root.name == "specs" or (legacy_index and root.name != "docs" and not (root / "features").exists()):
        if related:
            raise ValueError("--related는 제품 문서 v2에서만 지원합니다.")
        return list(check_legacy(root))
    product = ProductDocs(root)
    issues = []
    for path, heading, rows in product.features():
        issues.extend(check_feature(path, heading, rows))
    if related and not issues:
        if related not in product.backrefs or product.kinds[related] == "FEATURE":
            raise ValueError("--related에는 문서 또는 API 작업 ID를 지정하세요.")
        print(related, "→", ", ".join(sorted(product.backrefs[related])) or "연결한 기능 없음")
    return issues


def main():
    parser = argparse.ArgumentParser(description="제품 문서와 기능별 AC·TS·TC 연결 검사")
    parser.add_argument("root", type=Path, help="v2 문서 루트 docs 또는 기존 docs/specs")
    parser.add_argument("--related", help="v2 문서·API 작업 ID를 참조하는 기능 목록 표시")
    args = parser.parse_args()
    try:
        issues = validate(args.root, args.related)
    except (OSError, ValueError) as error:
        issues = [str(error)]
    if issues:
        print(*issues, sep="\n", file=sys.stderr)
        return 1
    print("목차와 AC·TS·TC 연결을 확인했습니다. 제품 동작은 검사하지 않았습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
