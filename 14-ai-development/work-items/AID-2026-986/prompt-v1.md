# AID-2026-986：LC-10 时间域隔离实现派发提示词

你是 `oahcom/AiMemoryBrainArchitecture` Rust workspace 的实现作者。目标是在工作树 `D:\code\wt-lc10`、分支 `feat/domain-event-time-nominal` 上实现 AID-2026-986。基线 `origin/main`：`cfbab80edeeaf689a1db59b4e20344a645d21243`。

## 一、先读取并核实

按顺序读取：
1. `specs/V3_LANE_C_evidence_cas.md`：完整理解 LC-10「时间域隔离」的类型边界与验收要求。
2. `specs/V3_LANDED_MAP.md`：确认 LC-10 的落地状态与证据。
3. `crates/memory-domain/src/domain_value_objects.rs`：核对现有七个值对象、构造器、访问器、derive 和 compile_fail doctest 风格。
4. `crates/memory-domain/src/lib.rs`：核对模块声明、公开导出及既有 compile_fail doctest。
5. `crates/memory-event-store/src/lib.rs`：核对 `EventEnvelope`、`event_time` 和所有相关调用点。

不得仅依据本提示词推测现有代码；以实际读取内容为准。

【附件A：crates/memory-domain/src/domain_value_objects.rs 全文】

【附件B：crates/memory-event-store/src/lib.rs 第 1–40 行】

## 二、实现目标

在 `memory-domain` 中新增名义时间域类型，使以下概念不能通过 Rust 类型系统混用：

- `EventTime`：领域事件发生时间。
- `RecordedTime`：事件被记录的时间。
- `LogicalCommitOrder`：规范提交顺序。

严格依据 LC-10 原文核对三个类型的语义、字段类型及 API。不得自行扩大规格或将三个概念合并。

实现要求：
1. 新增独立源文件承载新类型，不修改 `domain_value_objects.rs` 中任何已有类型。
2. 新类型采用现有值对象风格：私有字段、明确的 `const fn new(...) -> Self`、适当的 `const fn value(...)`、与值语义匹配的 derive。
3. 不提供隐式跨域转换，不实现跨域比较，不提供无意义的 `Default`。
4. 添加 `compile_fail` doctest，至少证明：
   - `event_time_is_not_commit_order`
   - `recorded_time_is_not_commit_order`
   - `canonical_cursor_is_not_event_time`
5. 根据实际模块结构完成必要的 `mod` 声明及公开导出。
6. 不得新增任何 Cargo 依赖。特别禁止引入 `trybuild`；编译失败边界全部通过 `compile_fail` doctest 验证。

## 三、严格禁止

- 修改 `domain_value_objects.rs` 中现有七个类型的定义、表示、构造器、访问器、derive 或 doctest。
- 修改 `PermissionEpoch`，包括其表示和相关实现；该类型正由相邻切片 `refactor/2026-12-03-domain-unify-permission-epoch` 收紧。
- 新增依赖、修改 Cargo.toml/Cargo.lock 来引入依赖。
- 将 `EventTime`、`RecordedTime`、`LogicalCommitOrder` 退化为别名、普通整数或可互换类型。
- 修改无关模块、测试、工作流或文档。
- 假定 event-store 单写者 LC-09 改动不存在。

## 四、必须明确回答的第二问：event-store 是否接线

检查 `crates/memory-event-store/src/lib.rs` 当前 `EventEnvelope.event_time: Option<TimeValue>` 及其全部构造、读取、序列化和调用点。

在交付结果中必须明确选择以下一种：

**A. 本片修改 event-store**

若决定修改：
- 给出每一处修改的完整 old/new。
- 列出全部受影响调用点及对应调整。
- 说明 `Option<TimeValue>` 如何迁移到新时间域类型，保证语义不混淆。
- 说明与正在进行的 event-store 单写者 LC-09 改动如何避免冲突。
- 不得只改字段声明而遗漏调用点。

**B. 本片不修改 event-store**

必须明确写出：

「本片只落 domain 类型，接线另立一片。」

并说明保留 `Option<TimeValue>` 的原因及后续接线需要处理的调用点范围。

不得回避此问题或仅以风险描述代替明确裁决。

## 五、验收

至少执行并报告：

```powershell
cargo test -p memory-domain
cargo test -p memory-event-store
```

另外验证客户端 `EventTime` 不参与提交序号分配：检查提交序号分配路径及相关测试，证明其输入来源为规范提交顺序，而不是客户端提供的事件时间。

三个 `compile_fail` doctest 必须实际执行并通过，不能仅检查文档文本。

## 六、交付格式

最终回复必须按以下结构输出，不得省略：

### 1. 新增文件全文
逐个给出新增文件路径及完整内容，不得用省略号代替。

### 2. 逐处 Old/New
每处修改独立列出：
- 文件路径
- 修改位置或符号
- Old：完整原文
- New：完整替换文本
- 原因：对应 LC-10 语义或类型安全要求

新增文件标注为 `NEW FILE`，Old 写 `N/A`，New 给完整文件内容。

### 3. event-store 接线裁决
明确选择 A 或 B，并完整满足第四节的对应输出要求。

### 4. 验收结果
列出实际执行命令、退出状态及关键结果；未执行的项目明确标记未执行，不得声称通过。

### 5. 改动边界
列出所有变更文件，并确认未修改既有七个值对象、`PermissionEpoch` 表示及 Cargo 依赖。

所有内容必须与实际工作树一致。不要输出未经核实的代码或调用点。
