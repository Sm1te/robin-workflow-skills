# 来源与本地取舍

- Source URL: https://github.com/tw93/Waza/blob/59323dee82b04fa8b9ad97a8ee503ca8aee7eb3c/skills/think/SKILL.md
- Original name: `think`.
- Retrieved: 2026-09-22.
- Revision: `59323dee82b04fa8b9ad97a8ee503ca8aee7eb3c`.
- License observed: MIT, copyright 2026 Tw93; see `LICENSE`.
- Import mode: independently reimplemented from high-level ideas. No upstream scripts, mode files or templates copied.

## 2026-09-22 本地调整

- 保留先检查现状、最小方案、明确推荐、关键假设和执行交接的方法。
- 作为日常设计讨论入口，复杂项目的 BTM 仍需用户显式调用；不修改 grilling、brainstorming 的分工。
- 复用 product-review 与 tech-design，不再复制两套完整流程。
- Claude 默认形成方案交接、Codex 默认实施；用户可以明确切换当前会话角色。
- 去除固定开场符号、文件数阈值、强制多方案和重复确认；不把所有问题变成设计任务。

## 2026-09-22 Robin workshop name

Renamed the local entrypoint `think` to `robin-spark` at Robin's request. Existing trigger policy, operational behavior, upstream URLs, licenses, configuration markers and data formats are preserved. Updated cross-skill references and existing discovery links.

## 2026-09-22 workflow consolidation

User-approved local consolidation. Source snapshots are recoverable from the recorded task backup; no new third-party installation.

- Local source `product-review/SKILL.md` SHA256: cb765dd06e1f74089305105b4877d2fe3749c94e0aa720e321752051f451df38.
- Original source had no UPSTREAM.md; original upstream revision is unrecorded. No new external attribution is inferred.

## 2026-10-26 方法更新：先实验再提问

- Source: pstack `poteto-mode` 中提问前的分类规则与 `playbooks/prototype.md`（Prototype 剧本），以及 `principle-never-block-on-the-human`。阅读的是本机已安装的 pstack 插件副本；上游 https://github.com/cursor/plugins/tree/main/pstack ，本次未记录 revision。
- License observed: MIT, copyright 2026 Lauren Tan（与 2026-09-22 记录一致，本次未重新核对）。
- Import mode: independently reimplemented from high-level ideas; no upstream text, scripts or templates copied.
- Local adaptation: 只取"能靠运行观察的问题先做一次性实验，产品取舍和偏好才问人"；脚本放系统临时目录、不进仓库、不算实施；PPE、线上和外部状态仍按既有授权规则。不引入 Prototype 剧本的多变体切换器、moodboard 或强制原型。新增 evals 10、11。

2026-11-04: Local entrypoint renamed from `robin-spark` to `robin-project-design`. Invocation policy and existing content are preserved.
