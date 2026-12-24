
## 2026-09-22 方法更新

- Source: https://github.com/cursor/plugins/blob/640ea3abfbdef74aad432b58d8586e4bf645f42d/pstack/skills/poteto-mode/playbooks/session-pickup.md
- License observed: MIT.
- Import mode: independently reimplemented from high-level ideas; no external scripts or templates copied.
- Local adaptation: 明确继续点、已完成与待办；历史自报不作为当前证明。

## 2026-09-22 Robin workshop name

Renamed the local entrypoint `handoff` to `robin-relay` at Robin's request. Existing trigger policy, operational behavior, upstream URLs, licenses, configuration markers and data formats are preserved. Updated cross-skill references and existing discovery links.

## 2026-09-22 workflow consolidation

User-approved local consolidation. Source snapshots are recoverable from the recorded task backup; no new third-party installation.

- Local source `handoff-remote/SKILL.md` SHA256: 274a6892e35d785f975a804ac069f21a6bd00f01db79f1218ceb21f727c6c0c9.
- Original source had no UPSTREAM.md; original upstream revision is unrecorded. No new external attribution is inferred.

- Local source `pickup/SKILL.md` SHA256: 3bfdaeec87195ec3517bff47f17fff3843369561580c893ef9649edde4afd836.
- Original source had no UPSTREAM.md; original upstream revision is unrecorded. No new external attribution is inferred.

Removed handoff-specific test exemptions, implicit push and pushed-history rewrite instructions; current authorization and state must be checked when resuming.

2026-11-04: Local entrypoint renamed from `robin-relay` to `robin-handoff`. Invocation policy and existing content are preserved.
