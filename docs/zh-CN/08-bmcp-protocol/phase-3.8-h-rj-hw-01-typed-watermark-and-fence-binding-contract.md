# Phase 3.8 H-RJ-HW-01 — 类型化高水位与 Fence 绑定契约

中文对应文档拆分为两个模块。[双语规范索引](../../../08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md)。

# Phase 3.8 H-RJ-HW-01 — 类型化高水位与 Fence 绑定契约

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 1. 文档标识与状态

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 1.1 规范身份

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 1.2 规范性解释

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 1.3 关闭条件

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 2. 问题陈述（F1/F2/F3 及实测证据）

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 2.1 Finding 与实测结论

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 2.2 实测探针证据

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 2.3 核心设计原则

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 3. 规范类型：ProducerRegistrationHighWater

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.1 定义

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.2 命名空间字段

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.3 与 `owner_sequence_namespace` 的关系

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.4 Snapshot 和 membership proof 字段

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.5 唯一等式

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.6 ProducerRegistrationHighWater 判定表

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 3.7 序号 cutoff

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 4. 命名空间绑定与唯一等式

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 4.1 必需的命名空间身份

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 4.2 Snapshot、proof 和 row 绑定

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 4.3 判定顺序

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 4.4 缺失的权威 namespace 材料

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 5. 规范类型：ForgetFenceGeneration

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.1 定义

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.2 现有 Schema 缺陷

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.3 Schema 新增 A — `forgetFenceGeneration`

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.4 Schema 新增 B — `forgetFenceCurrentnessProof`

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.5 Schema 新增 C — `ownerSnapshot`

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.6 Schema 新增 D — `ownerSnapshotMembershipProof`

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.7 Schema 新增 E — owner evidence Forget 分支

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.8 Target-set digest 与 lineage manifest digest

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 5.9 唯一 Fence 绑定

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 6. Fence 当前性证明与判定顺序

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 6.1 必需验证顺序

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 6.2 判定表

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 6.3 当前性要求

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 7. Schema 新增（字段名、类型、必填性、`$defs` 位置）

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 7.1 Schema 契约新增内容

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 7.2 名义类型要求

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

### 7.3 版本兼容

> Content: [Part 1](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md)

## 8. Validator 合一（方案 C、修改清单、版本化契约）

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.1 实测分叉

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.2 设计方案

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.3 修改清单

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.4 共享模块契约

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.5 字段集合分离

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.6 既有测试影响

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 8.7 版本相等要求

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

## 9. 永久禁止项

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

## 10. 一致性测试向量 V01–V24

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 10.1 测试状态

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 10.2 完整测试向量表

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 10.3 V16 双 Validator 要求

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 10.4 跨版本负向测试

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

## 11. 证据状态：探针、NOT RUN 声明、Storage NOT_SUPPLIED、最低替代证据

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.1 机械探针状态

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.2 历史 CI 排除

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.3 最低替代性实现证据

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.4 条件 5 — Exact-head CI 要求

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.5 强制 NOT RUN 声明

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.6 禁止性声明

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.7 Storage 证据状态

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.8 Storage 字段级核验表

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 11.9 Storage Owner 交付要求

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

## 12. 关闭条件映射、复查点与非声明事项

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.1 文档和实现载体

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.2 建议子 Finding

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.3 复查处置

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.4 复查点

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.5 已确认发现

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.6 明确非声明事项

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.7 最终状态表

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)

### 12.8 最终处置

> Content: [Part 2](phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md)
