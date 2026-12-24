# Evidence Contract

这是 Executor 与独立 Reviewer 之间的轻量交接格式。证据、锁定清单与交接单**一律写在仓库外** `~/.local/state/agent-handoffs/<任务>/`（不放进业务仓库或 `docs/`）。可以复用已有证据文件；最终回复只给摘要和路径，聊天中的“跑过了”不能替代原始输出。

## Executor Handoff

```markdown
Status: READY_FOR_VERIFICATION
Requirement: <原始需求、Issue 或文档位置>
Repository / Base / Revision: <仓库、base、HEAD；有 dirty 改动时附快照>
Changed files: <完整清单>
Claimed behaviors: <实现者认为改变和保持了什么>
Checks run: <实际命令、环境、结果；未跑的不写>
Artifacts: <日志 ID、CLI 输出、截图、页面、查询或文件位置>
Known gaps: <未验证、失败、环境限制>
Delivery state: <commit / push / deploy 分开写>
```

交接可以缺字段，但不能编造。机检交接（`scripts/handoff_gate.py`）使用同目录 `handoff.json`：

```json
{
  "status": "READY_FOR_VERIFICATION",
  "requirement": "<需求摘要或链接>",
  "plan_path": "~/.local/state/agent-handoffs/<任务>/acceptance-plan.md",
  "plan_sha256": "<64-hex>",
  "repo": "<仓库路径>",
  "branch": "feat/<branch>",
  "candidate_sha": "<commit-sha>",
  "acceptance_target": "local | staging | preview | preprod | ppe",
  "lane": "<预发环境或泳道名，local 不填>",
  "doctor_result": "<`<project>-verify doctor --env <env> --expect-sha <sha> --json` 的 result.json 路径，local 不填>",
  "required_surfaces": {"3": ["ui", "data"]},
  "production_only_items": ["<仅生产可证项（精确 ID 或精确文本，不做子串合并），交 robin-release>"],
  "executor_scripts": ["<Phase-1 被 --reviewer-view 剥离>"],
  "executor_evidence": ["<Phase-1 被 --reviewer-view 剥离>"]
}
```

验收结论机检使用同目录 `verdict.json`（仅重要行为改动需要；纯机械改动直接附定向检查证据收口，不走机检交接）：

```json
{
  "outcome": "passed | failed | unverified",
  "candidate_sha": "<commit-sha>",
  "plan_sha256": "<与锁定 acceptance-plan.md 一致的 64-hex>",
  "acceptance_target": "local | staging | preview | preprod | ppe",
  "lane": "<预发环境或泳道名，local 不填>",
  "independent_evidence_recorded_before_reconcile": true,
  "independent_evidence_paths": ["<仓外独立产物路径>"],
  "items": [
    {
      "id": "1",
      "surface": "ui | data | api | auth | defaults | cli",
      "status": "passed | failed | unverified | not_applicable",
      "artifact": "<仓外结构化证据 JSON 或只读 SQLite 文件路径>",
      "query": "<仅直接读回 SQLite 文件时填只读 SELECT>",
      "observed_path": "<可选点分路径，如 dom.text / rows.0.label>",
      "expected": "<预期值或键值子集>"
    },
    {
      "id": "3",
      "status": "passed",
      "observations": [
        {"surface": "ui", "artifact": "<UI 产物>", "observed_path": "dom.text", "expected": "<预期>"},
        {"surface": "data", "artifact": "<DB 产物>", "query": "<只读 SELECT>", "observed_path": "rows.0.label", "expected": "<预期>"}
      ]
    }
  ],
  "production_only_handoff": {"target_skill": "robin-release", "items": ["<声明的仅生产可证项，精确匹配>"]},
  "release_observations": ["<可选：无基线观察项，与功能正确性分离、不阻断>"]
}
```

- **逐面真实产物校验**（`handoff_gate.py check-verdict` 直接读取磁盘产物内容，不凭文件名、标签或自声明 `passed`/`ok: true` 放行）：
  - `ui`：须含真实 `url`（`http`/`https`/`file`）与 `dom` / `elements`（`selector` + `text`/`value`/`visible` 等实测字段；若附 `screenshot` 验 PNG/JPEG/WEBP 文件头）。
  - `data`（DB/SQLite）：直接给只读 SQLite 文件（校验文件头并执行只读 `query`）或结构化 JSON（`engine`/`store`/`database` + `query`/`table`/`key` + `rows`/`before`&`after`/`record`）。
  - `api`：`method` + `path`/`url` + 整数 `status_code` + `body`/`response`/`readback`。
  - `auth`：`actor`/`role` + 服务端目标（`method`+`path` 或 `command`）+ 整数 `status_code`/`exit_code`。
  - `defaults`：`target_process`/`runtime`/`env` + `key`/`setting` + `observed`/`value`。
  - `cli`（含 `prompt`/`skill`）：`command`/`entry`/`prompt`/`fixture` + 整数 `exit_code` 或 `output`/`observed`。
- **多面条目与迁移**：单条必过项涉及多个行为面（如同时核验 `ui` 与 `data`）时，可由清单正向子句自动推导或通过 `handoff.json` 的 `required_surfaces` 显式钉死，所有必需行为面在 `reviewer_brief` 与 `verdict` 中完整保留且须全部独立读回通过（单面或反例提及的 API 成功均记 `未验证`）。清单环境段同时支持 `## 上不上 PPE`（`PPE` 可换成 `staging` / `preview` / `preprod`）与 `## 环境与方法`（明确本地或预发执行，模糊环境仍判 `未验证`）；硬门槛段同时支持 `## 硬门槛` 与 `## 必须通过`。`production_only_items` 按精确 ID 或精确文本逐项核对，不做子串合并。旧版缺 `plan_sha256` / `surface` / `expected` 的 `verdict.json` 需按上表补齐后重跑 `check-verdict`。Reviewer 在自身原始证据落盘前不读 `executor_scripts` 与 `executor_evidence`。

## Reviewer Evidence Ledger

每个必需行为至少对应一条记录；一条证据可支持多项行为，但要明确映射。

| Evidence ID | Behavior ID | Surface | Action | Environment | Revision | Observed result | Artifact / provenance | Status |
|---|---|---|---|---|---|---|---|---|
| E1 | S1 | CLI / API / DB / DOM / screenshot / log | 实际动作 | local / PPE / prod | SHA 或 dirty snapshot | 原始观察 | 命令、日志 ID、截图或页面位置 | PASS / FAIL / BLOCKED / MISSING |

`PASS` 表示证据与预期一致；`FAIL` 表示直接冲突；`BLOCKED` 表示环境或权限阻塞；`MISSING` 表示没有证据。后两项都不能写成已验证。

## 按任务选择证据

| 任务 | 工程检查 | 结果证据 |
|---|---|---|
| backend bug | 定向单测、回归、lint/typecheck（适用时） | 可复现输入的 CLI/API/RPC 输出；涉及异步时再看回调、状态或 DB |
| UI 修改 | 前端 build、相关测试 | 实际页面操作、DOM/可见文本、截图；数据交互变化时补网络请求 |
| refactor | 原有测试、类型检查、Diff 范围 | 关键入口前后行为一致；没有新增外部语义或意外文件 |
| configuration | 语法、schema、加载测试 | 目标环境实际解析值、选择路径或生效行为；仅改文件不算生效 |
| 跨仓库/协议 | 各仓库定向测试与 schema 检查 | 生产方 → 协议 → 消费方 → 最终可见结果逐段证明 |

只选择需求真正需要的行。没有 UI 就不要求截图；没有部署诉求就不伪装生产证明。

## 有效性规则

- 证据必须能追到原始输出，摘要、文件名或自声明 `passed` / `{"ok": true}` 都不能代替对应行为面的真实产物。
- 错 SHA、错环境、锁定清单 digest（`plan_sha256`）缺失或不符、产物缺失/不可用/跨面混用、或漏交已声明的仅生产可证项，一律记 **`未验证`（`UNVERIFIED` / 退出码 `2`）**；在已核验 SHA 与环境上从真实产物读到的 `observed` 与 `expected` 不符记 **`失败`（`FAILED` / 退出码 `1`）**。
- 通用测试全绿只证明工程检查通过；定向断言可证明它实际覆盖的行为和层级。
- 必需 artifact 缺失时不允许用推理、实现者说明或另一个环境的结果补位；已声明的仅生产可证项须全部移交 `robin-release`（与功能正确性及无基线观察项分列）。
- **新 SHA 或清单更新后自动作废旧交接与旧验收结论**；行为相关代码、配置、依赖或锁定清单变化后重新交接并取证，旧记录保留为历史，不覆盖。
- 证据够用即止，避免重复截图、整段日志和无关产物。

## 覆盖率

最终明确写：`Evidence coverage: X/Y required behaviors`。只有 `X = Y` 且没有冲突证据时，功能结论才可能是 `VERIFIED`。
