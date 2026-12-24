---
name: robin-acceptance
description: 独立动态验收专用：读取已锁定的《本期验收清单》，由未参与实现的新会话按分场景模板和 pstack 五步法（Launch/Doctor/Drive/Evidence/Cleanup）真环境实测取证，交付《独立验收报告》。适用于“独立验收、实测功能、Web UI/UX 深度走查、飞书等 IM 机器人多轮实测、能不能签字放行”；纯静态审代码用 robin-code-review，30 秒单点查证用 verify-claim，灰度放量观察用 robin-release。
---

# Robin Acceptance（独立动态验收与交接）

回答：**这个固定版本在真实入口上，能不能让用户得到预期结果？** 本 Skill 是交接与验收协议的唯一来源。验收结论不授权合并、推送、发布、生产写或发 IM；外部写入逐动作取得 Robin 当次确认。

## 实现方交接（`READY_FOR_VERIFICATION`）

实现者只报 `READY_FOR_VERIFICATION`，不给自己签 `通过` / `VERIFIED`。影响 UI / data / API / auth / defaults / prompt / Skill 的改动，交接前须满足：

1. 证据与 `handoff.json` 存仓外 `~/.local/state/agent-handoffs/<需求>/`，格式见 [evidence-contract.md](references/evidence-contract.md)；锁定清单 `acceptance-plan.md` 带 SHA-256。
2. 候选提交已推送到远端功能分支（锁定清单允许本地验收且无跨机需求时固定本地 revision）。
3. 清单要求上 PPE 时，目标环境 `<project>-verify doctor --env <env> --expect-sha <sha> --json` 退出码 `0`。
4. 自检 `python3 ~/.agents/skills/robin-acceptance/scripts/handoff_gate.py check-handoff <handoff.json> --repo <repo> --expect-sha <sha> --reviewer-view`，只把隔离后的 Phase-1 摘要交给验收方。

新 SHA 或清单更新立即作废旧交接和旧验收结论，须重推、按需重跑 `doctor --expect-sha <new_sha>` 并重新交接。

派发前：跨平台或动态验收先跑 1 条最小请求核对权限 scope 与测试账号，缺权限停下报告。顺序：定向测试 → 静态 CR → 一次修完 → PPE 验收 → 提 MR（纯界面可先看 PPE）。同仓关联改动共用一条泳道，测前核对泳道请求头和静态资源哈希。

## 验收方：预检与隔离

- 先跑 `handoff_gate.py check-handoff <handoff.json> --expect-sha <sha> --reviewer-view`（单验清单用 `verify-plan`）。清单缺失或 hash 不符、错 SHA/环境、缺 PPE 预检 → **`未验证`**，交回补齐，不混同产品失败。
- **Phase 1**：只依据原始需求、锁定清单、候选 SHA 和目标环境，用独立输入与独占夹具取证并落盘仓外。落盘前不读实现方的验证脚本和自测证据。
- **Phase 2**：落盘后再比对实现方证据包，用 `handoff_gate.py check-verdict <verdict.json> --handoff <handoff.json> --expect-sha <sha>` 校验 `plan_sha256`、分面真实产物、隔离、覆盖率与仅生产可证项移交。
- 有项目验证 CLI 时，用主干版独立写 `scenario_verify.py`，双方都是 `2` 的项不算通过；候选分支改了验证驱动时另审驱动改动。
- 高风险功能的对抗用例（边界输入、乱序、越权、并发、中断重试）以锁定清单为准，不额外加评审轮。问题带复现步骤发回原实现会话，验收者不改代码。
- 不重复全量静态 CR，只在核对改动范围时读 diff。

## 选模板并按 pstack 取证

按改动选 1～2 个模板（架构/重构、业务功能、Bug 修复、前端 UI、对话式 Agent、数据/配置），见 [templates.md](references/templates.md)；Web 深度走查见 [web-ui-audit.md](references/web-ui-audit.md)，聊天机器人见 [chat-agent-verify.md](references/chat-agent-verify.md)。重复用例只跑一次。

优先用项目验证 Skill（如 `<project>-verify`）；没有时按 [runtime-verification.md](references/runtime-verification.md)。五步：**Launch**（确认实际运行版本）→ **Doctor**（依赖、身份、数据、基线）→ **Drive**（真实入口可复跑操作，关联验收项）→ **Evidence**（原始输出、截图、LogID；HTTP 200、编译通过或按钮隐藏不算业务结果）→ **Cleanup**（只清本次启动的进程与数据）。

## 判定与报告

先定预期再看实测；报告按 [report-template.md](references/report-template.md)。只有锁定硬门槛决定 NO-GO；无“数值 + 日期 + 来源”基线的指标只记实测值。

| 结论 | 条件 | 退出码 |
|---|---|---|
| `通过` | 独立会话实测所有适用硬门槛通过，隔离核验通过 | `0` |
| `失败` | 已核验 SHA 与环境上，实际行为与硬门槛不符（NO-GO） | `1` |
| `未验证` | 错 SHA/环境、缺证据、清单不符（总评 `未完成`） | `2` |

`1` 和 `2` 不合并。仅生产可证项与观察项移交 `robin-release`。证据一律存仓外。
