# 方法来源

- [Google Engineering Practices — Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html)：一次只交付一项完整改动，功能和大重构分开。
- [Google Engineering Practices — What to look for](https://google.github.io/eng-practices/review/reviewer/looking-for.html)：分别检查设计、功能、复杂度、命名、注释和测试。
- [Matt Pocock — code-review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md)：分开看项目规范和需求符合度，警惕模糊命名、转发层和过早抽象。
- [Superpowers — verification-before-completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md)：完成结论必须有新鲜证据。
- [Alibaba Open Code Review](https://github.com/alibaba/open-code-review)：结合仓库检查命名、架构、异常范围和改动边界。

这里保留的取舍：不自动提交或发布；不强制所有任务 TDD；不因“以后可能复用”新增实体；功能改动和相邻重构分开。

## 本次取舍

精确版本见 [UPSTREAM.md](../UPSTREAM.md)。借鉴 Matt 的真实行为检查、可检验假设和 deletion test；不采用强制复现后才允许推理、固定假设数或每个测试位置都需审批。借鉴 Waza 的正常版本比较与只读调查、pstack 的同场景复查与重构行为比较；不自动提交、开 PR 或强制多 Agent。Ponytail 的复用与减少无效结构原则已经内化，不按最短行数裁决，也不限制项目测试框架。
