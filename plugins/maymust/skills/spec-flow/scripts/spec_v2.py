"""Read the spec-flow-v2 subset only. Never evaluate YAML or follow embedded links."""

from pathlib import Path
import re


MARKER = "문서 형식 · spec-flow-v2"
FOLDERS = {
    "PRODUCT": "product", "ARCH": "architecture", "API": "api", "MODULE": "modules",
    "RULE": "rules", "ADR": "adr", "RELEASE": "releases",
}
CODE = r"[A-Z0-9]+(?:-[A-Z0-9]+)*"
GROUP = re.compile(rf"## ({CODE}) (\S.*)")
ENTRY = re.compile(rf"- \[({CODE}) ([^\]]+)\]\(([^)]+)\)")
OPERATION = re.compile(rf"## (API-{CODE}-[0-9]+) (GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD) (/[a-zA-Z0-9_:/{{}}.-]*)")
PARAMETER = re.compile(r":[A-Za-z_][\w-]*|\{[A-Za-z_][\w-]*\}", re.ASCII)
PERSONAL_PATH = re.compile(r"(?<![\w./)-])/(?:Users|home|private|etc)/", re.ASCII | re.IGNORECASE)
CHECKBOX = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?\[([ xX]?)\][ \t]+\S")
CHECKED = re.compile(r"^[ \t]*(?:(?:[-*+]|[0-9]+[.)])[ \t]+)?\[[xX]\][ \t]+\S")
LINK = re.compile(r"\[([^\[\]\n]+)\]\(([^()\n]+)\)")
SENSITIVE = re.compile(
    r"[\0\ufffd\u202a-\u202e\u2066-\u2069]|(?:https?|javascript):|\b(?:file|data):(?![ \t]+[가-힣])|</?[a-z][^>]*>"
    r"|\b(?:gh[pousr]_|github_pat_|sk-|AKIA)[\w-]{10,}"
    # Only Korean prose, standalone protocol terms and status codes through the line end.
    r"""|\bbearer(?![ \t]+[가-힣](?:[가-힣 \t`.,!?()|'"‘’“”·/]"""
    r"""|(?<=[ \t(|`"'‘“,·/])(?:Authorization|httpOnly|JWT|HTTP|API|[1-5]\d{2})(?![\w-]))*$)\s+\S"""
    r"|\beyJ[\w-]+\.[\w-]+\.[\w-]+|-----BEGIN (?:\w+ )?PRIVATE KEY-----"
    r'|(?:\b(?:authorization|(?:set-)?cookie|password|(?:access[-_]?|refresh[-_]?)?token|api[-_]?key|(?:client[-_]?)?secret)|비밀번호)["\']?\s*[:=]\s*\S',
    re.ASCII | re.IGNORECASE,
)


def units(text):
    # Same length unit as the HelpDev JavaScript reader, including non-BMP characters.
    return len(text.encode("utf-16-le")) // 2


def normalized(line):
    return re.sub(r"^ {0,3}(#{1,3}|-)[ \t]+", r"\1 ", line.rstrip())


def public_operation(path):
    root, *parts = path[1:].split("/")
    # A parameter ending in '}' before a nested resource is not the start of a local path.
    if not PERSONAL_PATH.match(path):
        nested = re.sub(r"/\{[A-Za-z_][\w-]*\}(?=/(?:users|home)/)", "/id", path, flags=re.ASCII)
        return not PERSONAL_PATH.search(nested)
    # Multiple static names are ambiguous with paths inside a personal folder.
    return (root in {"users", "home"}
            and all(re.fullmatch(r"[a-zA-Z0-9_][\w-]*", part, re.ASCII) or PARAMETER.fullmatch(part) for part in parts)
            and (len(parts) == 1 or parts[0] == "me" or any(PARAMETER.fullmatch(part) for part in parts)))


def has_personal_path(line, api):
    if api and (operation := OPERATION.fullmatch(normalized(line))):
        path = operation[3]
        if "//" in path or any(part in {".", ".."} for part in path.split("/")):
            return True
        return bool(PERSONAL_PATH.search(path)) and not public_operation(path)
    if not PERSONAL_PATH.search(line):
        return False
    if api and normalized(line).startswith("## "):
        return True
    paths = re.sub(r"\b(?:GET|POST|PATCH|PUT|DELETE) /users/:id(?:/access)?(?=$|[\s`.,)가-힣])", "", line, flags=re.ASCII)
    return bool(PERSONAL_PATH.search(paths))


def unsafe(line, api=False):
    if SENSITIVE.search(line) or has_personal_path(line, api):
        return True
    domains = re.findall(r"(?<=[\w.+-])@([\w-]+(?:\.[\w-]+)+)", line, re.ASCII)
    return any(not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-z\d-]+(?:\.\d+)*)?", d, re.I) for d in domains)


def front_matter(lines, path, code, title):
    keys = {"id", "title", "domain", "status", "apis", "modules", "refs"}
    if len(lines) < 10 or lines[0] != "---" or lines[8] != "---":
        raise ValueError(f"{path} 파일 처음에 ---로 감싼 7개 필드가 필요합니다.")
    data = {}
    field_lines = {}
    for n, line in enumerate(lines[1:8], 2):
        key, sep, value = line.partition(": ")
        if not sep or key not in keys or key in data or value != value.strip():
            raise ValueError(f"{path}:{n} 헤더 키 중복 또는 잘못된 값")
        if key in ("apis", "modules", "refs"):
            if not re.fullmatch(rf"\[(?:{CODE}(?:, *{CODE})*)?\]", value):
                raise ValueError(f"{path}:{n} {key}에는 ID의 인라인 목록이 필요합니다.")
            value = [item.strip() for item in value[1:-1].split(",")] if value != "[]" else []
            if len(value) != len(set(value)):
                raise ValueError(f"{path}:{n} {key}에 중복된 ID가 있습니다.")
        data[key] = value
        field_lines[key] = n
    if title[0] in "!&*|>{}[]#'\"" or " #" in title or ": " in title:
        raise ValueError(f"{path} title에는 평문 제목만 사용하세요.")
    if (data["id"], data["title"], data["domain"]) != (code, title, path.parent.name):
        raise ValueError(f"{path} 헤더와 목차 ID·제목·도메인을 대조하세요.")
    if data["status"] not in {"active", "draft", "deprecated"}:
        raise ValueError(f"{path} status는 active, draft, deprecated 중 하나입니다.")
    return data, field_lines


def sections(lines, path, title, first_line=1):
    if not lines or lines[0] != "# " + title:
        raise ValueError(f"{path}:{first_line} 첫 제목을 목차와 맞추세요.")
    for number, line in enumerate(lines[1:], first_line + 1):
        if line.startswith("# "):
            raise ValueError(f"{path}:{number} 문서 첫 줄에만 1단계 제목을 적으세요.")
    starts = [i for i, line in enumerate(lines) if line.startswith(("## ", "### "))]
    for i, end in zip(starts, starts[1:] + [len(lines)]):
        yield first_line + i, lines[i], lines[i+1:end]


def check_api_mentions(body, path, first_line, unlisted_apis):
    for number, line in enumerate(body, first_line):
        for operation in re.findall(rf"(?<![A-Za-z0-9-])API-{CODE}(?![A-Za-z0-9-])", line):
            if operation in unlisted_apis:
                raise ValueError(f"{path}:{number} 진입과 API에서 언급한 {operation} 항목을 헤더의 apis 목록에 추가하세요.")


def check_design(lines, path, title, is_test, first_line=1, unlisted_apis=()):
    required = {"시나리오", "테스트 케이스"} if is_test else {"목적과 범위", "진입과 API", "근거", "인수 조건"}
    if is_test:
        for number, line in enumerate(lines, first_line):
            if CHECKED.match(line.replace("`", "")):
                raise ValueError(f"{path}:{number} 테스트 설계에는 완료 체크를 표시하지 않습니다.")
    counts = set()
    section = None
    if not is_test and not next((row for row in lines[1:] if row), "").startswith("## "):
        raise ValueError(f"{path} 제목 다음에 2단계 제목을 적으세요.")
    for number, heading, body in sections(lines, path, title, first_line):
        location = f"{path}:{number}"
        if heading.startswith("## "):
            section = heading[3:]
            if section in required:
                if section in {"목적과 범위", "진입과 API", "근거"} and not any(body):
                    raise ValueError(f"{location} {section} 본문이 비었습니다.")
                required.remove(section)
            if section == "진입과 API" and unlisted_apis:
                check_api_mentions(body, path, number + 1, unlisted_apis)
            continue
        kind = heading[4:6]
        expected = {"TS": "시나리오", "TC": "테스트 케이스"} if is_test else {"AC": "인수 조건"}
        if not heading.startswith(f"### {kind}-") or expected.get(kind) != section or not any(body):
            raise ValueError(f"{location} {kind}의 위치와 본문을 확인하세요.")
        counts.add(kind)
        if kind == "TS" and not any(re.search(r"(?<![A-Za-z0-9-])AC-[1-9]\d*(?![A-Za-z0-9-])", line) for line in body):
            raise ValueError(f"{location} {heading.split()[1]}에 인수 조건 번호를 인용하세요.")
        if kind == "TC":
            if not any(re.match(r"^[ \t]*[1-9]\d*[.)][ \t]+\S", line) for line in body):
                raise ValueError(f"{location} {heading.split()[1]}에 번호가 붙은 조작 단계를 작성하세요.")
            if not any(CHECKBOX.match(line.replace("`", "")) for line in body):
                raise ValueError(f"{location} {heading.split()[1]}의 기대값은 빈 체크박스로 작성하세요.")
    if required or counts != ({"TS", "TC"} if is_test else {"AC"}):
        raise ValueError(f"{path} 필수 섹션과 AC·TS·TC 항목을 확인하세요.")


class ProductDocs:
    def __init__(self, root):
        self.root = root
        self.size = 0
        self.backrefs = {}
        self.kinds = {}
        self.operations = {}

    def local_file(self, relative):
        # Relative paths also occur in prose. Check existence only; never open their targets.
        if not re.fullmatch(r"(?:(?:[a-zA-Z0-9_-]+|\.\.)/)*[a-zA-Z0-9_-]+\.md", relative.as_posix()):
            raise ValueError("문서 링크에 docs 안의 상대 Markdown 경로를 사용하세요.")
        path = self.root
        for part in relative.parts:
            if part == ".." and path == self.root:
                raise ValueError("문서 루트 밖을 가리키는 경로입니다.")
            path = path.parent if part == ".." else path / part
            if path.is_symlink():
                raise ValueError("문서 루트 밖 또는 심볼릭 링크를 가리키는 경로입니다.")
        if not path.is_file():
            raise ValueError(f"{path} 일반 파일을 찾지 못했습니다.")
        return path

    def read(self, relative):
        path = self.local_file(relative)
        size = path.stat().st_size
        self.size += size
        if not 0 < size <= 128 * 1024 or self.size > 8 * 1024 * 1024:
            raise ValueError(f"{path} 파일 크기 또는 전체 문서 용량을 확인하세요.")
        lines = path.read_text(encoding="utf-8").split("\n")
        api = relative.parent == Path("api")
        for n, line in enumerate(lines, 1):
            if units(line) > 8192:
                raise ValueError(f"{path}:{n} 한 행에 8192자를 초과할 수 없습니다.")
            if "](" in line:
                for match in LINK.finditer(line):
                    target = Path(match[2])
                    if not re.fullmatch(r"(?:\.\./)*(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.md", match[2]):
                        raise ValueError(f"{path}:{n} 문서 상대 경로를 확인하세요.")
                    try:
                        self.local_file(relative.parent / target)
                    except ValueError as error:
                        raise ValueError(f"{path}:{n} 문서 링크 오류. {error}") from error
                line = LINK.sub(r"\1", line)
                if relative not in {Path("README.md"), Path("features/index.md")}:
                    lines[n-1] = line
                if "](" in line:
                    raise ValueError(f"{path}:{n} 지원하지 않는 Markdown 링크입니다.")
            if re.match(r"\s*(?:`{3,}|~{3,})", line) or unsafe(line, api) or unsafe(line.replace("`", ""), api):
                raise ValueError(f"{path}:{n} 코드 블록·HTML·외부 주소·민감값 여부를 확인하세요.")
        return [normalized(line) for line in lines]

    def register(self, code, kind):
        if code in self.kinds or len(code) > 40:
            raise ValueError(f"{code} ID 중복 또는 길이 초과")
        self.kinds[code] = kind
        self.backrefs[code] = set()

    def catalog(self, feature=False):
        index = Path("features/index.md" if feature else "README.md")
        lines = self.read(index)
        if not lines or not re.fullmatch(r"# \S.*", lines[0]):
            raise ValueError(f"{index} 첫 줄에 제목이 필요합니다.")
        if not feature:
            if next((s for s in lines[1:] if s.strip()), "") != MARKER:
                raise ValueError(f"{index}의 제품명 다음 줄에 '{MARKER}'를 적으세요.")
            if not any("[기능명세](features/index.md)" in line and not line.startswith("- [") for line in lines):
                raise ValueError(f"{index}에 기능 목차 링크가 없습니다.")
        group, seen, count = None, set(), 0
        for n, line in enumerate(lines, 1):
            if line.startswith("## "):
                heading = GROUP.fullmatch(line)
                group = heading[1] if heading and units(heading[2]) <= 100 else None
            if not line.startswith("- ["):
                continue
            item = ENTRY.fullmatch(line)
            if not item or not group or len(group) > 40 or (not feature and group not in FOLDERS):
                raise ValueError(f"{index}:{n} 등록 형식과 상위 제목을 확인하세요.")
            code, title, target = item.groups()
            if not 1 <= units(title) <= 200 or not title.strip() or title != title.strip() or target in seen:
                raise ValueError(f"{index}:{n} 제목 또는 중복 경로를 확인하세요.")
            if feature:
                valid = target == f"{group.lower()}/{code}.md"
            else:
                valid = code.startswith(group + "-") and re.fullmatch(rf"{FOLDERS[group]}/[a-z0-9][a-z0-9-]*\.md", target)
            count += 1
            if not valid or count > (500 if feature else 200):
                raise ValueError(f"{index}:{n} ID·경로 또는 등록 한도를 확인하세요.")
            self.register(code, "FEATURE" if feature else group)
            seen.add(target)
            yield code, title, index.parent / target
        if feature and not count:
            raise ValueError(f"{index} 등록한 기능이 없습니다.")

    def document(self, code, title, path):
        lines = self.read(path)
        level = self.kinds[code]
        if not any(line.strip() and not line.startswith("#") for line in lines[1:]):
            raise ValueError(f"{path} 문서 본문이 비었습니다.")
        count = 0
        for number, heading, body in sections(lines, path, code + " " + title):
            if not heading.startswith("## ") or not any(body):
                raise ValueError(f"{path}:{number} 2단계 제목과 본문을 확인하세요.")
            if level == "API":
                match = OPERATION.fullmatch(heading)
                if not match or not re.fullmatch(re.escape(code) + "-[0-9]+", match[1]):
                    raise ValueError(f"{path}:{number} API 작업 ID·메서드·경로를 확인하세요.")
                self.register(match[1], "OPERATION")
                self.operations[match[1]] = code
                count += 1
        if level == "API" and not count:
            raise ValueError(f"{path} 등록된 API 작업이 없습니다.")

    def features(self):
        for entry in self.catalog():
            self.document(*entry)
        paths = set()
        for code, title, path in self.catalog(feature=True):
            test_path = Path("tests") / path.relative_to("features")
            paths.update([path, test_path])
            lines, tests = self.read(path), self.read(test_path)
            meta, field_lines = front_matter(lines, path, code, title)
            for field, allowed in [("apis", {"OPERATION"}), ("modules", {"MODULE"}),
                                   ("refs", FOLDERS.keys() - {"API", "MODULE"})]:
                for target in meta[field]:
                    if self.kinds.get(target) not in allowed:
                        raise ValueError(f"{path}:{field_lines[field]} {field}의 {target} 대상이나 유형을 확인하세요.")
                    self.backrefs[target].add(code)
                    if field == "apis":
                        self.backrefs[self.operations[target]].add(code)
            heading = code + " " + title
            start = next((i for i in range(9, len(lines)) if lines[i]), len(lines))
            body = lines[start:]
            check_design(body, path, heading, False, first_line=start + 1,
                         unlisted_apis=self.operations.keys() - meta["apis"])
            check_design(tests, test_path, heading, True)
            # Replace only the test title so its preamble stays separate and line numbers stay intact.
            rows = [(f"{path}:{n}", line) for n, line in enumerate(body, start + 1)]
            tests[0] = "## 테스트 안내"
            rows.extend((f"{test_path}:{n}", line) for n, line in enumerate(tests, 1))
            yield path, heading, rows
        for kind in ("features", "tests"):
            for group in sorted((self.root / kind).iterdir()):
                if group.is_symlink() or not group.is_dir():
                    continue
                for file in sorted(group.glob("*.md")):
                    if file.name != "README.md" and re.fullmatch(CODE, file.stem) and file.relative_to(self.root) not in paths:
                        raise ValueError(f"{file} 기능 목차에 등록되지 않은 파일입니다.")
