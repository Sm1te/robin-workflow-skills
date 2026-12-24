# Robin Workflow Skills

一套给编码 Agent 用的工程工作流：12 个 Agent Skill、1 个 Git 安全 Hook 和一份跨项目默认规则。支持 Claude Code、Codex 和 Gemini CLI。

它解决一个具体问题：Agent 说“做完了”，但没人能确认真的做完了。这里的做法是先把验收清单锁定，再实现；实现的会话只能交 `READY_FOR_VERIFICATION`，由没参与实现的新会话在真实入口上取证验收。

> Skill 正文以中文为主。文中的「Robin」指使用者本人，`PPE` 指预发环境（staging / preview / preprod），「泳道」指按请求头隔离的一套预发实例。

## 工作流

```text
立项 ──> 方案 ──> 派单 ──> 实现 ──> 静态 CR ──> 独立动态验收 ──> 发布
                                                  │              │
                                              单点查证          排障
        任意一步都可以交接给新会话；写作和画图随时调用
```

| 阶段 | Skill | 产出 |
|---|---|---|
| 立项 | `robin-project-design` | 目标、复杂度、投入产出和验收四问的决策单 |
| 方案 | `robin-blueprint` | 可实施的技术方案，和带 SHA-256 的《本期验收清单》 |
| 派单 | `robin-dispatch` | 写齐完成条件、自验命令和停止规则的派单；多 Agent 拆活与合流 |
| 实现 | `robin-implement` | 最小改动、定向测试和 `READY_FOR_VERIFICATION` 交接 |
| 静态 CR | `robin-code-review` | 按需求和规范两条线给出的审查单，每条带位置、触发条件和后果 |
| 独立动态验收 | `robin-acceptance` | 在真实入口取证的验收报告：`通过` / `失败` / `未验证` |
| 单点查证 | `verify-claim` | 用直接证据确认或否定一个判断 |
| 发布 | `robin-release` | 发布顺序、迁移核账，以及继续放量、暂停或回退的判断 |
| 排障 | `robin-debug` | 先止损再查因，或先做出能稳定复现的最小例子 |
| 交接 | `robin-handoff` | 换会话或换机器后能接着做的交接单 |
| 技术写作 | `robin-writing` | 规划、周报、技术长文、复盘和评测报告 |
| 架构绘图 | `robin-diagrams` | 架构图、机制图和规划全景图（SVG / HTML / PNG） |

`robin-acceptance` 自带 `scripts/handoff_gate.py`。它检查清单哈希、候选提交、预发环境版本和每个行为面的真实产物，不接受自己声明的“通过”。

## 安全 Hook

| Hook | 作用 |
|---|---|
| `hooks/git-guard.py` | 拦截 force push、直接推送或合并主干、改写已推送的提交，以及把临时交接文件加进暂存区 |

`git-guard.py` 会同时装到 Claude Code 和 Codex；Gemini CLI 不装 Hook，只用 Skill 和规则。

Hook 是最后一道检查，不是沙箱，不能替代仓库的分支保护。

## 安装

需要 Bash、Git 和 Python 3.7 以上。把仓库放在固定位置，因为安装的是指向它的软链。

```bash
git clone https://github.com/Sm1te/robin-workflow-skills.git ~/.local/share/robin-workflow-skills
cd ~/.local/share/robin-workflow-skills
bash scripts/sync.sh --install-rules --install-hooks
```

先看会改什么，加 `--dry-run`。

| 参数 | 会改动的位置 |
|---|---|
| 不带参数 | 在 `~/.claude/skills`、`~/.agents/skills`（Codex）和 `~/.gemini/skills` 各建 12 个软链，并创建 `~/.local/state/agent-handoffs/` |
| `--install-rules` | 写入 `~/.codex/AGENTS.md`、`~/.claude/CLAUDE.md` 和 `~/.gemini/AGENTS.md`，并在 `~/.gemini/GEMINI.md` 末尾加一行 `@./AGENTS.md` |
| `--install-hooks` | 在 `~/.claude/settings.json` 和 `~/.codex/hooks.json` 追加 Hook，保留已有配置 |

`--install-rules` 会**替换**你现有的 `AGENTS.md` 和 `CLAUDE.md`，`GEMINI.md` 原有内容不动。原文件先备份成同目录的 `*.bak.<时间>.<进程号>`。想保留自己的规则，就不加这个参数，再从 `rules/AGENTS.md` 挑需要的部分抄过去。

同步时只清理指向本仓库的失效软链。同名的软链会改指到本仓库；同名的真实目录只提示，不覆盖；其他名字的软链不动。

更新用 `bash scripts/sync.sh --pull`。

## 挂载团队私有 Skill

团队自己的部署、日志、文档类 Skill 放在私有仓库，不用 fork 本仓库：

```bash
bash scripts/sync.sh --extra-skills-dir ~/work/my-company-skills/skills
```

- 该目录下每个 `<name>/SKILL.md` 都会一起软链。参数可以传多次。
- 名字和已有 Skill 重复时直接报错，不会悄悄覆盖。
- 通用 Skill 会优先使用名为 `<project>-verify` 的项目验证 Skill。在私有目录里提供它，验收时就能走你们自己的预发环境。让它的 `doctor` 命令输出 `result.json`，`handoff_gate.py` 就能直接核对版本。

## 目录

```text
skills/     12 个 Skill，每个目录的 SKILL.md 是入口，references/ 按需读取
profiles/   安装清单，默认 core.txt
rules/      跨项目默认规则和 CLAUDE.md 模板
hooks/      PreToolUse Git 安全 Hook
scripts/    安装与体积、链接检查
```

## 修改后自查

```bash
python3 scripts/check_skill_budgets.py                          # SKILL.md 体积与相对链接
python3 -m pytest skills/robin-acceptance/tests/test_handoff_gate.py
python3 hooks/git-guard.py --self-test                          # Git 护栏自检
```

## 许可

本仓库用 [MIT License](LICENSE)。部分 Skill 参考或改编了其他开源项目，来源、版本和许可原文见各 Skill 目录下的 `UPSTREAM.md` 与 `LICENSE*`。
