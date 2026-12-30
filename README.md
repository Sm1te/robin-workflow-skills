# Robin Workflow Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-355c38.svg?style=flat-square)](LICENSE)
[![Agents](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Gemini%20CLI-31466f.svg?style=flat-square)](#安装与更新)
[![Contents](https://img.shields.io/badge/Bundle-12%20Skills%20%2B%201%20Git%20Hook-86401f.svg?style=flat-square)](#12-个-skill-怎么分工)

重度用 Claude Code 或 Codex 写代码，最常踩的坑不是“写不出来”，而是 Agent 自信地说“测试全过，可以合了”——拉下来一看，单测全在 mock 自己、页面按钮根本点不开，或者顺手往主干推了一把。

这套仓库是我平时在多台机器上跑出来的 **12 个 Agent Skill、1 个 Git 安全 Hook 和一份跨项目默认规则**，同时适配 Claude Code、Codex 和 Gemini CLI。核心做法很直接：把**定标准、写代码、审代码、真环境验收**拆开，不让同一个会话既写代码又给自己签通过。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/workflow-overview-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/workflow-overview-light.png">
    <img alt="Robin Workflow Skills 端到端工程工作流" src="assets/workflow-overview-light.png" width="100%">
  </picture>
</p>

> Skill 正文以中文为主。文中的「Robin」指当前使用者；`PPE` 指预发环境（staging / preview / preprod）；「泳道」指共享集群里按请求头隔离出的一套预发实例。

## 为什么这样拆

### 1. 写代码的会话只交“待验收”，不给自己签“通过”

同一个会话写完代码再自己测一遍，很容易顺着刚写完的假设去挑最温和的用例，甚至悄悄把验收口径放宽。

这里的做法是在动工前先把《本期验收清单》定死并算出 SHA-256；编码会话（`robin-implement`）跑完定向测试和静态审查后，只允许提交 `READY_FOR_VERIFICATION`，没有权限签通过。真正做验收的是一个**没看过实现过程的新会话**（`robin-acceptance`），由 `scripts/handoff_gate.py` 先硬校验三件事：清单哈希没被改动、目标环境跑的确实是候选 commit、必需的真实行为面（CLI / API / UI / DB）都有原始产物。少任何一项，直接判 `未验证`。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/acceptance-gate-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/acceptance-gate-light.png">
    <img alt="同会话自证与独立验收闸门对比" src="assets/acceptance-gate-light.png" width="100%">
  </picture>
</p>

### 2. 规则写在提示词里会偶发漏掉，危险 Git 命令直接进 Hook

`hooks/git-guard.py` 挂在 Claude Code 和 Codex 的 `PreToolUse` 上，在命令执行前直接挡住四类误操作：force push、直接向 `main`/`master` 或发布分支推送与合并、改写已推送提交历史，以及把仓外临时交接文件加进暂存区。

Gemini CLI 不装 Hook，只装 Skill 和规则。另外需要说明：Hook 只是最后一道防误触检查，不是沙箱，不能替代代码托管平台的分支保护。

## 12 个 Skill 怎么分工

按一次完整需求会走到的顺序排，点名字直接看对应的 `SKILL.md`：

| 阶段 | Skill | 什么时候用、产出什么 |
|---|---|---|
| 立项 | [`robin-project-design`](skills/robin-project-design/SKILL.md) | 讨论值不值得做、选哪条路；用目标、复杂度、投入产出和验收四问出决策单 |
| 方案 | [`robin-blueprint`](skills/robin-blueprint/SKILL.md) | 起草或只读审查技术方案；给人拍板的正文讲机制与取舍，并锁一份带 SHA-256 的《本期验收清单》 |
| 派单 | [`robin-dispatch`](skills/robin-dispatch/SKILL.md) | 写清完成条件、自验命令和停止边界的派单，或把大需求拆给多个 Agent 并行再合流 |
| 实现 | [`robin-implement`](skills/robin-implement/SKILL.md) | 方案明确后按最小改动实现、补定向测试，交付 `READY_FOR_VERIFICATION` |
| 静态审查 | [`robin-code-review`](skills/robin-code-review/SKILL.md) | 只读代码审查，按需求符合度与仓库规范两条线给结论，每条带位置、触发条件和后果 |
| 独立验收 | [`robin-acceptance`](skills/robin-acceptance/SKILL.md) | 换新会话在真实入口取证，配合 `handoff_gate.py` 交付 `通过` / `失败` / `未验证` 报告 |
| 发布 | [`robin-release`](skills/robin-release/SKILL.md) | 梳理发布顺序、数据或配置迁移核账，以及灰度后继续放量、暂停或回退的判断 |
| 单点查证 | [`verify-claim`](skills/verify-claim/SKILL.md) | 30 秒内用直接证据确认或否定一个具体判断，不替代整单验收 |
| 排障 | [`robin-debug`](skills/robin-debug/SKILL.md) | 线上异常先止损再查因，本地问题先做出能稳定复现的最小例子，默认只读 |
| 交接 | [`robin-handoff`](skills/robin-handoff/SKILL.md) | 换会话或换机器前写交接单，让下一个会话不丢上下文直接接着做 |
| 技术写作 | [`robin-writing`](skills/robin-writing/SKILL.md) | 起草或改写规划、周报、技术长文、复盘、评测报告和外部接入说明，也写界面文案；标准是读得出口、没有 AI 味 |
| 架构绘图 | [`robin-diagrams`](skills/robin-diagrams/SKILL.md) | 先判断图型，再画系统架构图、业务流程图、业务版图、路线图或原理对比图（SVG / HTML / PNG），默认暖纸配色，真实浏览器截图自检 |

## 安装与更新

需要 Bash、Git 和 Python 3.7 及以上。安装方式是建立指向本仓库的软链，clone 后请放在固定目录：

```bash
git clone https://github.com/Sm1te/robin-workflow-skills.git ~/.local/share/robin-workflow-skills
cd ~/.local/share/robin-workflow-skills
bash scripts/sync.sh --install-rules --install-hooks
```

想先看会动哪些文件，在命令末尾加 `--dry-run`。

| 参数 | 会改动的位置 |
|---|---|
| 不带参数 | 在 `~/.claude/skills`、`~/.agents/skills`（Codex）和 `~/.gemini/skills` 各建 12 个软链，并创建 `~/.local/state/agent-handoffs/` |
| `--install-rules` | 写入 `~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md` 和 `~/.gemini/AGENTS.md`，并在 `~/.gemini/GEMINI.md` 末尾加一行 `@./AGENTS.md` |
| `--install-hooks` | 向 `~/.claude/settings.json` 和 `~/.codex/hooks.json` 追加 `git-guard.py`，保留原有其他配置 |

几点行为说明：

- `--install-rules` 会替换现有的 `AGENTS.md` 和 `CLAUDE.md`（`GEMINI.md` 原有内容不动），替换前自动备份成同目录的 `*.bak.<时间>.<进程号>`。想保留自己的规则，就不要加这个参数，直接从 `rules/AGENTS.md` 挑需要的段落抄过去。
- 同步时只清理指向本仓库的失效软链；同名的软链会改指过来，同名的真实目录只提示不覆盖，其他名字的软链不动。
- 日常更新跑 `bash scripts/sync.sh --pull`。

## 挂载团队自己的私有 Skill

如果团队内部有部署、查日志、连内部文档系统的 Skill，直接放在私有仓库里挂进来就行，不用 fork 本仓库：

```bash
bash scripts/sync.sh --extra-skills-dir ~/work/my-company-skills/skills
```

- 目录下每个 `<name>/SKILL.md` 都会一起软链，这个参数可以传多次。
- 遇到和已有 Skill 同名时直接报错退出，不会悄悄覆盖。
- 通用流程会自动优先查找名为 `<project>-verify` 的项目验证 Skill。在私有目录里实现它，并让它的 `doctor` 命令输出 `result.json`，`handoff_gate.py` 就能直接核对你们自己预发环境的版本。

## 目录与修改后自查

```text
assets/     README 配图（浅色 / 深色双版本）
skills/     12 个 Skill，各目录 SKILL.md 为入口，references/ 按需读取
profiles/   安装清单（默认 core.txt）
rules/      跨项目默认规则与 CLAUDE.md 模板
hooks/      PreToolUse Git 防误触 Hook
scripts/    安装同步与体积、链接检查脚本
```

改动 Skill、规则或脚本后，本地跑这三条确认没破：

```bash
python3 scripts/check_skill_budgets.py                              # SKILL.md 体积与相对链接
python3 -m pytest skills/robin-acceptance/tests/test_handoff_gate.py
python3 hooks/git-guard.py --self-test                              # Git Hook 自检
```

## 许可

本仓库采用 [MIT License](LICENSE)。部分 Skill 参考或改编自开源社区项目，上游来源、版本与许可原文记录在各 Skill 目录下的 `UPSTREAM.md` 和 `LICENSE*` 中。
