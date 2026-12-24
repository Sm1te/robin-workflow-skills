---
name: robin-dispatch
description: 派单与异模型终审规范（不限 Claude/Codex/Gemini）：派单五项、完成后一次异模型终审、按风险定谁审、实验带指标和截止日、检查放仓库脚本、先试点再铺开、大目标六步、介入复盘、多 Agent 拆活与合流。适用于“派给 Agent 跑到完成、写派单、设自验命令和停止条件、定改动要不要 Robin 看、开实验、夜间跑大目标、批量铺开、多机并行拆活与合流复验”；静态 CR 用 robin-code-review，独立实测用 robin-acceptance。
---

# Robin Dispatch

目标：Agent 不靠 Robin 盯着也能跑到可判定的完成。默认 Claude 实现，Codex 终审，Gemini/agy 做第二意见和前端走查。

## 1. 派单写齐 5 项

1. **完成条件**：可观察的结果，不写“做好”“优化”。
2. **自验命令**：一条命令，输出 pass/fail 和证据。实现者每轮自己跑。
3. **不许改的东西**：行为、接口、文件范围，以及判定它的检查和锁定验收项。检查对实现者只读；要改须停下报告。
4. **停止规则**：自验失败 3 轮，或连续 2 轮无进展，或缺权限/文件/凭证 → 停下，写明缺什么。不 mock、不猜、不造数据凑 pass。
5. **何时打断 Robin**：只列必须 Robin 决定的事（改需求、动外部状态、花钱、碰主干）。其余按默认走，交付时列出。

只读转开发：Robin 同意后新建可写任务并带上结论，关闭原任务，不升级权限。

## 2. 完成时异模型终审，按风险分级

实现者自验 pass 后，交给不同模型在新上下文按完成条件判一次，输出具体失败项（`file:line` 或命令输出）。不加逐步 reviewer 或“再检查一遍”类指令（依据见 [loop-governance.md](references/loop-governance.md)）。

- **轮数**：1 轮首次全量审 + 最多 1 轮增量 diff 复核，换任务名也累计；仍有阻断项交 Robin。CR 先于 PPE 验收。实现者自验另计。
- **CR 分级**：低风险局部改动用 quick 单轮（轻量模型）；碰并发、鉴权、共享 API/schema、跨端行为的中高风险改动用双轴全量审（`gpt-6.3-astra`）。细则见 `robin-code-review`。
- **不盲从评审**：评审结论先判再修。`[建议]` 不返工；靠 mock 多故障叠加假想、或要求给不可能状态和未发布内部接口加兜底的 `[阻断]`，驳回并写一句理由。
- 高风险功能把对抗用例（越权、乱序、并发、中断重试）写进锁定验收清单，不额外加固定评审轮。

| 级别 | 改动碰到 | 放行条件 |
|---|---|---|
| 低 | 业务代码、测试、文档、skill 文本 | 终审通过 + 测试全绿 |
| 中 | 共享接口、数据结构、多仓联动、用户可见行为 | 同上，Robin 扫一眼再合 |
| 高 | 计费、CI 配置、`main`/发布分支、生产与线上数据 | Robin 逐项批准后执行 |

跨级按最高级。

## 3. 检查放仓库脚本

检查写成仓库 `scripts/` 或 CI 任务，三种 CLI 调同一条命令，不依赖各自的 hook（Agent 可能跳过 git hook，远程会话不跑本机 hook）。能写成脚本的规则不写进 prompt。

## 4. 细则（按需读）

- 实验、试点、大目标六步、介入复盘、三项信号、IMPOSSIBLE.md、像素 diff：[loop-governance.md](references/loop-governance.md)。
- 多机多 Agent 拆活、防撞车与合流复验：[multi-agent.md](references/multi-agent.md)。
- 并发状态的 Ideal/Actual 隔离、Golden 回放、Hypothesis、TLC、mutant：[formal-verification.md](references/formal-verification.md)。

## 不适用

一次问答、只读诊断、一两行小修直接做；需求未定先用 `robin-project-design`；线上排障用 `robin-debug`。
