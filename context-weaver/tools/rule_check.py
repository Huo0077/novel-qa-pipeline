#!/usr/bin/env python3
"""World rule checker — detect chapter violations of world-building hard rules.

Usage:
  python rule_check.py --project-root <path> --chapter-file <path>
Output: JSON violation report.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import parse_args, read_json, write_json, resolve_project_root, chapter_no_from_name


def read_text(filepath: Path) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def load_rules(project_root: Path) -> List[Dict]:
    rules_path = project_root / ".mindmap" / "world-rules.json"
    if not rules_path.exists():
        return []
    return read_json(rules_path).get("rules", [])


def check_rules(project_root: Path, chapter_file: Path) -> Dict:
    text = read_text(chapter_file)
    ch_no = chapter_no_from_name(chapter_file.name) or 0
    rules = load_rules(project_root)
    all_violations = []
    now = datetime.now().isoformat()

    # Keyword-based violation checks
    violation_patterns = {
        "灵力限制": [
            (re.compile(r"(筑基|练气|凝气).{1,20}(金丹|元婴)级.{1,10}(法宝|法器|兵器|武器)"), "跨境界使用法宝"),
            (re.compile(r"(筑基|练气).{1,20}(驱动|使用|催动|发动).{1,20}(金丹|元婴)"), "跨境界驱动"),
        ],
    }

    for rule in rules:
        rule_text = rule["rule"]
        found = False
        for pattern_name, checks in violation_patterns.items():
            if pattern_name in rule_text:
                for pat, desc in checks:
                    for m in pat.finditer(text):
                        ctx = text[max(0, m.start()-30): m.end()+30]
                        all_violations.append({
                            "rule_id": rule["id"],
                            "rule_text": rule_text,
                            "violation_type": desc,
                            "match": m.group(),
                            "context": ctx.strip(),
                            "severity": "hard" if rule.get("type") == "hard_limit" else "soft",
                        })
                found = True
        if not found:
            pass  # Generic rule — no programmatic check yet

    for rule in rules:
        rule["last_verified_chapter"] = ch_no
    if rules:
        write_json(project_root / ".mindmap" / "world-rules.json", {"rules": rules})

    result = {
        "ok": True,
        "chapter": ch_no,
        "rules_checked": len(rules),
        "violations_found": len(all_violations),
        "violations": all_violations,
        "need_fix": len(all_violations) > 0,
    }
    return result


if __name__ == "__main__":
    args = parse_args("project_root", "chapter_file")
    root = resolve_project_root(args.get("project_root"))
    ch_file = Path(args["chapter_file"])
    if not ch_file.exists():
        print(json.dumps({"ok": False, "error": f"chapter file not found: {ch_file}"}))
        sys.exit(1)
    result = check_rules(root, ch_file)
    print(json.dumps(result, ensure_ascii=False, indent=2))
