# AID-2026-986 — Session Evidence

## 1. 工作项身份

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-986`
- Date: `2026-12-03`
- Base branch: `main`
- Base commit: `cfbab80edeeaf689a1db59b4e20344a645d21243`
- Working branch: `feat/domain-event-time-nominal`
- Conversation ID: `6b10eb1a-50e8-83ee-9790-5a72617ac52d`
- Pull request: `#2433`（draft）
- Claim ref: `refs/heads/aid-claims/AID-2026-986`
- Claim commit: `f55e9ae8ef0ef5204f3e70426094bbac1ac6e73c`

## 2. 投递记录

本工作项涉及三次材料投递：

1. **第一次投递：派发提示词正文**

   提供 AID-2026-986 的 LC-10 实现任务、仓库基线、工作分支、读取顺序、实现约束、验收要求、event-store 接线裁决要求及最终交付格式。

2. **第二次投递：附件**

   提供 `crates/memory-domain/src/domain_value_objects.rs` 全文和 `crates/memory-event-store/src/lib.rs` 第 1–40 行，并补充 `memory-domain/src/lib.rs` 的模块声明及公开导出现状，以及 Cargo 依赖约束。

3. **第三次投递：补正要求**

   要求三个新类型的文档明确指出替代的裸值；增加三个外部结构体字面量构造失败的 `compile_fail` doctest；明确说明 `u64` 表示选择理由及其与既有 `TimeValue` 的关系。

## 3. 实际交付内容

交付文件及实现范围：

- 新增 `crates/memory-domain/src/domain_time_values.rs`。
- 修改 `crates/memory-domain/src/lib.rs`，增加 `mod domain_time_values;` 和 `pub use domain_time_values::*;` 两行。

新增类型：

- `EventTime(u64)`
- `RecordedTime(u64)`
- `LogicalCommitOrder(u64)`

三个类型均采用私有字段、`const fn new`、`const fn value`，并 derive：

`Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord`

均未实现 `Default`、`From` 或 `Deref`。

新增 `compile_fail` doctest 共 9 个：

- 3 个跨域不可比较用例。
- 3 个外部结构体字面量伪造失败用例。
- 3 个无 `Default` 用例。

新增 4 个单元测试：

- `event_time_constructor_and_accessor_round_trip`
- `recorded_time_constructor_and_accessor_round_trip`
- `logical_commit_order_constructor_and_accessor_round_trip`
- `same_domain_values_remain_orderable`

## 4. event-store 接线裁决

第二问选择 **B：本片不修改 event-store**。

裁决原文：

「本片只落 domain 类型，接线另立一片。」

本片没有修改 `crates/memory-event-store/src/lib.rs`，没有替换 `EventEnvelope.event_time: Option<TimeValue>`。

现有 `TimeValue` 的结构化时间表达与新增名义时间域类型承担不同职责。本片只建立领域类型边界，后续切片再处理两者的边界映射及 event-store 调用点接线。

## 5. 已执行门禁

| 命令 | 结果 |
|---|---|
| `cargo fmt --all -- --check` | PASS，exit 0 |
| `cargo test -p memory-domain -j 2` | PASS，exit 0；26 个 doc-test 全部通过，包含新增 9 个 `compile_fail` doctest |

## 6. 尚未执行的门禁

以下项目尚未执行，不构成通过证据：

| 门禁 | 状态 |
|---|---|
| `cargo clippy --workspace` | NOT_RUN |
| `cargo test --workspace` | NOT_RUN |
| manifest schema 门禁 | NOT_RUN |
| INDEX 渲染 | NOT_RUN |

这些项目待提交后统一执行。

## 7. 规范文件范围

本片相关且位于仓库 git tree 内的规范文件：

- `13-engineering-decisions/architecture-freeze-v3-contract.md`

`specs/V3_LANE_C_evidence_cas.md` 是仓库外的 LC-10 规格原文，不属于本提交的 git tree，因此不列入 manifest 的 `documentation`。

## 8. 审查状态

- Independent review: `NOT_ASSIGNED`
- Review status: `PENDING`
- 当前没有独立审查完成的证据。
