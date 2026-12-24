---
name: robin-code-review
description: 只读静态代码审查（CR 专用），按 Spec 轴与 Standards 轴审查 diff 及其真实调用方，重点检查改动边界、架构与数据归属、冗余与过度防御、仓库与测试规范，以及 Python / React / Agent 高频风险。适用于“review、CR、审代码、审 MR、检查设计或影响”；独立动态实测验收用 robin-acceptance，单点事实核验用 verify-claim。
---

# Robin Code Review（静态 CR）

只读审代码，给出静态合并建议。不改业务代码，不替动态验收签字；需实测时交 `robin-acceptance`。

## 1. 选档位

| 档位 | 适用 | 做法 |
|---|---|---|
| `quick` | 低风险局部改动：单模块、无共享接口、无并发/鉴权 | 单轮 Standards 轴，可用轻量模型 |
| `full` | 碰并发/状态顺序、鉴权、共享 API/schema、跨端行为、数据迁移 | 双轴全量审，用 `gpt-6.3-astra` |

拿不准按 `full`。

## 2. 固定依据，读完整代码

- 固定仓库、分支、base/merge-base、HEAD 与 dirty 清单；远程 MR 取真实 base/head，不猜主干名。
- **Spec**：原始需求、方案、MR 描述或用户约束。没有可靠 Spec 写「需求符合度无法判断」，不从实现反推需求。**Standards**：仓库规则、邻近实现和 [code-review.md](references/code-review.md)。
- 评审者用新上下文，不继承实现者结论；但必须读 base 与当前侧的完整函数、真实调用方、类型/协议定义和相关测试，不只看 diff。未读完的模块写明，不报全量通过。

## 3. 双轴独立审查

- **Spec 轴**（有 Spec 时）：逐条核对需求、约束与排除项，指出漏做、多做或改变既有行为的位置。
- **Standards 轴**：改动边界、架构与数据归属、冗余与过度防御、仓库与测试规范（含假测试与删断言的 mutation 证据），细则见 [code-review.md](references/code-review.md) 第 1–4 节。
- **Python / React / Agent 专项**（按改动文件触发）：FastAPI `async def` 阻塞、鉴权与异常响应泄露、React 路由与异步竞态，见同文件第 5 节。

## 4. 过滤与输出

- 每条问题经代码核实，写 **`file:line` → 触发条件 → 后果 → 最小修正**，并标可达性：`direct_production_path` / `fault_injection_reproducible` 保留证据、按影响和 ROI 判阻断或建议；`mock_only_theoretical` 不列，除非命中安全、越权、资损或数据损坏红线。详见 [code-review.md](references/code-review.md) 第 3 节。
- 不要求给不变量不可能的状态或未发布内部接口加兜底；不评风格。
- `[阻断]` ≤5 条；`[建议]` 不发回返工。同类写法在全 diff 一起改。
- **轮数**：1 轮首次全量审 + 最多 1 轮增量 diff 复核，换任务名也累计；仍有阻断交 Robin。小修经定向回归后不触发全量重审。
- 双视角评审时由汇总方去重并给单一建议，不把评审间非阻断争论转给用户。
- 输出格式见 [review-output.md](references/review-output.md)。

只在用户明确要求时扩大到全仓。用户要求修复时交 `robin-implement`。
