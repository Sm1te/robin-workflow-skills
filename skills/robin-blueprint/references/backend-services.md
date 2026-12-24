# 跨服务后端方案

仅在 Python/Go 微服务、API/RPC、存储或跨服务改造时读取。

- 按当前仓库确认 handler/service/repository、IDL、数据库和外部服务边界，不预设每个项目都用同一框架。
- 写清调用方、协议、消费方，以及字段和状态的唯一负责位置；身份、授权、凭证传递与失败处理分别说明。
- 涉及迁移时说明真实已发布数据、执行顺序、环境和回退条件；内部未发布格式直接改。
- 接口、数据、实施顺序和验收条件对应同一行为。
- 以下模板按需要删减；项目约定来自当前项目文件，不在通用 Skill 内复制具体服务或表名。


Use this structure when writing a full proposal:

```markdown
# {Title}

## Background

## Scope

## Functional Breakdown

| ID | Name | Description | Service/Module | Dependency | Priority |
|----|------|-------------|----------------|------------|----------|

## Current State

### F1 {Name}
- Business:
- Code path:
- Storage / dependency:

## Technical Design

### F1 {Name}
#### Overview
#### Interface changes
#### Data changes
#### Logic changes
#### Compatibility / rollout

## Integration Points

## API / IDL Contract

## Service Change List

| Service | Change | Type | Notes |
|---------|--------|------|-------|

## Implementation Sequence

| Slice | End-to-end behavior | Blocked By | Acceptance Evidence |
|-------|---------------------|------------|---------------------|

## Risks And Open Questions
```
