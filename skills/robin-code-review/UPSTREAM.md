# Upstream provenance

- Source: `lobehub/lobehub`, `packages/builtin-skills/src/acceptance/SKILL.md`
- URL: https://github.com/lobehub/lobehub/blob/d4358dbfb7a41675778ad0e35d4e441fe027b1be/packages/builtin-skills/src/acceptance/SKILL.md
- Revision: `d4358dbfb7a41675778ad0e35d4e441fe027b1be`
- Retrieved: 2026-08-18
- Observed license: LobeHub Community License
- Integration mode: independent reimplementation of high-level ideas; no upstream prose, templates, scripts, CLI commands, or platform data model copied.

## Adopted ideas

- Missing required evidence cannot be replaced by an Agent claim.
- Select the cheapest observation surface that can actually prove the behavior.
- Track evidence coverage by requirement and evidence type.
- Evidence belongs to a revision and environment; repair requires a new snapshot.

## Deliberately excluded

- LobeHub operation IDs, hosted acceptance pages, `lh` commands, upload rounds, and product-specific schemas.
- The upstream rule that all automated tests are excluded from acceptance. Here, a targeted test may prove the exact local behavior it asserts, while generic green gates do not prove user outcomes or deployed behavior.

## 2026-09-22 方法更新

- Source: https://github.com/tw93/Waza/blob/59323dee82b04fa8b9ad97a8ee503ca8aee7eb3c/skills/check/SKILL.md
- License observed: MIT.
- Import mode: independently reimplemented from high-level ideas; no external scripts or templates copied.
- Local adaptation: finding 核实、检查是否实际执行和安装入口；保留独立 Session 验收。
- 验证说明参考：https://github.com/cursor/plugins/blob/640ea3abfbdef74aad432b58d8586e4bf645f42d/pstack/skills/create-verification-skill/SKILL.md；保留原有说明优先，不强制生成 Skill。

## 2026-09-22 review consolidation

Merged local acceptance, code-quality and blast-radius workflows into one driver with conditional references. The following records and MIT notices are retained from both retired forks. Local source hashes before merge:

- accept-change/SKILL.md: SHA256 2d22d95af95bd62eae0579ea1c3f945c4923b3b43c62c657acd15acd5dd6df3b

- code-quality-review/SKILL.md: SHA256 6e855df4f71788a1ba16ad8aed0eb6638d545edd753d38bc85fbbe814dc9d9c5

- blast-radius/SKILL.md: SHA256 65a6ca9df55b83c93c1d89b7eda5f8135b64dac4f06841a0fe49407336f6d636

### Original code-quality-review provenance

# Upstream

- Source: https://github.com/cursor/plugins/tree/46125561306434d8a1d7745d540d8932ab0cd2a2/thermos/skills/thermo-nuclear-code-quality-review
- Original name: `thermo-nuclear-code-quality-review`
- Retrieved: 2026-08-25
- Revision: `46125561306434d8a1d7745d540d8932ab0cd2a2`
- License: MIT, copyright 2026 Cursor
- Import mode: forked

## Local customization

- 2026-08-25: Rewritten for Robin's cross-agent library. Made the workflow explicitly read-only, limited structural advice to the requested diff and behavior, changed the 1000-line rule from an automatic blocker to an inspection prompt, and required small evidence-backed findings.

### Original blast-radius provenance

# Upstream

- Source: https://github.com/cursor/plugins/tree/46125561306434d8a1d7745d540d8932ab0cd2a2/pstack/skills/blast-radius
- Original name: `blast-radius`
- Retrieved: 2026-08-25
- Revision: `46125561306434d8a1d7745d540d8932ab0cd2a2`
- License: MIT, copyright 2026 Lauren Tan
- Import mode: forked

## Local customization

- 2026-08-25: Rewritten for Robin's cross-agent library. Removed dependencies on upstream `how`, `why`, `arena`, and `unslop`; made review read-only; narrowed the trigger; required fact, inference, and unexecuted checks to remain separate.

### Local decisions

2026-09-22: five review dimensions; default scoped code review, explicit independent acceptance, explicit-only whole-repo audit. Keep behavior evidence proportional to the claim. Remove mandatory extra counterexamples, zero-item reports and presentation templates from ordinary reviews. Preserve self-review boundaries and independent verification. Sources from Ponytail 4.10.0 (MIT, locally inspected 2026-09-22; https://github.com/DietrichGebert/ponytail) inform independently worded minimality checks only; no plugin files copied or changed.

## 2026-09-22 Robin workshop name

Renamed the local entrypoint `review` to `robin-crucible` at Robin's request. Existing trigger policy, operational behavior, upstream URLs, licenses, configuration markers and data formats are preserved. Updated cross-skill references and existing discovery links.

## 2026-10-15 本地验证规则更新

按 Robin 的要求，先固定必需验收项，再选择最低充分证据；证据足够即停，非必要补证失败不阻塞交付，必需缺口单独说明并补验。保留原有独立验收与必需行为证据标准。

## 2026-10-26 方法更新：优先使用项目验证 Skill

- Source: pstack `create-verification-skill`（为项目保存可重复的 Launch、Doctor、Drive、Evidence、Cleanup 步骤）。阅读的是本机已安装的 pstack 插件副本；上游 https://github.com/cursor/plugins/tree/main/pstack ，本次未记录 revision。
- License observed: MIT, copyright 2026 Lauren Tan（本次未重新核对）。
- Import mode: independently reimplemented from high-level ideas; no upstream text, scripts or templates copied.
- Local adaptation: 只增加"项目已有验证 Skill（如 `<project>-verify`）时按它执行"；证据仍按 robin-crucible 证据契约判定。保留"不自动创建新的 Skill"，不引入 pstack 的自动生成与维护流程。

2026-11-04: Local entrypoint renamed from `robin-crucible` to `robin-code-review`. Invocation policy and existing content are preserved.
