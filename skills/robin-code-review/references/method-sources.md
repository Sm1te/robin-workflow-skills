# 方法来源

- [Cucumber Example Mapping](https://cucumber.io/docs/bdd/example-mapping/)：用规则、例子和问题澄清需求，不强制完整 Gherkin。
- [Microsoft Code Review Guidance](https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/reviewer-guidance/)：设计和代码质量分开看，测试也属于审查范围。
- [Matt Pocock — code-review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md)：项目规范和需求符合度分开检查。
- [Anthropic — Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)：实现和验收分开，先定可测试标准，再检查 UI、API 和数据。
- [Google — Practical mutation testing at scale](https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/)：用变更范围内的反例判断测试是否真的覆盖逻辑。
- [LobeHub — acceptance Skill](https://github.com/lobehub/lobehub/blob/canary/packages/builtin-skills/src/acceptance/SKILL.md)：借鉴证据类型覆盖、观察面选择和修复后重新取证；因许可证与平台绑定，只独立实现高层方法，不复制正文、模板或 CLI 流程。版本与取舍见 [`../UPSTREAM.md`](../UPSTREAM.md)。

这里保留的取舍：场景先行，但不强制 TDD；实现者不能自签验收；代码和功能分别给结论；本地测试不能代替集成、PPE、持久化、发布或 UI 证据；Evidence Manifest 是轻量交接，不引入专用平台或固定目录。

## 合并后的方法

来源精确版本与保留许可证见 [UPSTREAM.md](../UPSTREAM.md)。正确性先于简化；影响检查沿真实消费者和安全前提展开；完整验收按需求逐项核验证据。最短 diff、固定反例数量、多模型票数和工程检查全绿都不能替代结论依据。
