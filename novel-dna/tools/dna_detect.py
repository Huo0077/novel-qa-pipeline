#!/usr/bin/env python3
"""DNA detection — post-writing three-tier homogenization check.

Usage:
  python dna_detect.py --project-root <path> --chapter-file <path>
Output: JSON detection report to stdout.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import ensure_dir, parse_args, read_json, write_json, resolve_project_root, chapter_no_from_name
from ai_patterns import detect_ai_patterns, calculate_ai_score


def read_chapter_text(filepath: Path) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def detect_l1(text: str) -> dict:
    matches = detect_ai_patterns(text)
    score = calculate_ai_score(matches, len(text))
    return {
        "enabled": True,
        "score": score,
        "total_matches": len(matches),
        "matches_per_category": _group_by_category(matches),
        "top_issues": matches[:10],
        "passed": score < 15.0,
    }


def detect_l2(project_root: Path, text: str, current_ch: int) -> dict:
    dna_dir = project_root / ".novel-dna"
    up_path = dna_dir / "used-patterns.json"
    if not up_path.exists():
        return {"enabled": True, "flags": [], "passed": True, "message": "no pattern history yet"}

    used = read_json(up_path)
    flags = []
    for p in used.get("patterns", []):
        cooldown_until = p.get("cooldown_until", 0)
        if current_ch <= cooldown_until:
            pattern_keywords = _pattern_keywords(p.get("pattern", ""))
            if any(kw in text for kw in pattern_keywords):
                flags.append({
                    "pattern": p["pattern"],
                    "previously_used_in": p.get("used_in", []),
                    "cooldown_until": cooldown_until,
                    "severity": "medium",
                })

    return {"enabled": True, "flags": flags, "total_flags": len(flags), "passed": len(flags) == 0}


def detect_l3(project_root: Path, text: str) -> dict:
    mm_dir = project_root / ".mindmap" / "characters"
    if not mm_dir.exists():
        return {"enabled": True, "flags": [], "passed": True, "message": "no character data yet"}

    flags = []
    char_idx_path = mm_dir / "index.json"
    if not char_idx_path.exists():
        return {"enabled": True, "flags": [], "passed": True}

    char_idx = read_json(char_idx_path)
    for char_name in char_idx.get("characters", []):
        char_path = mm_dir / f"{char_name}.json"
        if not char_path.exists():
            continue
        char = read_json(char_path)
        dna = char.get("personality_dna", {})
        forbidden = dna.get("forbidden_behaviors", [])
        for fb in forbidden:
            if _behavior_match(fb, text, char_name):
                flags.append({
                    "character": char_name,
                    "forbidden_behavior": fb,
                    "severity": "medium",
                    "detail": f"{char_name}出现禁止行为: {fb}"
                })

    return {"enabled": True, "flags": flags, "total_flags": len(flags), "passed": len(flags) == 0}


def _group_by_category(matches: list) -> dict:
    groups = {}
    for m in matches:
        cat = m["category"]
        groups[cat] = groups.get(cat, 0) + 1
    return groups


def _pattern_keywords(pattern_name: str) -> List[str]:
    mapping = {
        "装弱者反杀": ["隐藏实力", "假装不敌", "示弱"],
        "偶遇奇遇": ["意外发现", "无意中", "奇遇"],
        "大比夺冠": ["比试", "大比", "比武", "夺冠", "第一名"],
        "拍卖会捡漏": ["拍卖会", "拍卖行", "捡漏"],
    }
    return mapping.get(pattern_name, [pattern_name])


def _behavior_match(behavior: str, text: str, char_name: str) -> bool:
    patterns = {
        "不会求饶": char_name + r".{1,20}(求饶|饶命|放过我|饶了我)",
        "不会背叛朋友": char_name + r".{1,20}(背叛|出卖|背弃).{1,10}(朋友|同伴|兄弟)",
        "不会欺凌无辜": char_name + r".{1,20}(欺负|欺凌|欺压|羞辱).{1,10}(无辜|百姓|平民|弱者)",
    }
    pat = patterns.get(behavior)
    if pat:
        return bool(re.search(pat, text))
    return False


def run_detection(project_root: Path, chapter_file: Path) -> dict:
    text = read_chapter_text(chapter_file)
    ch_no = chapter_no_from_name(chapter_file.name) or 0

    l1 = detect_l1(text)
    l2 = detect_l2(project_root, text, ch_no)
    l3 = detect_l3(project_root, text)

    need_repair = False
    if l1.get("enabled") and not l1.get("passed", True):
        need_repair = True
    if l2.get("enabled") and not l2.get("passed", True):
        need_repair = True
    if l3.get("enabled") and not l3.get("passed", True):
        need_repair = True

    dna_dir = project_root / ".novel-dna"
    ensure_dir(dna_dir)
    report = {
        "ok": True,
        "chapter": ch_no,
        "chapter_file": str(chapter_file),
        "l1_ai_flavor": l1,
        "l2_self_repeat": l2,
        "l3_character_deviation": l3,
        "need_repair": need_repair,
        "generated_at": datetime.now().isoformat(),
    }
    write_json(dna_dir / f"detection_report_ch{ch_no:03d}.json", report)

    manifest_path = dna_dir / "dna-manifest.json"
    if manifest_path.exists():
        m = read_json(manifest_path)
        m["updated_at"] = datetime.now().isoformat()
        write_json(manifest_path, m)

    return report


if __name__ == "__main__":
    args = parse_args("project_root", "chapter_file")
    root = resolve_project_root(args.get("project_root"))
    ch_file = Path(args["chapter_file"])
    if not ch_file.exists():
        print(json.dumps({"ok": False, "error": f"chapter file not found: {ch_file}"}))
        sys.exit(1)
    report = run_detection(root, ch_file)
    print(json.dumps(report, ensure_ascii=False, indent=2))
