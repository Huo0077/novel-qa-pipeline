# Novel Writing Skills for Claude Code

针对 AI 长篇小说创作的两大顽疾——**同质化**（AI味、套路重复、角色偏离）和**遗忘上下文**（伏笔断裂、角色状态矛盾、世界观违规）——设计的两套 Claude Code Skills，互相协作形成完整的质量保障闭环。

## 两个 Skill

### 1. novel-dna — 独特性守卫

防止 AI 写作同质化，保持每本小说的独特声线。

| 阶段 | 命令 | 说明 |
|------|------|------|
| 开书 | `/dna-init` | 初始化小说 DNA 档案（风格指纹、禁用套路、AI模式库） |
| 写前 | `/dna-inject` | 生成 DNA 约束 prompt（角色声线、禁用词、冷却期套路） |
| 写后 | `/dna-detect` | 三重检测：L1 AI味 / L2 自我重复 / L3 角色偏离 |
| 写后 | `/dna-repair` | 自动修复检测到的问题 |

**L1 检测的 7 大类 AI 写作模式：** 空洞比喻、过度总结、固定感叹、犹豫句式、回避命名、废话连篇、情感过载

**数据存储：** `.novel-dna/` — dna-manifest.json, style-fingerprint.json, used-patterns.json, banned-cliches.json, ai-patterns.json

### 2. context-weaver — 上下文编织器

追踪小说的三条线（伏笔、角色状态、世界观规则），确保长篇小说不遗忘、不矛盾。

| 阶段 | 命令 | 说明 |
|------|------|------|
| 开书 | `/mindmap-init` | 初始化思维导图数据层 |
| 写前 | `/mindmap-read` | 编织写前上下文摘要（时间线 + 角色状态 + 活跃伏笔 + 适用规则） |
| 写后 | `/mindmap-update` | 扫描章节，更新思维导图 |
| 写后 | `/foreshadow-scan` | 扫描伏笔（新埋/回收/过期） |
| 写后 | `/snapshot-save` | 保存角色状态快照 |
| 写后 | `/snapshot-diff` | 对比角色状态，检测异常变化 |
| 写后 | `/rule-check` | 检测世界观规则违规 |

**数据存储：** `.mindmap/`（与 novel-dna 共享）和 `.context-weaver/`

## 架构

```
开书（一次性）
├── /mindmap-init  → .mindmap/      思维导图数据层（唯一事实来源）
└── /dna-init      → .novel-dna/    DNA档案

每章循环
  写前: /mindmap-read → /dna-inject → [写作]
  写后: /mindmap-update → /foreshadow-scan → /snapshot-diff → /rule-check
        → /dna-detect → /dna-repair

两个 skill 共享 .mindmap/ 作为数据中枢
```

## 安装

将 `novel-dna/` 和 `context-weaver/` 复制到 `~/.claude/skills/`：

```bash
cp -r novel-dna ~/.claude/skills/
cp -r context-weaver ~/.claude/skills/
```

### 可选：安装 Subagent

将 `agents/` 下的文件复制到 `~/.claude/agents/`，用于子代理驱动开发模式：

```bash
cp agents/*.md ~/.claude/agents/
```

## 自动触发（推荐）

在 Claude Code 项目的 `.claude/settings.local.json` 中配置 PostToolUse hook，实现写后自动管道：

```json
{
  "hooks": {
    "PostToolUse": [{
      "matcher": "Write|Edit",
      "hooks": [{
        "type": "command",
        "command": "input=$(cat); file=$(echo \"$input\" | python -c \"import sys,json; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('file_path',''))\"); if echo \"$file\" | grep -qE '03_manuscript.*第[0-9]+章'; then python \"<skill-path>/context-weaver/tools/pipeline_post.py\" \"$file\"; fi",
        "timeout": 120
      }]
    }]
  }
}
```

## 前置要求

- Python 3.12+
- 零外部依赖（仅使用 Python 标准库）

## 项目结构

```
novel-writing-skills/
├── README.md
├── novel-dna/
│   ├── SKILL.md              # skill 入口
│   └── tools/
│       ├── common.py         # 共享工具
│       ├── ai_patterns.py    # AI写作模式定义
│       ├── dna_init.py       # DNA初始化
│       ├── dna_inject.py     # 写前约束注入
│       ├── dna_detect.py     # 写后三重检测
│       └── dna_repair.py     # 自动修复
├── context-weaver/
│   ├── SKILL.md              # skill 入口
│   └── tools/
│       ├── common.py         # 共享工具
│       ├── mindmap_read.py   # 写前上下文编织
│       ├── mindmap_write.py  # 思维导图读写
│       ├── foreshadow_scan.py # 伏笔扫描
│       ├── snapshot_diff.py  # 角色快照对比
│       ├── rule_check.py     # 规则检查
│       └── pipeline_post.py  # 写后管道编排
└── agents/
    ├── dna-init.md           # DNA初始化子代理
    ├── dna-detector.md       # DNA检测子代理
    └── weaver-writer.md      # 上下文编织子代理
```
