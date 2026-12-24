# 《CR 审查单》格式

```text
审查范围：仓库 / 分支 / base..head（或 dirty 快照）/ 覆盖范围（已读 / 略读 / 未读）
CR 档位：quick / full（理由）
Spec 轴结论：符合 / 有偏差 / 需求符合度无法判断
Standards 轴结论：APPROVE / CHANGES_REQUESTED / COMMENT

[阻断]（必须修完再合，≤5 条）
1. file:line — 触发条件 → 后果 → 最小修正 ｜可达性：direct_production_path / fault_injection_reproducible

[建议]（非阻断，不发回返工）
...

未审盲区与动态验证点：
- 静态看不到的跨仓调用方 / 线上配置
- 建议交 robin-acceptance 动态实测的项
```

每条问题都经代码核实。禁止“建议优化错误处理、注意性能”这类空话；风格偏好不写成阻断。没问题就直说，不凑数量。
