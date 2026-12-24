---
name: robin-implement
description: 实现已明确的功能、修复、迁移或重构，完成必要验证并交接。用户说“实现、按方案改、修好、先写测试、清理这次 diff”时使用；只查原因用 robin-debug，未决定的方案用 robin-project-design 或 robin-blueprint，只读评审不进入实现。
---

# Robin Implement

完成已授权的改动，给出行为与验证证据。只要求清理时按 [cleanup.md](references/cleanup.md)；要求 test-first 时按 [tdd.md](references/testing/tdd.md)。

## 接住任务

- 读仓库规则，确认仓库、分支、工作区和对比基准，保留他人修改与暂存内容。
- 已有方案、诊断和授权直接接用，只核对影响执行的现状变化。复杂状态、迁移、跨服务任务按需用 [change-contract.md](references/change-contract.md)。
- 行为改动开工前核对锁定的 `acceptance-plan.md` 路径与 SHA-256。
- 能查的事实先查；只有会改变需求含义或授权范围的选择才问 Robin。
- 按实际操作判断授权：改本地迁移脚本不等于执行线上 DDL、删数或发布。

## 找修改位置

从真实调用入口读到结果和状态写入处，先复用已有函数、依赖、类型和数据 owner。原因未明的修复读 [robin-debug](../robin-debug/SKILL.md) 相关步骤，诊断完回到实现。新增结构要能隐藏真实复杂度或集中维护不变量；删掉后复杂度消失就是多余。

## 修改与验证

- 一次完成一个可验证的行为，用仓库现有测试框架。纯规则、状态变化和稳定复现的 Bug 优先 test-first。
- 预期来自需求、已知样本或独立计算，不照抄实现；Bug 的失败由原始问题触发，不把环境报错当复现。
- **测试边界**：锁定验收项和独立验收检查对实现者只读。可新增、修复单测：默认拦截未声明的外部网络 I/O，不写零断言或回显断言，不 mock 被测核心逻辑（见 [mocking.md](references/testing/mocking.md)）。删除或放宽已有断言须附 mutation 证据：改坏 1 行目标行为 → 该测试变红。
- 共享函数检查相关调用方；只修本任务的错误模式。改结构、字段或异常处理按需读 [surgical-rules.md](references/surgical-rules.md)，不为走不到的内部状态加 fallback、retry 或兼容分支。
- 先跑最窄有效检查，再审完整 diff，按需清理后重跑受影响检查。新证据推翻前提时改方案，不叠补丁。外部集成、持久化、安装产物、页面渲染验证到实际边界；跑不了的写明缺口。
- 有项目验证 Skill（如 `<project>-verify`）时按它做运行时验证。

## 交付

说明行为变化、关键文件、实际跑过的检查和未验证项。纯机械改动给定向检查证据即可。影响 UI / data / API / auth / defaults / prompt / Skill 的改动只标 `READY_FOR_VERIFICATION`，按 `robin-acceptance` 的“实现方交接”准备证据、`handoff.json` 和预检自检；新 SHA 作废旧交接。“测试通过”“已部署”“线上恢复”分开写。不在实现上下文调用 `robin-code-review` 或 `robin-acceptance` 给自己签字。

方法来源见 [method-sources.md](references/method-sources.md)。
