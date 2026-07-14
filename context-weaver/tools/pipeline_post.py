"""Post-write pipeline orchestrator — runs all post-write checks."""
import sys, os, re, json, subprocess
from pathlib import Path

def run(cmd, cwd):
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=60)
        return (result.stdout + result.stderr).strip()
    except Exception as e:
        return str(e)

def main():
    chapter_file = sys.argv[1]
    if not os.path.exists(chapter_file):
        print(json.dumps({"error": f"File not found: {chapter_file}"}))
        sys.exit(1)

    project_root = str(Path(chapter_file).resolve().parent.parent)
    basename = os.path.basename(chapter_file)
    m = re.match(r'第(\d+)章', basename)
    chapter_no = m.group(1) if m else "?"

    tools_cw = os.path.dirname(os.path.abspath(__file__))
    tools_dna = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'novel-dna', 'tools')
    skills_root = os.path.dirname(tools_cw)
    python = sys.executable

    report = {"chapter": chapter_no, "file": chapter_file, "steps": {}}

    # 1. context-weaver: mindmap update
    out = run([python, os.path.join(tools_cw, 'mindmap_write.py'), 'update',
               '--project-root', project_root, '--chapter-file', chapter_file], project_root)
    report["steps"]["mindmap_update"] = out[:500]

    # 2. context-weaver: foreshadow scan
    out = run([python, os.path.join(tools_cw, 'foreshadow_scan.py'),
               '--project-root', project_root, '--chapter-file', chapter_file], project_root)
    report["steps"]["foreshadow_scan"] = out[:500]

    # 3. context-weaver: snapshot save (default characters: all)
    char_index = os.path.join(project_root, '.mindmap', 'characters', 'index.json')
    characters = "主角"
    try:
        if os.path.exists(char_index):
            with open(char_index, 'r', encoding='utf-8') as f:
                ci = json.load(f)
            names = [c.get('name', '') for c in ci.get('characters', [])]
            characters = ','.join(names) if names else '主角'
    except Exception:
        pass

    run([python, os.path.join(tools_cw, 'snapshot_diff.py'), 'save',
         '--project-root', project_root, '--chapter', str(chapter_no),
         '--characters', characters], project_root)

    # 4. context-weaver: snapshot diff
    out = run([python, os.path.join(tools_cw, 'snapshot_diff.py'), 'diff',
               '--project-root', project_root, '--chapter', str(chapter_no)], project_root)
    report["steps"]["snapshot_diff"] = out[:500]

    # 5. context-weaver: rule check
    out = run([python, os.path.join(tools_cw, 'rule_check.py'),
               '--project-root', project_root, '--chapter-file', chapter_file], project_root)
    report["steps"]["rule_check"] = out[:500]

    # 6. novel-dna: detect
    out = run([python, os.path.join(tools_dna, 'dna_detect.py'),
               '--project-root', project_root, '--chapter-file', chapter_file], project_root)
    report["steps"]["dna_detect"] = out[:500]

    # 7. novel-dna: repair (if needed)
    detect_json_path = os.path.join(project_root, '.novel-dna', f'detection_report_ch{int(chapter_no):03d}.json')
    try:
        if os.path.exists(detect_json_path):
            with open(detect_json_path, 'r', encoding='utf-8') as f:
                det = json.load(f)
            if det.get('need_repair'):
                out = run([python, os.path.join(tools_dna, 'dna_repair.py'),
                           '--project-root', project_root, '--chapter-file', chapter_file], project_root)
                report["steps"]["dna_repair"] = out[:500]
            else:
                report["steps"]["dna_repair"] = "not needed"
    except Exception:
        pass

    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
