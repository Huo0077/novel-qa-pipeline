#!/usr/bin/env python3
"""DNA injector — generate pre-writing uniqueness constraints.

Usage:
  python dna_inject.py --project-root <path> --chapter <N> --characters <name1,name2>
Output: DNA constraint text to stdout (append to writing prompt).
"""
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import parse_args, read_json, resolve_project_root


def get_character_dna(name: str, project_root: Path) -> Optional[Dict]:
    char_path = project_root / ".mindmap" / "characters" / f"{name}.json"
    if char_path.exists():
        return read_json(char_path)
    return None


def get_banned_cliches(project_root: Path) -> List[str]:
    bc_path = project_root / ".novel-dna" / "banned-cliches.json"
    if not bc_path.exists():
        return []
    bc = read_json(bc_path)
    return bc.get("global_banned", []) + bc.get("custom_banned", [])


def get_used_patterns_on_cooldown(project_root: Path, current_ch: int) -> List[Dict]:
    up_path = project_root / ".novel-dna" / "used-patterns.json"
    if not up_path.exists():
        return []
    up = read_json(up_path)
    return [p for p in up.get("patterns", [])
            if p.get("cooldown_until", 0) >= current_ch]


def get_applicable_rules(project_root: Path) -> List[Dict]:
    wr_path = project_root / ".mindmap" / "world-rules.json"
    if not wr_path.exists():
        return []
    return read_json(wr_path).get("rules", [])


def build_dna_constraints(project_root: Path, chapter: int, character_names: List[str]) -> Dict:
    lines = ["[DNA约束 — 本章写作必须遵守]"]

    # 1. Character voice constraints
    lines.append("\n## 角色声音约束")
    for name in character_names:
        dna = get_character_dna(name, project_root)
        if dna:
            pdna = dna.get("personality_dna", {})
            speech = pdna.get("speech_style", "")
            forbidden = pdna.get("forbidden_behaviors", [])
            values = pdna.get("core_values", [])
            emotions = pdna.get("emotional_patterns", {})
            lines.append(f"\n### {name}")
            if speech:
                lines.append(f"- 说话方式: {speech}")
            if values:
                lines.append(f"- 核心价值观: {', '.join(values)}")
            if forbidden:
                lines.append(f"- 禁止行为: {', '.join(forbidden)}")
            if emotions:
                for situation, reaction in emotions.items():
                    lines.append(f"- {situation}: {reaction}")
        else:
            lines.append(f"\n### {name}\n- [新角色，无DNA约束]")

    # 2. Banned cliche reminders
    banned = get_banned_cliches(project_root)
    if banned:
        lines.append(f"\n## 禁用套路（{len(banned)}项）")
        for b in banned[:10]:
            lines.append(f"- {b}")

    # 3. Pattern cooldown warnings
    cooldown_patterns = get_used_patterns_on_cooldown(project_root, chapter)
    if cooldown_patterns:
        lines.append(f"\n## 冷却中的套路（本章避免使用）")
        for p in cooldown_patterns:
            used_in = p.get("used_in", [])
            lines.append(f"- {p['pattern']} — 已在第{used_in}章使用，冷却至第{p.get('cooldown_until','?')}章")

    # 4. World rule constraints
    rules = get_applicable_rules(project_root)
    if rules:
        lines.append(f"\n## 世界观硬规则（不可违反）")
        for r in rules:
            lines.append(f"- [{r['id']}] {r['rule']} (类型: {r.get('type', '通用')})")

    constraint_text = "\n".join(lines)
    return {
        "ok": True,
        "chapter": chapter,
        "character_count": len(character_names),
        "banned_cliche_count": len(banned),
        "cooldown_pattern_count": len(cooldown_patterns),
        "rule_count": len(rules),
        "dna_constraints": constraint_text,
    }


if __name__ == "__main__":
    args = parse_args("project_root", "chapter", "characters")
    root = resolve_project_root(args.get("project_root"))
    ch = int(args.get("chapter", "1"))
    chars = [c.strip() for c in args.get("characters", "").split(",") if c.strip()]
    result = build_dna_constraints(root, ch, chars)
    print(json.dumps(result, ensure_ascii=False, indent=2))
