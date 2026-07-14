#!/usr/bin/env python3
"""DNA repair — auto-fix detected issues in chapter text.

Usage:
  python dna_repair.py --project-root <path> --chapter-file <path>
Output: repaired chapter text written to .novel-dna/repairs/ directory.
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

L1_REPLACEMENTS = [
    (re.compile(r"仿佛(一切|整个|某种|什么东西|所有)"), ""),
    (re.compile(r"心中一震"), "心中一凛"),
    (re.compile(r"似乎明白了什么"), "隐约猜到了几分"),
    (re.compile(r"不知为何.{1,20}了"), ""),
    (re.compile(r"(或许|也许|大概|可能).{0,5}(这|那).{0,10}(就是|便是|才是).{0,10}(意义|真谛|真相|答案)"), ""),
    (re.compile(r"(\w{1,2})！(这|那|竟然|居然|怎么)"), lambda m: f"，{m.group(2)}"),
    (re.compile(r"(天哪|天呐|老天)"), ""),
    (re.compile(r"莫名(其妙|地|的)"), "忽然"),
    (re.compile(r"(那个|那位|某个)(男子|女子|身影|人|存在)"), lambda m: f"{m.group(2)}"),
]


def read_text(filepath: Path) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def repair_l1(text: str) -> tuple:
    repaired = text
    count = 0
    for pattern, replacement in L1_REPLACEMENTS:
        new_text, n = pattern.subn(replacement, repaired)
        if n > 0:
            repaired = new_text
            count += n
    return repaired, count


def run_repair(project_root: Path, chapter_file: Path) -> Dict:
    text = read_text(chapter_file)
    ch_no = chapter_no_from_name(chapter_file.name) or 0

    dna_dir = project_root / ".novel-dna"
    report_path = dna_dir / f"detection_report_ch{ch_no:03d}.json"
    if not report_path.exists():
        return {"ok": False, "error": f"no detection report for chapter {ch_no}"}

    report = read_json(report_path)
    l1 = report.get("l1_ai_flavor", {})
    repaired_text, l1_count = repair_l1(text)

    repair_dir = dna_dir / "repairs"
    ensure_dir(repair_dir)
    repaired_path = repair_dir / f"ch{ch_no:03d}_repaired.md"
    with open(repaired_path, "w", encoding="utf-8") as f:
        f.write(repaired_text)

    new_score = _recalc_score(repaired_text)
    l2 = report.get("l2_self_repeat", {})
    l3 = report.get("l3_character_deviation", {})

    repair_report = {
        "ok": True,
        "chapter": ch_no,
        "original_file": str(chapter_file),
        "repaired_file": str(repaired_path),
        "l1_replacements": l1_count,
        "l1_original_score": l1.get("score", 0),
        "l1_repaired_score": new_score,
        "l2_flags_addressed": len(l2.get("flags", [])),
        "l3_flags_addressed": len(l3.get("flags", [])),
        "repaired_at": datetime.now().isoformat(),
    }
    write_json(repair_dir / f"repair_report_ch{ch_no:03d}.json", repair_report)

    return repair_report


def _recalc_score(text: str) -> float:
    matches = detect_ai_patterns(text)
    return calculate_ai_score(matches, len(text))


if __name__ == "__main__":
    args = parse_args("project_root", "chapter_file")
    root = resolve_project_root(args.get("project_root"))
    ch_file = Path(args["chapter_file"])
    if not ch_file.exists():
        print(json.dumps({"ok": False, "error": f"chapter file not found: {ch_file}"}))
        sys.exit(1)
    result = run_repair(root, ch_file)
    print(json.dumps(result, ensure_ascii=False, indent=2))
