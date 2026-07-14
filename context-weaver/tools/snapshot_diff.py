#!/usr/bin/env python3
"""Character snapshot diff — detect anomalous character state changes.

Usage:
  python snapshot_diff.py save --project-root <path> --chapter <N> --characters <name1,name2>
  python snapshot_diff.py diff --project-root <path> --chapter <N>
"""
import copy
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import ensure_dir, parse_args, read_json, write_json, resolve_project_root


def save_snapshot(project_root: Path, chapter: int, character_names: List[str]) -> Dict:
    snap_dir = project_root / ".context-weaver" / "character-snapshots"
    ensure_dir(snap_dir)
    now = datetime.now().isoformat()
    saved = []

    for name in character_names:
        char_path = project_root / ".mindmap" / "characters" / f"{name}.json"
        if not char_path.exists():
            continue
        char = read_json(char_path)
        snap = {
            "character": name,
            "chapter": chapter,
            "timestamp": now,
            "status": copy.deepcopy(char.get("current_status", {})),
            "relationships": copy.deepcopy(char.get("relationships", {})),
        }
        snap_file = snap_dir / f"{name}_ch{chapter:03d}.json"
        write_json(snap_file, snap)
        saved.append(name)

    return {"ok": True, "saved": saved, "chapter": chapter}


def diff_snapshot(project_root: Path, chapter: int) -> Dict:
    snap_dir = project_root / ".context-weaver" / "character-snapshots"
    prev_ch = chapter - 1
    anomalies = []

    if not snap_dir.exists():
        return {"ok": True, "anomalies": [], "message": "no snapshots to compare"}

    current_snaps = list(snap_dir.glob(f"*_ch{chapter:03d}.json"))
    for cur_path in current_snaps:
        name = cur_path.stem.rsplit("_ch", 1)[0]
        prev_path = snap_dir / f"{name}_ch{prev_ch:03d}.json"
        if not prev_path.exists():
            continue

        cur = read_json(cur_path)
        prev = read_json(prev_path)

        cur_rels = cur.get("relationships", {})
        prev_rels = prev.get("relationships", {})
        for rel_name, rel_data in cur_rels.items():
            prev_rel = prev_rels.get(rel_name, {})
            if prev_rel and prev_rel.get("status") != rel_data.get("status"):
                valid_transitions = {
                    "正常": ["亲密", "疏远", "矛盾"],
                    "亲密": ["正常", "疏远", "矛盾", "恋人"],
                    "矛盾": ["正常", "敌视", "疏远"],
                    "敌视": ["矛盾", "正常"],
                }
                old_status = prev_rel["status"]
                new_status = rel_data["status"]
                allowed = valid_transitions.get(old_status, [])
                if new_status not in allowed:
                    anomalies.append({
                        "type": "relationship_jump",
                        "character": name,
                        "target": rel_name,
                        "from": old_status,
                        "to": new_status,
                        "severity": "medium",
                        "detail": f"{name}对{rel_name}的关系从'{old_status}'突变为'{new_status}'，非正常过渡"
                    })

    return {
        "ok": True,
        "anomalies": anomalies,
        "anomaly_count": len(anomalies),
        "compared_chapters": [prev_ch, chapter],
    }


if __name__ == "__main__":
    args = parse_args("project_root", "chapter", "characters")
    root = resolve_project_root(args.get("project_root"))
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""

    if cmd == "save":
        ch = int(args.get("chapter", "1"))
        chars = [c.strip() for c in args.get("characters", "").split(",") if c.strip()]
        result = save_snapshot(root, ch, chars)
    elif cmd == "diff":
        ch = int(args.get("chapter", "1"))
        result = diff_snapshot(root, ch)
    else:
        result = {"ok": False, "error": f"unknown command: {cmd}"}

    print(json.dumps(result, ensure_ascii=False, indent=2))
