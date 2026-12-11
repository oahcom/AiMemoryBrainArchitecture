---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3228"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Forget T2 流式恒定内存验真、向量分区扫描容量边界与二进制编码契约中文镜像（#3228）。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md"
    en: "docs/en/10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md"
    zh-CN: null
---
# Forget T2 流式恒定内存验真、向量分区扫描容量边界与二进制编码契约

- 源规范：[规范性原文](../../../10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md)
- 源版本：50daa1254b33464dc8448e93c2fbf560f2c8d467
- 英文镜像：[Forget T2 Streaming Verification, Vector Scan Bounds, and Binary Encoding Contract](../../en/10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md)

**权威与范围：** 本规范位于 `10-storage-consistency/`，追踪 Issue #3228（`#3136` 的纯架构合规替代单），严格锚定基线 `origin/release/2026-12-09`（`9d81638ecac5920e8da727368d603fe0273b8f14`）。编码演进挂钩 B1（`#3225`）Schema 迁移规范，并严格保留 A4（`#3222`）`IndexWatermark` / `IndexAuthoritySnapshot` 边界，不修改 `crates/**` 或 `storage-physical-consistency-contract.md`。

## 1. Forget T2 流式恒定内存验真与并发快照一致性

1. **替换整库读入（`crates/memory-storage-sqlite/src/forget.rs:532-535`）：** 基线 `std::fs::read` 将整库及 sidecar 载入内存，存在 OOM 风险。实现 MUST 替换为固定 **`64 KiB`** 流式缓冲区、跨块重叠窗口（`canary_len - 1`）与去重起始偏移规则，并冻结最大 `canary` 长度上限 **`4096 B`**，保证峰值内存严格 O(1)。
2. **SQLite 载体快照与写静默前置条件：** 扫描任何 SQLite 载体前，验真器 MUST 满足二选一一致性前置条件：(a) 先执行独占写静默 `wal_checkpoint(TRUNCATE)`（`busy == 0` 且剩余 WAL 帧归零），并在整个 `64 KiB` 流式扫描窗口期间持续维持可验证的独占写静默屏障（阻断并发写入，与第 1.3(b) 节保持对称）；或 (b) 基于一致性快照（如通过 `sqlite3_backup` 生成独立快照副本）并在该快照副本上执行流式扫描，以消除扫描期间并发写入的一致性缺口。
3. **外部文件主前置屏障与辅助二次校验：** 因单靠 `(inode, mtime_ns, size_bytes)` 无法防范扫描期间等长原地覆写并伪造/恢复 `mtime`，外部文件扫描 MUST 满足二选一主前置条件：
   - **(a) 不可变快照副本：** 通过原子 CoW/文件系统快照或在复制获取全过程持有可验证的独占写静默屏障来创建目标外部文件的不可变快照副本，校验摘要后在该副本上执行 `64 KiB` 流式扫描；或
   - **(b) 独占写静默屏障：** 在整个流式扫描窗口持有可验证的独占写静默屏障，阻断并发写入。
   原 `(inode, mtime_ns, size_bytes)` 三元组降级为**辅助二次校验**。
4. **并发变更 Fail-Closed 处置：** 若主屏障失效、跨块期间检测到并发变更或扫描前后 `(inode, mtime_ns, size_bytes)` 任一字段变化，验真器 MUST 立即 Fail-Closed 返回 `ConcurrentMutationDetected`（仅在有界重试内重扫或阻断），且 MUST NOT 输出跨代际撕裂或被覆写污染的验真结果。

## 2. 向量分区扫描容量边界（`crates/memory-storage-sqlite/src/vector_index.rs:731-780`）

1. **显式请求级 `max_scan_docs` 上限：** `crates/memory-storage-sqlite/src/vector_index.rs:731-780` 的 `vector_documents` 分区扫描 MUST 强制单次查询显式上限 `max_scan_docs`：
   - `default = 4096`
   - `min = 1`
   - `hard_max = 16384`
2. **超限 Fail-Closed 语义：** 分区扫描超出 `max_scan_docs`（或调用方传入 `< 1` / `> 16384`）时，查询 MUST Fail-Closed 返回 `ScanLimitExceeded`，MUST NOT 静默部分截断返回。
3. **不可绕过权威与正交性：** 鉴权、`Memory`/`Version` 级 ForgetFence 校验与 A4（`#3222`）`IndexWatermark` / `IndexAuthoritySnapshot` 校验仍为强制前提，MUST NOT 被扫描上限或二进制编码绕过。

## 3. 向量二进制编码（`AIMBV1`）与双格式无损回滚边界

1. **冻结二进制布局：** 向量嵌入 MUST 采用 12 字节定长头后接 Little-endian IEEE-754 `f32`（`binary32`）数组：
   - `magic = b"AIMBV1"`（6 字节）
   - `format_version = 1u8`（1 字节）
   - `flags = 0u8`（1 字节）
   - `dim: u32 LE`（4 字节）
   - 负载：`dim` 个小端 IEEE-754 `f32` 数值（`4 * dim` 字节）
2. **容量与数值校验：** 实现 MUST 强制 `max_dim = 16384`、最大 BLOB 字节上限 **`65548 B`**（`12 + 16384 * 4`）、精确长度相等 `byte_len == 12 + dim * 4`，并 MUST 拒绝任何 `NaN` 或 `Infinity` 非有限数值。
3. **单一权威写入与双格式读兼容：** 新写入 MUST 仅使用 `AIMBV1` BLOB 格式（严禁 JSON 与 BLOB 双写；`crates/memory-storage-sqlite/src/forget.rs:80-98` 的后台重试策略保持正交）。读取端可在 B1（`#3225`）单向 `user_version` 升级期间兼容旧 JSON 行。
4. **围绕 `MigrationCommitted` 的无损回滚边界：**
   - **`MigrationCommitted` 达成前（无新增 BLOB 写入）：** 回滚 MUST 凭已校验的预迁移快照实现 100% 无损恢复。
   - **越过 `MigrationCommitted` 且存在新增 BLOB 写入：** 严禁直接回放旧快照或原地降级，MUST Fail-Closed 拒绝。此时回滚 MUST 先进入 `RestoreFenced` 写静默屏障并运行显式离线逆向导出工具，将全部 BLOB 记录还原为规范 JSON 后再切换版本，确保新增写入零丢失。

## 4. 机检状态转换表与负向验证矩阵

### 4.1 流式扫描与编码迁移状态机

| 当前状态 | 事件 / 条件 | 目标状态 | 规范处置结果 |
|---|---|---|---|
| `ScanArmed` | SQLite `wal_checkpoint(TRUNCATE)`（`busy == 0` 且剩余 WAL 帧归零）且全扫描窗口维持独占写静默屏障或独立 `sqlite3_backup` 快照，或外部原子/写静默不可变快照/全扫描窗口独占写静默屏障生效；`canary <= 4096 B` | `ScanCompleted` | O(1) `64 KiB` 扫描完成且辅助 `(inode, mtime_ns, size_bytes)` 未变更 |
| `ScanArmed` | 主屏障失效或 `(inode, mtime_ns, size_bytes)` 发生变更 | `ConcurrentMutationDetected` | Fail-Closed；拒绝撕裂或污染结果 |
| `MigrationPrepared` | JSON→BLOB 升级尚未越过 `MigrationCommitted` 且无新增 BLOB 写入 | `MigrationRolledBack` | 凭预迁移快照 100% 无损回滚 |
| `MigrationCommitted` | 已产生新增 BLOB 写入时尝试直接降级 | `RestoreFenced` | Fail-Closed；须进入 `RestoreFenced` 并离线逆向导出为规范 JSON |

### 4.2 负向验证矩阵

| 用例 ID | 输入前提 | 违规 / 故障条件 | 预期 Fail-Closed 错误语义 |
|---|---|---|---|
| `VEC-NEG-01` | 触发 Forget T2 验真（`forget.rs:532-535`） | `canary` 长度 `> 4096 B` | 拒绝（`InvalidCanaryLength`）；扫描前 Fail-Closed |
| `VEC-NEG-02` | `canary` 横跨两个 `64 KiB` 分块边界 | 省略重叠窗口（`canary_len - 1`）或重复计数偏移 | 必须精确命中跨块匹配一次且无 OOM |
| `VEC-NEG-03` | 外部文件扫描未持不可变副本或写静默屏障 | 扫描期间发生等长覆写或 `(inode, mtime_ns, size_bytes)` 漂移 | Fail-Closed（`ConcurrentMutationDetected`）；禁止输出结果 |
| `VEC-NEG-04` | 分区行数超出 `max_scan_docs`（`vector_index.rs:731-780`） | 查询超限（默认 `4096`、硬上限 `16384`） | 拒绝（`ScanLimitExceeded`）；MUST NOT 静默截断 |
| `VEC-NEG-05` | 向量负载含 `NaN` 或 `Infinity` | BLOB 中出现非有限 IEEE-754 `f32` 值 | 拒绝（`NonFiniteVectorValue`）；拒绝持久化与检索 |
| `VEC-NEG-06` | BLOB 的 `magic`/`format_version`/`flags` 非法或 `byte_len != 12 + dim * 4` 或 `dim > 16384` | 头部字段或长度不匹配 | 拒绝（`InvalidVectorBinaryFormat`）；Fail-Closed |
| `VEC-NEG-07` | 迁移已越过 `MigrationCommitted` 且存在新增 BLOB 写入 | 试图直接回放旧快照或原地降级 | 拒绝（`RestoreFenced`）；须先离线逆向导出为 JSON |
