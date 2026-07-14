#!/usr/bin/env python3
"""Foreshadow scanner — detect planted and resolved foreshadows in a chapter.

Usage:
  python foreshadow_scan.py --project-root <path> --chapter-file <path>
Output: JSON scan report with planted[] and resolved[] lists.
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import ensure_dir, parse_args, read_json, write_json, resolve_project_root, chapter_no_from_name

PLANT_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"(?:似乎|隐约|莫名|隐隐|总觉得).{1,40}(?:不对劲|奇怪|熟悉|在哪里见过|不简单|不一般|有问题)"), "暗示异常"),
    (re.compile(r"(?:他|她|叶凡).{1,20}(?:不知道|没想到|不会想到|怎么也没想到).{1,50}(?:。|！)"), "读者知情但角色不知"),
    (re.compile(r"(?:如果|倘若|假若|要是).{1,30}(?:或许|也许|可能).{1,30}(?:。|！)"), "条件性暗示"),
    (re.compile(r"(?:戒指|项链|武器|秘籍|令牌|玉简|丹药|古书|残卷|地图|钥匙).{1,30}(?:隐藏|秘密|来历|特殊|古怪|上古|神秘)"), "特殊物品"),
    (re.compile(r"(?:暂时|暂且|先|眼下|目前).{1,20}(?:不管|不理|放下|忘记|以后再说|来日方长)"), "暂缓处理"),
]

RESOLVE_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"(?:原来|终于|总算|到头来|说到底|归根结底).{1,40}(?:就是|是因为|来自于|起源于)"), "真相揭示"),
    (re.compile(r"(?:难道|莫非|竟然|居然是|还真的是|果然|果不其然).{1,40}(?:。|！)"), "确认性揭示"),
    (re.compile(r"(?:这才|这时|此刻|直到.{1,20}才).{1,30}(?:明白|恍然大悟|想起|回忆起|理解了)"), "角色领悟"),
]


def read_chapter_text(filepath: Path) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def ensure_foreshadow_dirs(project_root: Path):
    base = project_root / ".context-weaver" / "foreshadows"
    for d in ["active", "resolved", "abandoned"]:
        ensure_dir(base / d)
    return base


def scan_plants(text: str, chapter_no: int) -> List[Dict]:
    found = []
    for pattern, hint_type in PLANT_PATTERNS:
        for m in pattern.finditer(text):
            ctx = text[max(0, m.start() - 30): m.end() + 30]
            found.append({
                "type": hint_type,
                "match": m.group(),
                "position": m.start(),
                "context": ctx.strip(),
            })
    return found


def scan_resolutions(text: str, chapter_no: int) -> List[Dict]:
    found = []
    for pattern, hint_type in RESOLVE_PATTERNS:
        for m in pattern.finditer(text):
            ctx = text[max(0, m.start() - 30): m.end() + 30]
            found.append({
                "type": hint_type,
                "match": m.group(),
                "position": m.start(),
                "context": ctx.strip(),
            })
    return found


def load_active_foreshadows(foreshadow_dir: Path) -> List[Dict]:
    active_dir = foreshadow_dir / "active"
    foreshadows = []
    if active_dir.exists():
        for f in active_dir.iterdir():
            if f.suffix == ".json":
                foreshadows.append(read_json(f))
    return foreshadows


def match_resolution(resolve_item: Dict, active: List[Dict]) -> Optional[str]:
    if not active:
        return None
    words = set(resolve_item["context"])
    best_id, best_score = None, 0
    for f in active:
        f_words = set(f.get("description", ""))
        score = len(words & f_words) / max(len(f_words), 1)
        if score > best_score:
            best_score = score
            best_id = f["id"]
    return best_id if best_score > 0.05 else None


def run_foreshadow_scan(project_root: Path, chapter_file: Path) -> Dict:
    text = read_chapter_text(chapter_file)
    ch_no = chapter_no_from_name(chapter_file.name) or 0
    fs_dir = ensure_foreshadow_dirs(project_root)
    now = datetime.now().isoformat()

    plants = scan_plants(text, ch_no)
    new_foreshadows = []
    for i, p in enumerate(plants):
        fid = f"F{ch_no:03d}-{i+1:02d}"
        fs_data = {
            "id": fid,
            "description": p["context"][:100],
            "planted_in": ch_no,
            "category": p["type"],
            "characters_involved": [],
            "priority": "medium",
            "status": "active",
            "planned_resolution": ch_no + 20,
            "resolution_clues": [],
            "reminders": [],
            "reminder_interval": 10,
            "stale_after_chapters": 30,
            "created_at": now,
            "resolved_at": None,
            "resolved_in": None,
        }
        write_json(fs_dir / "active" / f"{fid}.json", fs_data)
        new_foreshadows.append(fs_data)

    resolutions = scan_resolutions(text, ch_no)
    active = load_active_foreshadows(fs_dir)
    resolved_ids = []
    for r in resolutions:
        matched = match_resolution(r, active)
        if matched:
            resolved_ids.append(matched)

    for fid in resolved_ids:
        active_path = fs_dir / "active" / f"{fid}.json"
        resolved_path = fs_dir / "resolved" / f"{fid}.json"
        if active_path.exists():
            fs = read_json(active_path)
            fs["status"] = "resolved"
            fs["resolved_at"] = now
            fs["resolved_in"] = ch_no
            write_json(resolved_path, fs)
            os.remove(active_path)

    stale = []
    for f in active:
        if ch_no - f.get("planted_in", ch_no) > f.get("stale_after_chapters", 30):
            stale_path = fs_dir / "abandoned" / f"{f['id']}.json"
            f["status"] = "abandoned"
            write_json(stale_path, f)
            if (fs_dir / "active" / f"{f['id']}.json").exists():
                os.remove(fs_dir / "active" / f"{f['id']}.json")
            stale.append(f["id"])

    report = {
        "ok": True,
        "chapter": ch_no,
        "new_foreshadows_planted": len(new_foreshadows),
        "new_plant_details": [f["description"] for f in new_foreshadows],
        "resolved_foreshadows": resolved_ids,
        "stale_abandoned": stale,
        "active_count": len(load_active_foreshadows(fs_dir)),
    }
    return report


if __name__ == "__main__":
    args = parse_args("project_root", "chapter_file")
    root = resolve_project_root(args.get("project_root"))
    ch_file = Path(args["chapter_file"])
    if not ch_file.exists():
        print(json.dumps({"ok": False, "error": f"chapter file not found: {ch_file}"}))
        sys.exit(1)
    report = run_foreshadow_scan(root, ch_file)
    print(json.dumps(report, ensure_ascii=False, indent=2))
