#!/usr/bin/env python3
"""Shared utilities for novel skills — zero external dependencies."""
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_json(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Dict[str, Any]) -> None:
    ensure_dir(path.parent)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def resolve_project_root(explicit: Optional[str] = None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    cwd = Path.cwd()
    markers = [".mindmap", ".novel-dna", "00_memory", "story.md", ".claude"]
    for marker in markers:
        if (cwd / marker).exists():
            return cwd
    return cwd


def slugify(text: str) -> str:
    return re.sub(r"[^\w\-]", "_", text.strip())


def chapter_no_from_name(filename: str) -> Optional[int]:
    m = re.search(r"(\d+)", Path(filename).stem)
    return int(m.group(1)) if m else None


def parse_args(*names: str) -> Dict[str, str]:
    """Minimal CLI parser: --key value, --flag (stores 'true')."""
    args = {n: "" for n in names}
    i = 1
    while i < len(sys.argv):
        a = sys.argv[i]
        if a.startswith("--"):
            key = a[2:].replace("-", "_")
            if key in args:
                if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("--"):
                    args[key] = sys.argv[i + 1]
                    i += 1
                else:
                    args[key] = "true"
        i += 1
    return args
