---
document_metadata:
  domain: "consistency-recovery"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3472 (SR20-05)：Phase-1 SQLite 意图租约、短事务与隐藏可见性对齐垫片中文镜像"
        - "Issue #4245 (SSOT-4)：已合并收敛至 sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3472（SR20-05）与 #4245 的合并对齐垫片中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Phase-1 SQLite SR20-05 对齐垫片中文镜像，指向统一 Phase 1 Intent/Lease SSOT"
    canonical_scope_id: "consistency-recovery/phase1-sqlite-intent-lease-short-txn-prepared-hidden"
    canonical_scope_keywords:
      - "sqlite-short-txn"
      - "intent-lease-fencing"
      - "prepared-hidden"
      - "open-storage-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: "10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    en: "docs/en/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

- 源规范：[Canonical source](../../../10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md)
- 源版本：6fcc888157212e1484a74f50153744a626004848

# Phase-1 SQLite 意图租约、短事务与隐藏可见性对齐契约（`SR20-05`）

> **状态**：`Draft` / `Unverified` / `Non-Canonical` / `Informative`（Issue `#3472` / `SR20-05` 的合并对齐垫片，由 Issue `#4245` / `SSOT-4` 收敛）
> **单一真相源（SSOT）**：所有 Phase 1 `SQLiteDurabilityProfile-V1` Intent/Lease 规则、单调时钟租约截止时间、统一 5 态机 `{PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}` 以及统一错误码（`LEASE_EPOCH_STALE`、`ALREADY_COMMITTED`、`STORAGE_BUSY_RETRYABLE`、`ERR_LOCK_HOLD_VIOLATION`）均已合并收敛至 **`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`**。旧版 `#3472` 中的 UTC 挂钟过期判定（`now_utc > lease_expires_at_utc`）、4 态命名与 `ERR_STALE_FENCING_TOKEN` 已在 `#4245` 下**退役**。本文档严格绑定 `I-13`、`I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`GOV-DOC-002`，不引入超出 `I-24` 的新不变量。

## 1. `BEGIN IMMEDIATE` 与锁外协调纪律（Rank 0）

每个 Phase-1 SQLite 写事务 MUST 以 `BEGIN IMMEDIATE` 开启，执行统一 `PRAGMA busy_timeout`（基线 5s），并遵守 `max_write_txn_ms`（默认 `50 ms`，`I-22`）：
- **写锁内零外部 I/O**：严禁在持有 SQLite 写锁期间执行外部 RPC、跨服务协调、Owner I 远程授权等待、LLM/模型推理或人工/策略审批等待（违者快速失败并返回 `ERR_LOCK_HOLD_VIOLATION`）。

## 2. 逻辑存储表与单调时钟对齐

| 逻辑表 | 对齐模式与不变量（SSOT：`sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2） |
|---|---|
| `storage_fencing_clock` | `(scope_key PK, highest_fencing_token)` — 按作用域严格单调递增的本地围栏计数器（`I-13`、`I-16`） |
| `storage_write_intents` | `(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_epoch, boot_id, clock_epoch, lease_deadline_mono_ms, clock_skew_grace_ms, state ∈ {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}, owner_domain_ref, created_at_utc, updated_at_utc)` — **仅允许绑定到 `(boot_id, clock_epoch)` 时钟域的单调 `lease_deadline_mono_ms` + `clock_skew_grace_ms`；严禁 UTC 挂钟判过期与跨重启裸单调值比较（`ERR_CLOCK_DOMAIN_MISMATCH`）**（`created_at_utc`/`updated_at_utc` 仅作审计）。 |

## 3. 两段式短事务可见性翻转与 `v_visible_*` 读隔离

多步或需外部协调的写入 MUST 拆分为由 Rank 0 锁外协调分隔的两段短 `BEGIN IMMEDIATE` 事务：
1. **Txn 1（准备隐藏意图）**：原子递增 `storage_fencing_clock.highest_fencing_token` / `lease_epoch` 至 `T`，以 `LEASED`（隐藏态；取代旧称 `PREPARED_HIDDEN`）写入 `storage_write_intents`，持久化隐藏载荷行并立即提交。
2. **Rank 0 锁外协调**：在不持有任何 SQLite 锁的情况下执行外部协调、Owner I 授权证明获取或产物暂存。
3. **Txn 2（CAS 可见性翻转）**：执行以 `state = 'LEASED' AND lease_epoch = :T` 保护的原子 CAS -> 将意图与载荷行转为 `COMMITTED`（取代旧称 `VISIBLE_COMMITTED`）并分配无空洞 `commit_watermark`。若被围栏拦截或不匹配，则 fail-closed 中止并返回 `LEASE_EPOCH_STALE`（取代 `ERR_STALE_FENCING_TOKEN`，`I-16`）。
- **常规读隔离（`v_visible_*`）**：所有常规读查询 MUST 过滤 `state = 'COMMITTED'`（经由 `v_visible_*` 视图/谓词）；`PENDING`、`LEASED`、`EXPIRED` 与 `ABORTED` 行 MUST 对常规读者零暴露（`I-13`、`I-20`）。

## 4. 单调孤儿协调器与 `OPEN-STORAGE-01` 权限边界

- **单调过期孤儿围栏**：后台协调器检测**单调** `lease_deadline_mono_ms + clock_skew_grace_ms` 已超时的意图（严禁使用挂钟 `now_utc > lease_expires_at_utc`），原子递增 `storage_fencing_clock.highest_fencing_token` 至 `T' > T`，将孤儿经 `EXPIRED` -> `ABORTED`（取代旧称 `ABORTED_CLEANED`）转换并回收隐藏行，且不消耗或阻塞 `commit_watermark`，使任意延迟到达的旧持有者 `T` 均收到 `LEASE_EPOCH_STALE`。
- **`OPEN-STORAGE-01` 严格边界**：Owner G 物理意图/可见性回执仅记录存储持久化状态，MUST NOT 推进 Owner D（规范/遗忘）、Owner E（编译器）或 Owner I（授权/擦除）语义状态机。

## 5. 可证伪验收门禁（`GATE-SR20-05-01`..`06`）

- `GATE-SR20-05-01`：全部 Phase-1 写路径采用 `BEGIN IMMEDIATE` + 统一 `PRAGMA busy_timeout` + `max_write_txn_ms`（默认 `50 ms`）；写锁内注入外部 RPC 返回 `ERR_LOCK_HOLD_VIOLATION`。
- `GATE-SR20-05-02`：Txn 1 隐藏（`PENDING`/`LEASED`）行在 Txn 2 CAS 提交 `COMMITTED` 前对并发 `v_visible_*` 读者保持 100% 不可见。
- `GATE-SR20-05-03`：后台协调器严格使用单调 `lease_deadline_mono_ms + clock_skew_grace_ms`（零挂钟比较），推进 `highest_fencing_token` 至 `T' > T`，将过期孤儿转为 `EXPIRED -> ABORTED`，并以 `LEASE_EPOCH_STALE` 拒绝延迟写者 `T`。
- `GATE-SR20-05-04`：对已 `COMMITTED` 意图的重复 `idempotency_key` 重放返回 `ALREADY_COMMITTED`，零重复可见性翻转（`I-16`）且零跨 `scope_key` 围栏干扰（`I-13`）。
- `GATE-SR20-05-05`：`OPEN-STORAGE-01` 一致性证明 Owner G 物理回执永不修改 D/E/I 领域状态转换。
- `GATE-SR20-05-06`：EN/zh-CN 镜像 1:1 语义一致、零新增超出 `I-24` 的顶层不变量、零物理 crate 绑定，通过 `GOV-DOC-001` 与 `GOV-DOC-002`。
