
## 2026-09-22 方法更新

- Source: https://github.com/cursor/plugins/blob/640ea3abfbdef74aad432b58d8586e4bf645f42d/cli-for-agent/skills/cli-for-agents/SKILL.md
- License observed: MIT.
- Import mode: independently reimplemented from high-level ideas; no external scripts or templates copied.
- Local adaptation: CLI 无交互契约与实际入口验证，作为按需参考。

## 2026-09-22 接口与模块设计合并

- Local sources: retired `codebase-design` and `domain-modeling` with their supporting Markdown files. Existing local copies did not declare an upstream revision or license; no external attribution is invented. Methods were rewritten in original wording and originals archived for recovery.
- Local snapshot codebase-design/SKILL.md SHA-256: `8ce91f204295d81178300ac643c0acac5be63bc4ba7fd0bdd270bf05f7a961b7`.
- Local snapshot domain-modeling/SKILL.md SHA-256: `3737abfd9b57408011293a43575c7a349429b25ee90a4cf2ee6c467462121c72`.
- External reference: https://github.com/cursor/plugins/blob/640ea3abfbdef74aad432b58d8586e4bf645f42d/pstack/skills/architect/SKILL.md
- Retrieved: 2026-09-22; original name: architect; license observed: MIT, copyright 2026 Lauren Tan.
- Import mode: independently reimplemented from high-level ideas; no upstream text, scripts or templates copied.
- Local adaptation: caller examples before interface shapes; alternatives only for real tradeoffs; no mandatory multi-model runs, scaffold commits or automatic implementation.

## 2026-09-22 Robin workshop name

Renamed the local entrypoint `tech-design` to `robin-blueprint` at Robin's request. Existing trigger policy, operational behavior, upstream URLs, licenses, configuration markers and data formats are preserved. Updated cross-skill references and existing discovery links.

## 2026-09-22 workflow consolidation

User-approved local consolidation. Source snapshots are recoverable from the recorded task backup; no new third-party installation.

- Local source `spec-review/SKILL.md` SHA256: 124c9220aaa4deba426f4beb87e084d0d24ac41b519e82756bb78a61ac0e9de2.

Original provenance:

# Upstream

- Source: https://github.com/figuretu/my-skills/tree/master/spec-review-with-codex
- Original name: `spec-review-with-codex`
- Retrieved: 2026-08-09
- Upstream revision: `e8fc80274e3e24937916113694b71f04aa958af6`
- License: No license declared when reviewed
- Import mode: Independent reimplementation of high-level review ideas; no upstream text, scripts, or assets copied

## Local changes

- Removed Claude/Codex-specific orchestration and hard-coded model commands.
- Narrowed scope to code-backed document review.
- Added routing boundaries for existing Robin Skills.
- Added evidence states and separated document readiness from implementation acceptance.

## 2026-09-22 auxiliary consolidation

User-approved local adaptation into conditional references. Retain source metadata below; original entrypoints are retired and backed up.

- Local `to-spec/SKILL.md` SHA256: 5d26479544b08048d3a8f79d937b39bc613a617f026b3fd083bafc1e99a7b811

# Origin

- Upstream: https://github.com/mattpocock/skills (pulled 2026-08-05, around v1.2.0)
- Local policy: keep upstream body unless Robin customizes; review before next sync


- Local `to-tickets/SKILL.md` SHA256: 5ecdf1d4df8a360ed39df21a2347f97ba177afd449a577da4f6b6ea8e1ebb808

# Origin

- Upstream: https://github.com/mattpocock/skills (pulled 2026-08-05, around v1.2.0)
- Local policy: keep upstream body unless Robin customizes; review before next sync


Local choices: preserve concise spec/task synthesis and truthful visual explanations; no forced platform publication, long templates, forced English, or HTML for lightweight explanations.

## 2026-10-26 方法更新：先实验再提问

- Source: pstack `poteto-mode` 中提问前的分类规则与 `playbooks/prototype.md`（Prototype 剧本）。阅读的是本机已安装的 pstack 插件副本；上游 https://github.com/cursor/plugins/tree/main/pstack ，本次未记录 revision。
- License observed: MIT, copyright 2026 Lauren Tan（与 2026-09-22 记录一致，本次未重新核对）。
- Import mode: independently reimplemented from high-level ideas; no upstream text, scripts or templates copied.
- Local adaptation: 方案依赖运行时事实时先用临时目录里的一次性脚本观察；不写进仓库，不碰 PPE、线上或外部状态，除非已有授权；只读审查模式同样适用。产品取舍仍交用户。新增 evals 14、15。

## 2026-12-21 技术方案统一入口与去代码化正文

- Local change at Robin's request, no new upstream source. Supersedes the partial branch `fix/blueprint-writing-diagram-rule`.
- robin-blueprint 成为技术方案与设计评审的唯一入口；给人拍板的方案正文按“目标与痛点 → 现在怎么工作、在哪断 → 改成什么（机制、边界、取舍）→ 怎么观察和验收”组织，代码定位收进折叠附录；只读审查和接口规格照常引用准确标识。
- 写法来自对公开技术方案的总结（失败场景开头、机制与取舍成段）和一份已批准的 Agent 平台自动调度方案（正文讲机制，代码定位放 `<details>`）。
- evals 收为 4 条来自真实失败的回归用例；`triage`、`grill-with-docs`、`improve-codebase-architecture`、`to-prd`、`to-issues`、`ask-matt`、`setup-matt-pocock-skills` 仍链接本 Skill 的 references，保留这些文件路径，但不再按它们的用法约束本 Skill 内容。
