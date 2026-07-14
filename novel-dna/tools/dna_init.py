#!/usr/bin/env python3
"""DNA initialization — create the novel's uniqueness profile.

Usage:
  python dna_init.py --project-root <path> [--genre <genre>]
Input: reads .mindmap/ data
Output: creates .novel-dna/ with all DNA files
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from common import ensure_dir, parse_args, read_json, write_json, resolve_project_root

GENRE_BANNED_CLICHES: Dict[str, List[str]] = {
    "玄幻": ["退婚流开局", "戒指里的老爷爷", "废柴逆袭打脸", "扮猪吃虎", "拍卖会捡漏",
             "学院大比", "魔武双修", "未婚妻上门退婚"],
    "仙侠": ["退婚流开局", "戒指里的老爷爷", "宗门大比", "秘境夺宝", "飞升雷劫",
             "正魔大战", "先天道体", "被逐出师门后变强"],
    "都市": ["兵王归来", "神医下山", "校花贴身高手", "租个女友回家", "鉴宝捡漏",
             "商战收购", "幕后大佬身份曝光"],
    "悬疑": ["双重人格", "梦游作案", "双胞胎替换", "催眠犯罪", "日记本线索",
             "一切都是幻觉"],
}

GENRE_AI_ADJUSTMENTS: Dict[str, Dict[str, int]] = {
    "玄幻": {"过度总结": 4, "情感过载": 3},
    "都市": {"废话连篇": 3, "固定感叹": 2},
    "悬疑": {"犹豫句式": 3, "回避命名": 4},
}


def load_dna_inputs(project_root: Path) -> Dict:
    mm = project_root / ".mindmap"
    result = {"title": "", "genre": "", "characters": [], "world_rules": []}
    if (mm / "index.json").exists():
        idx = read_json(mm / "index.json")
        result["title"] = idx.get("title", "")
        result["genre"] = idx.get("genre", "")
    if (mm / "characters" / "index.json").exists():
        ci = read_json(mm / "characters" / "index.json")
        result["characters"] = ci.get("characters", [])
    if (mm / "world-rules.json").exists():
        wr = read_json(mm / "world-rules.json")
        result["world_rules"] = wr.get("rules", [])
    return result


def init_novel_dna(project_root: Path, genre: str = "") -> Dict:
    dna_dir = project_root / ".novel-dna"
    ensure_dir(dna_dir)

    inputs = load_dna_inputs(project_root)
    genre = genre or inputs["genre"] or "通用"
    now = datetime.now().isoformat()

    manifest = {
        "version": "1.0",
        "created_at": now,
        "updated_at": now,
        "title": inputs["title"],
        "genre": genre,
        "total_chapters": 0,
    }

    style_fingerprint = {
        "version": "1.0",
        "updated_at": now,
        "avg_sentence_length": 0,
        "dialogue_ratio": 0.0,
        "paragraph_density": 0.0,
        "person": "third",
        "tense_profile": {},
        "pacing_profile": [],
    }

    used_patterns = {"patterns": []}

    default_banned = GENRE_BANNED_CLICHES.get(genre, GENRE_BANNED_CLICHES.get("玄幻", []))
    banned_cliches = {
        "version": "1.0",
        "genre": genre,
        "global_banned": default_banned,
        "custom_banned": [],
    }

    adjustments = GENRE_AI_ADJUSTMENTS.get(genre, {})
    ai_patterns_config = {
        "version": "1.0",
        "genre": genre,
        "severity_adjustments": adjustments,
        "custom_patterns": [],
    }

    write_json(dna_dir / "dna-manifest.json", manifest)
    write_json(dna_dir / "style-fingerprint.json", style_fingerprint)
    write_json(dna_dir / "used-patterns.json", used_patterns)
    write_json(dna_dir / "banned-cliches.json", banned_cliches)
    write_json(dna_dir / "ai-patterns.json", ai_patterns_config)

    return {"ok": True, "dna_dir": str(dna_dir), "genre": genre, "files_created": 5}


if __name__ == "__main__":
    args = parse_args("project_root", "genre")
    root = resolve_project_root(args.get("project_root"))
    g = args.get("genre", "")
    result = init_novel_dna(root, g)
    print(json.dumps(result, ensure_ascii=False, indent=2))
