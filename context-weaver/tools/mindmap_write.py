#!/usr/bin/env python3
"""Mind map writer — init and update the shared .mindmap/ data layer.

Usage:
  python mindmap_write.py init --project-root <path>
  python mindmap_write.py update --project-root <path> --chapter-file <path>
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import ensure_dir, parse_args, read_json, write_json, resolve_project_root, chapter_no_from_name


def read_text(filepath: Path) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def init_mindmap(project_root: Path) -> Path:
    mindmap_dir = project_root / ".mindmap"
    ensure_dir(mindmap_dir / "characters")

    index = {
        "version": "1.0",
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "title": "",
        "genre": "",
        "total_chapters": 0,
        "last_chapter": 0
    }
    timeline = {
        "version": "1.0",
        "updated_at": datetime.now().isoformat(),
        "timeline": []
    }
    char_index = {"characters": []}
    events = {"events": []}
    world_rules = {"rules": []}

    write_json(mindmap_dir / "index.json", index)
    write_json(mindmap_dir / "timeline.json", timeline)
    write_json(mindmap_dir / "characters" / "index.json", char_index)
    write_json(mindmap_dir / "events.json", events)
    write_json(mindmap_dir / "world-rules.json", world_rules)

    print(json.dumps({"ok": True, "mindmap_dir": str(mindmap_dir)}))
    return mindmap_dir


def extract_location(text: str) -> Optional[str]:
    patterns = [
        re.compile(r"([一-鿿]{2,6}(?:城|宗|山|谷|殿|阁|院|府|村|镇|林|海|国|界|境|域))(?:[，。\s]|$)"),
        re.compile(r"回到(了)?([一-鿿]{2,6}(?:城|宗|山|谷|殿|阁|院|府|村|镇|林|海|国|界|境|域))"),
        re.compile(r"来到(了)?([一-鿿]{2,6}(?:城|宗|山|谷|殿|阁|院|府|村|镇|林|海|国|界|境|域))"),
    ]
    for pat in patterns:
        m = pat.search(text)
        if m:
            groups = m.groups()
            for g in groups:
                if g and len(g) >= 2:
                    return g
    return None


def extract_key_events(text: str, ch_no: int) -> List[Dict]:
    events = []
    battle_pat = re.compile(r"(大战|对决|交锋|出手|攻击|击杀|斩杀|击败|突破|晋升)")
    for m in battle_pat.finditer(text):
        ctx = text[max(0, m.start()-30): m.end()+30]
        events.append({
            "id": f"E{ch_no:03d}-{len(events)+1:02d}",
            "chapter": ch_no,
            "type": "action",
            "description": ctx.strip()[:100],
            "characters_involved": [],
            "status": "resolved",
        })
    discover_pat = re.compile(r"(发现|找到|得到|获得|拿到|入手|开启|觉醒)(?!了.{0,5}(?:什么|谁|哪))")
    for m in discover_pat.finditer(text):
        ctx = text[max(0, m.start()-30): m.end()+30]
        events.append({
            "id": f"E{ch_no:03d}-{len(events)+1:02d}",
            "chapter": ch_no,
            "type": "discovery",
            "description": ctx.strip()[:100],
            "characters_involved": [],
            "status": "resolved",
        })
    return events[:5]


def extract_character_changes(text: str, char_names: List[str]) -> Dict[str, Dict]:
    changes = {}
    for name in char_names:
        if name not in text:
            continue
        change = {}
        for pat in [
            re.compile(name + r".{1,20}(?:来到|回到|抵达|进入)([一-鿿]{2,10})"),
            re.compile(name + r".{1,20}(?:离开|走出|退出)([一-鿿]{2,10})"),
        ]:
            m = pat.search(text)
            if m:
                change["location"] = m.group(1)
                break
        for pat in [
            re.compile(name + r".{1,10}(?:受伤|中毒|晕倒|昏迷)"),
            re.compile(name + r".{1,10}(?:突破|晋升|进阶|升级)"),
            re.compile(name + r".{1,10}(?:恢复|痊愈|醒来)"),
        ]:
            m = pat.search(text)
            if m:
                change["physical_state"] = m.group().strip()
                break
        if change:
            changes[name] = change
    return changes


def update_mindmap(project_root: Path, chapter_file: Path):
    text = read_text(chapter_file)
    ch_no = chapter_no_from_name(chapter_file.name) or 0
    mm_dir = project_root / ".mindmap"
    now = datetime.now().isoformat()

    timeline = read_json(mm_dir / "timeline.json")
    location = extract_location(text)
    title = chapter_file.stem
    timeline["timeline"].append({
        "chapter": ch_no,
        "title": title,
        "period": "",
        "location": location or "",
        "summary": text[:200].replace("\n", " "),
        "key_changes": [],
        "foreshadows_planted": [],
        "foreshadows_resolved": [],
    })
    timeline["updated_at"] = now
    write_json(mm_dir / "timeline.json", timeline)

    char_idx = read_json(mm_dir / "characters" / "index.json")
    changes = extract_character_changes(text, char_idx.get("characters", []))
    for name, change in changes.items():
        char_path = mm_dir / "characters" / f"{name}.json"
        if char_path.exists():
            char = read_json(char_path)
            cs = char.get("current_status", {})
            cs.update(change)
            char["current_status"] = cs
            char["last_updated"] = now
            write_json(char_path, char)

    events = read_json(mm_dir / "events.json")
    new_events = extract_key_events(text, ch_no)
    events["events"].extend(new_events)
    write_json(mm_dir / "events.json", events)

    index = read_json(mm_dir / "index.json")
    index["total_chapters"] = max(index.get("total_chapters", 0), ch_no)
    index["last_chapter"] = ch_no
    index["updated_at"] = now
    write_json(mm_dir / "index.json", index)

    result = {
        "ok": True,
        "chapter": ch_no,
        "location": location,
        "events_added": len(new_events),
        "characters_updated": list(changes.keys()),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    args = parse_args("project_root", "chapter_file")
    root = resolve_project_root(args.get("project_root"))
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""

    if cmd == "init":
        init_mindmap(root)
    elif cmd == "update":
        chapter_path = Path(args["chapter_file"]) if args.get("chapter_file") else None
        update_mindmap(root, chapter_path)
    else:
        print(json.dumps({"ok": False, "error": f"unknown command: {cmd}"}))
        sys.exit(1)
