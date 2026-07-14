#!/usr/bin/env python3
"""Mind map reader — weave context summary from the shared data layer.

Usage:
  python mindmap_read.py weave --project-root <path> --chapter <N> [--characters <name1,name2>]
"""
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import parse_args, read_json, resolve_project_root


def load_mindmap(project_root: Path) -> Dict:
    mm = project_root / ".mindmap"
    return {
        "index": read_json(mm / "index.json"),
        "timeline": read_json(mm / "timeline.json"),
        "characters_index": read_json(mm / "characters" / "index.json"),
        "events": read_json(mm / "events.json"),
        "world_rules": read_json(mm / "world-rules.json"),
    }


def get_character(name: str, project_root: Path) -> Optional[Dict]:
    char_file = project_root / ".mindmap" / "characters" / f"{name}.json"
    if char_file.exists():
        return read_json(char_file)
    return None


def get_active_foreshadows(events: Dict) -> List[Dict]:
    return [e for e in events.get("events", [])
            if e.get("type") == "foreshadow" and e.get("status") == "active"]


def get_recent_timeline(timeline: Dict, current_ch: int, window: int = 5) -> List[Dict]:
    entries = timeline.get("timeline", [])
    start = max(0, len(entries) - window)
    return entries[start:]


def weave_context(project_root: Path, chapter: int, character_names: List[str]) -> Dict:
    mm = load_mindmap(project_root)
    recent = get_recent_timeline(mm["timeline"], chapter)
    timeline_text = _format_timeline(recent, chapter)
    foreshadows = get_active_foreshadows(mm["events"])
    foreshadow_text = _format_foreshadows(foreshadows, chapter)
    character_text = _format_characters(character_names, project_root)
    rules_text = _format_rules(mm["world_rules"])

    context_summary = f"""[上下文编织]
当前章节: 第{chapter}章
{timeline_text}
{character_text}
未回收伏笔 ({len(foreshadows)}条):
{foreshadow_text}
{'本章适用规则: ' + rules_text if rules_text else '本章无特殊规则约束。'}"""

    return {
        "ok": True,
        "context_summary": context_summary,
        "foreshadow_count": len(foreshadows),
        "character_count": len(character_names),
    }


def _format_timeline(recent: List[Dict], current_ch: int) -> str:
    if not recent:
        return f"时间线: 第1章开始（首章，无前文上下文）"
    chapters = [f"第{e['chapter']}章 {e.get('title','')}" for e in recent]
    return f"时间线: {' → '.join(chapters)} → 第{current_ch}章（当前）"


def _format_foreshadows(foreshadows: List[Dict], current_ch: int) -> str:
    if not foreshadows:
        return "  （无未回收伏笔）"
    lines = []
    for f in foreshadows:
        stale = current_ch - f.get("chapter", current_ch)
        stale_mark = f" [已搁置{stale}章]" if stale > 10 else ""
        desc = f.get("description", "")[:60]
        lines.append(f"  - {f.get('id','?')}: {desc} (第{f.get('chapter','?')}章埋设{stale_mark})")
    return "\n".join(lines)


def _format_characters(names: List[str], project_root: Path) -> str:
    lines = ["角色状态:"]
    for name in names:
        char = get_character(name, project_root)
        if char:
            cs = char.get("current_status", {})
            goal = cs.get("current_goal", "")
            lines.append(f"  - {name}: {cs.get('position','')}, {cs.get('location','')}, {cs.get('physical_state','')}, 目标:{goal}")
        else:
            lines.append(f"  - {name}: [新角色，无历史状态]")
    return "\n".join(lines)


def _format_rules(world_rules: Dict) -> str:
    rules = world_rules.get("rules", [])
    if not rules:
        return ""
    return ", ".join(f"{r['id']}({r['rule'][:40]}...)" for r in rules)


if __name__ == "__main__":
    args = parse_args("project_root", "chapter", "characters")
    root = resolve_project_root(args.get("project_root"))
    ch = int(args.get("chapter", "1"))
    chars = [c.strip() for c in args.get("characters", "").split(",") if c.strip()]
    result = weave_context(root, ch, chars)
    print(json.dumps(result, ensure_ascii=False, indent=2))
