
## 2026-09-22 方法更新

- Source: https://github.com/tw93/Waza/blob/59323dee82b04fa8b9ad97a8ee503ca8aee7eb3c/skills/hunt/SKILL.md
- License observed: MIT.
- Import mode: independently reimplemented from high-level ideas; no external scripts or templates copied.
- Local adaptation: 重复故障、已知正常版本、可推翻假设的检查；保持只读诊断与修复授权分开。

## 2026-09-22 implement / diagnose revision

- Import mode: independently reimplemented from high-level ideas; no upstream text, scripts or templates copied.
- Matt Pocock: https://github.com/mattpocock/skills/tree/c55ee46073ed923f86ce59a5eb3b6d895095d1b7/skills/engineering ; original skills: diagnosing-bugs, tdd, codebase-design. Retrieved 2026-09-22; license observed: MIT.
- Waza: https://github.com/tw93/waza/tree/59323dee82b04fa8b9ad97a8ee503ca8aee7eb3c/skills/hunt ; retrieved 2026-09-22; license observed: MIT.
- Cursor pstack: https://github.com/cursor/plugins/tree/640ea3abfbdef74aad432b58d8586e4bf645f42d/pstack ; original workflows: bug-fix, refactoring. Retrieved 2026-09-22; license observed: MIT.
- Ponytail: locally inspected plugin version 4.10.0 on 2026-09-22; license observed: MIT; upstream https://github.com/DietrichGebert/ponytail ; no files or text imported, reuse/minimality principles independently expressed. Plugin unchanged.
- Local choices: concise driver plus conditional references; preserve approved intent; authorize concrete operations; no mandatory hypothesis count or reproducibility gate; diagnosis defaults to read-only; tests must detect actual behavior; implementation hands off for independent acceptance. No automatic delegation, commit, push, publication or fixed zero-item reports.

## 2026-09-22 Robin workshop name

Renamed the local entrypoint `implement` to `robin-forge` at Robin's request. Existing trigger policy, operational behavior, upstream URLs, licenses, configuration markers and data formats are preserved. Updated cross-skill references and existing discovery links.

## 2026-09-22 workflow consolidation

User-approved local consolidation. Source snapshots are recoverable from the recorded task backup; no new third-party installation.

- Local source `tdd/SKILL.md` SHA256: f52fe0bc55afefb4472c891eaea8312f8a15acffc097fdb1fbae966f9ee5684d.
- Original source had no UPSTREAM.md; original upstream revision is unrecorded. No new external attribution is inferred.

- Local source `deslop/SKILL.md` SHA256: ba866ee8550213fc1f3fb6ff698b32c054205c9816376e478f8c9ad7f25ab71e.
- Original source had no UPSTREAM.md; original upstream revision is unrecorded. No new external attribution is inferred.

## 2026-10-26 方法更新：优先使用项目验证 Skill

- Source: pstack `create-verification-skill`（为项目保存可重复的 Launch、Doctor、Drive、Evidence、Cleanup 步骤）。阅读的是本机已安装的 pstack 插件副本；上游 https://github.com/cursor/plugins/tree/main/pstack ，本次未记录 revision。
- License observed: MIT, copyright 2026 Lauren Tan（本次未重新核对）。
- Import mode: independently reimplemented from high-level ideas; no upstream text, scripts or templates copied.
- Local adaptation: 只增加"项目已有验证 Skill（如 `<project>-verify`）时按它执行"；证据仍按 robin-crucible 证据契约判定。保留"不自动创建新的 Skill"，不引入 pstack 的自动生成与维护流程。

2026-11-04: Local entrypoint renamed from `robin-forge` to `robin-implement`. Invocation policy and existing content are preserved.
