#!/usr/bin/env python3
"""Load the bundled common profile without network access or user-config edits."""

import json
from pathlib import Path
import re
import sys


def session_context(plugin_root: Path) -> str:
    profile = plugin_root / "skills" / "team-defaults" / "SKILL.md"
    source = profile.read_text(encoding="utf-8")
    if not source.startswith("---\n"):
        raise ValueError("Common profile has no YAML frontmatter")
    body = source.split("---\n", 2)[2].strip()

    # Hooks run in the user's project, so model-facing links need installed paths.
    return re.sub(
        r"\]\((\.\./[^)]+)\)",
        lambda match: f"](<{(profile.parent / match[1]).resolve()}>)",
        body,
    )


def is_antigravity_event(raw_stdin: str) -> bool:
    try:
        data = json.loads(raw_stdin) if raw_stdin.strip() else {}
    except json.JSONDecodeError:
        return False
    return isinstance(data, dict) and data.get("hookEventName") == "SessionStart"


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    raw = "" if sys.stdin.isatty() else sys.stdin.read()
    context = session_context(root)
    if is_antigravity_event(raw):
        payload = {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": context,
                    }
                }
            ]
        }
    else:
        payload = {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": context,
            }
        }
    print(json.dumps(payload, ensure_ascii=False))
