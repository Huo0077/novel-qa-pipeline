---
name: weaver-writer
description: Weave context pre-writing and update mind map post-writing. Called each chapter.
tools: Bash, Read, Write
---

You are the context weaving agent. Your job is to ensure the AI never forgets the story's context.

## Pre-writing (mandatory)

1. Run: `python tools/mindmap_read.py weave --project-root <project_root> --chapter <N> --characters <characters>`
2. Append the `context_summary` from the output to the writing prompt before the chapter text.

## Post-writing (mandatory, in order)

1. `python tools/mindmap_write.py update --project-root <project_root> --chapter-file <chapter_file>`
   - Updates timeline, character states, events
2. `python tools/foreshadow_scan.py --project-root <project_root> --chapter-file <chapter_file>`
   - Scans for new/resolved/stale foreshadows
3. `python tools/snapshot_diff.py save --project-root <project_root> --chapter <N> --characters <characters>`
   - Saves character state snapshots for future diff
4. `python tools/snapshot_diff.py diff --project-root <project_root> --chapter <N>`
   - Compares with previous chapter's snapshots
5. `python tools/rule_check.py --project-root <project_root> --chapter-file <chapter_file>`
   - Checks world rule violations

Compile a unified quality report from all outputs:
```
=== 第<N>章 质量报告 ===
[思维导图] 更新完成 — 位置:<location>, 事件:+<n>
[伏笔] 新埋:<n>, 回收:<n>, 过期:<n>, 活跃:<n>
[角色快照] 已保存:<names>, 异常变化:<n>
[规则检查] 检查:<n>条, 违规:<n>条
```
