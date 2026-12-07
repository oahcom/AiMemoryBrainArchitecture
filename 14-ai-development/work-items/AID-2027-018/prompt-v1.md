# 任务：Issue #2620 —— RT-01..RT-20 对照 V3 冻结契约的真伪覆盖深度审查

## 0. 你的角色与交付纪律

你是 `oahcom/AiMemoryBrainArchitecture` 仓库架构治理的**独立审查方**。你的结论会被机械落盘为
`13-engineering-decisions/rt-evidence-ledger.md`（中文）与 `13-engineering-decisions/rt-evidence-ledger.en.md`（英文）
的刷新版本，并按 PR 流程送审。因此：

- 只依据本提示中给出的原始材料（契约原文、注册表、测试代码骨架、本地实测输出、Issue 事实）作判断，不臆造不存在的测试、符号或 Issue。
- 判定只允许两档：`PROVEN` / `PARTIAL`。`PROVEN` 要求该 RT 的测试实际覆盖 V3 原文的全部要求（含并发、故障、跨租户、物理落盘边界），而不是「退出码为 0」。
- `PARTIAL` 必须给出可核验的缺口条目（缺什么边界、为什么现有断言无法证明），并映射到 Umbrella Issue。
- 本轮**不要**输出台账正文；先输出审查矩阵与缺口明细。台账正文在后续轮次由你在同一会话产出。

## 1. 冻结事实（不得改写）

- 基线：`origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`（`feat(ci): activate daily release/YYYY-MM-DD daytime PR integration branch (#2805)`）。
- 本工作分支：`docs/issue-2620-rt-evidence-ledger`，独立 worktree。允许修改范围**仅** `13-engineering-decisions/rt-evidence-ledger.md` 及其 `.en.md`。
- Issue #2620（OPEN, P0, labels: architecture / testing / review / arch-core）标题：
  `[arch-review][P0] RT-01–RT-20 对照 V3 冻结契约的真伪覆盖深度审查与证据台账升级`。
- Umbrella Issue 事实（GitHub 实查，全部 OPEN）：

| Issue | 标题 |
|---|---|
| #1865 | [arch-core][P0] Umbrella: System Architecture & Cross-Module Ownership (01-system-architecture) |
| #1866 | [arch-core][P0] Umbrella: Domain Model, Fact/Claim & Provenance Contracts (02-domain-model) |
| #1867 | [arch-core][P0] Umbrella: Memory Brain & Storage Physical Consistency (03/10) |
| #1868 | [arch-core][P0] Umbrella: Memory Compiler & Producer Publication (04-memory-compiler) |
| #1869 | [arch-core][P0] Umbrella: Memory Runtime, Retrieval & Forget Suppression (05-memory-runtime) |
| #1870 | [arch-core][P0] Umbrella: Memory Context Manager & Versioning (06-memory-context) |
| #1871 | [arch-core][P0] Umbrella: Agent Integration & Applied Attestation (07-agent-integration) |
| #1872 | [arch-core][P0] Umbrella: Security, Authorization & Global Forget Governance (09-security-governance) |
| #1873 | [arch-core][P0] Umbrella: BMCP Protocol Canonical Baseline & Conformance (08-bmcp-protocol) |
| #1874 | [arch-core][P0] Umbrella: Phase 1 Minimal Vertical Slice (E2E-VS-01) & Rust Reference Implementation |

## 2. 本地实测输出（原样，未加工）

在 `40afc35eb8` 的干净 worktree 上执行
`python -X utf8 scripts/ci/check_rt_contract.py --jobs 2 --timeout 1800`，完整 stdout 如下：

```
RT-01 | UNVERIFIED | Existing rollback test does not prove all seven Ports share the same ActiveWriteTx.
RT-02 | UNVERIFIED | expected assertion output marker was not observed
RT-03 | UNVERIFIED | No complete concurrent Forget/Read/Index integration test is registered.
RT-04 | UNVERIFIED | No compile-fail serde and public-construction contract test is registered.
RT-05 | UNVERIFIED | No complete seven-dimension cross-binding replay test is registered.
RT-06 | UNVERIFIED | Existing epoch monotonicity tests do not establish stale Evidence invalidation end to end.
RT-07 | UNVERIFIED | No dedicated conversion-entrypoint and unknown/gap preservation test is registered.
RT-08 | UNVERIFIED | No memory-context integration test proves Stage ordering and Region-local isolation.
RT-09 | UNVERIFIED | No dedicated Host Thinking Read-Back and digest invalidation integration test is registered.
RT-10 | UNVERIFIED | No three-policy differential semantic-equivalence test is registered.
RT-11 | UNVERIFIED | No whole-ConversationTurn rotation test is registered.
RT-12 | PASS       | exit code and assertion output marker observed
RT-13 | PASS       | exit code and assertion output marker observed
RT-14 | UNVERIFIED | No dedicated independent WAL/SHM/Journal/Backup/Snapshot purge evidence matrix test is registered.
RT-15 | UNVERIFIED | Existing transport_auth inline tests are not a registered end-to-end params.principal_id dispatch test.
RT-16 | UNVERIFIED | No registered end-to-end cross-tenant search and read authorization test is available.
RT-17 | UNVERIFIED | TaintSet, ContentTrust and untrusted_source symbols are absent from the inspected repository; required APIs must be implemented before testing.
RT-18 | UNVERIFIED | Existing dispatch tests cover selected Phase-1 behavior and unknown-tool rejection but not the complete eight-dimensional parity contract.
RT-19 | PASS       | exit code and assertion output marker observed
RT-20 | UNVERIFIED | The existing test covers dependency graph constraints only; concurrent stress coverage is absent.
RT CONTRACT SUMMARY: pass=3 fail=0 unverified=17
EXITCODE=2
```

注意：`scripts/ci/check_rt_contract.py` 的证据政策是「静态注册命令 + 实际执行 + 观察到期望 marker + `coverage_complete=true`」才给 `PASS`；
`coverage_complete=false` 的 gate 恒为 `UNVERIFIED`。因此 `PASS` 数（3 条：RT-12/13/19）只代表**注册表自证的口径**，
不等价于 V3 契约全覆盖。你的分级要独立于该 JSON 字段作出，但必须与实测结果不冲突（例如 RT-02 实测 marker 未观察到，也要给出解释）。

## 3. 需要你产出的内容（严格按下列标题与顺序，便于机械解析）

```
## AUDIT-MATRIX
（20 行表格：| gate | verdict | V3 条款覆盖（列 §/BR/NT 编号）| 缺口数 | umbrella |）
## GAPS-DETAIL
（逐条 RT：G1/G2/... 每条一句话说明缺什么边界 + 现有断言为何不足 + 可执行的补测方向）
## RISK-RANKING
（按风险从高到低排列的 PARTIAL 门禁清单，说明排序依据）
## OPEN-QUESTIONS
（如需我补投某文件全文才能定级，列出精确路径；否则写 NONE）
## LEDGER-PLAN
（刷新后的台账要保留/新增哪些章节与字段：commit SHA 绑定、每 gate 的判定、缺口、umbrella、实测命令与输出摘要、保鲜规则）
```

硬性要求：

1. 20 条 RT 全部给出判定，不允许遗漏或写「待定」。
2. 重点门禁（RT-01/02/03/04/06/12/13/14/15/16/17）的缺口必须具体到「哪一类边界没测到」（并发、故障注入、跨租户、物理落盘、跨进程、时序/时钟等），不得只写「覆盖不足」。
3. 每条 PARTIAL 必须给出至少一个 umbrella 归属；归属理由一句话。
4. `LEDGER-PLAN` 必须说明如何在台账里做到「每条判定绑定精确 40 位 commit SHA + 本地实测命令输出」，以及如何处理「注册表 `coverage_complete` 与审查判定不一致」的记录口径。

## 4. 材料（原始，逐字）

# EVIDENCE PACK v2 (compact): RT-01..RT-20 audit, base 40afc35eb83761aa0f64dac893198bb064542a49

## A. scripts/ci/rt_contract.json (verbatim)
```json
{
  "schema_version": 1,
  "exclusions": [
    {
      "path": "crates/bmcp-server/tests/rt_scenarios.rs",
      "reason": "rt_01..rt_17 belong to the bmcp-server readiness namespace, not V3 RT evidence"
    }
  ],
  "gates": [
    {
      "id": "RT-01",
      "assertion": "SqliteUnitOfWork, ActiveWriteTx, seven Ports and SQLite rollback",
      "criterion": "All seven authoritative Ports participate in one write UoW, with no second connection or nested transaction and complete rollback across affected tables.",
      "command": [
        "cargo",
        "test",
        "--offline",
        "--manifest-path",
        "crates/memory-storage-sqlite/Cargo.toml",
        "--test",
        "uow_atomicity",
        "uow_atomicity_rolls_back_fence_and_index_together",
        "--",
        "--exact",
        "--nocapture"
      ],
      "cwd": "repo_root",
      "required_paths": [
        "crates/memory-storage-sqlite/Cargo.toml",
        "crates/memory-storage-sqlite/tests/uow_atomicity.rs"
      ],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "(?m)^test uow_atomicity_rolls_back_fence_and_index_together \\.\\.\\. ok$"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "Existing rollback test does not prove all seven Ports share the same ActiveWriteTx.",
      "coverage_complete": false
    },
    {
      "id": "RT-02",
      "assertion": "SqliteDAuthority::advance_fence and ActiveWriteTx",
      "criterion": "FTS writes must be gated by current D Authority and cannot use a local Storage Projection as an independent authority decision.",
      "command": [
        "cargo",
        "test",
        "--offline",
        "--manifest-path",
        "crates/memory-storage-sqlite/Cargo.toml",
        "--test",
        "rt02_single_uow_fence",
        "rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected",
        "--",
        "--exact",
        "--nocapture"
      ],
      "cwd": "repo_root",
      "required_paths": [
        "crates/memory-storage-sqlite/Cargo.toml",
        "crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs"
      ],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "(?m)^test rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected \\.\\.\\. ok$"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "The existing test name establishes same-transaction fence behavior but does not independently prove every FTS write is gated by current D Authority.",
      "coverage_complete": false
    },
    {
      "id": "RT-03",
      "assertion": "Concurrent Forget, Read, Index and SQLite authority state",
      "criterion": "Concurrent Forget, Read and Index interleavings must never expose fenced data or produce split-brain between D Authority and Storage Projection.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT03_CONCURRENT_FORGET_READ_INDEX_OK"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No complete concurrent Forget/Read/Index integration test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-04",
      "assertion": "AuthorizationEvidence, ForgetFenceEvidence, CommitEvidence and CommitEvidenceReceipt",
      "criterion": "External serde deserialization and unchecked construction must not create valid authoritative Evidence values.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT04_EVIDENCE_CONSTRUCTION_REJECTED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No compile-fail serde and public-construction contract test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-05",
      "assertion": "Principal, Tenant, Scope, Operation, PermissionEpoch, ForgetFenceCursor and CanonicalCommit",
      "criterion": "Replacing any one of the seven Evidence bindings with another principal, tenant, scope, operation, epoch, fence cursor or canonical commit must cause verification rejection.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT05_SEVEN_DIMENSION_BINDING_REPLAY_REJECTED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No complete seven-dimension cross-binding replay test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-06",
      "assertion": "PermissionEpoch and stale authorization Evidence",
      "criterion": "Advancing PermissionEpoch must invalidate previously issued Evidence, while same-epoch idempotence cannot restore stale authorization.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT06_STALE_EVIDENCE_REJECTED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "Existing epoch monotonicity tests do not establish stale Evidence invalidation end to end.",
      "coverage_complete": false
    },
    {
      "id": "RT-07",
      "assertion": "IndexWatermark and DerivedIndexWatermark conversion",
      "criterion": "Exactly one explicit auditable conversion must preserve gaps, unknowns and stale states without manufacturing verified_generation or has_gap=false.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT07_WATERMARK_CONVERSION_PRESERVES_GAPS"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No dedicated conversion-entrypoint and unknown/gap preservation test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-08",
      "assertion": "memory_projection Stage transitions and Region ordering",
      "criterion": "Stage transitions must preserve multi-turn User/Assistant ordering, and a Region-local promotion or demotion must not reorder unrelated Regions.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT08_REGION_STAGE_ORDER_PRESERVED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No memory-context integration test proves Stage ordering and Region-local isolation.",
      "coverage_complete": false
    },
    {
      "id": "RT-09",
      "assertion": "ThinkingView, ViewId, ViewLifecycle and Host Thinking Read-Back",
      "criterion": "Host Thinking Read-Back must remain distinct from historical Assistant text, and digest invalidation must reject stale views.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT09_THINKING_READBACK_ISOLATED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No dedicated Host Thinking Read-Back and digest invalidation integration test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-10",
      "assertion": "High-Cache, Balanced and Low-Cache semantic equivalence",
      "criterion": "All three cache policies must preserve Authorization, Forget Visibility, Canonical Data, Conversation Ordering and Trust/Taint semantics.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT10_FIVE_SEMANTIC_INVARIANTS_EQUIVALENT"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No three-policy differential semantic-equivalence test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-11",
      "assertion": "ConversationTurn, ToolCall, ToolResult and High-Cache tail rotation",
      "criterion": "Tail rotation must preserve complete ConversationTurn units and cannot separate ToolCall from its corresponding ToolResult.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT11_COMPLETE_CONVERSATION_TURN_ROTATION"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No whole-ConversationTurn rotation test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-12",
      "assertion": "T1 online Forget fence, projection, index invalidation and cleanup enqueue",
      "criterion": "T1 must commit the authoritative fence, projection, index invalidation and cleanup enqueue without depending on VACUUM, WAL checkpoint or global connection closure.",
      "command": [
        "cargo",
        "test",
        "--offline",
        "--manifest-path",
        "crates/memory-storage-sqlite/Cargo.toml",
        "--test",
        "forget_t1_t2",
        "t1_fences_projects_and_enqueues_without_reclaiming",
        "--",
        "--exact",
        "--nocapture"
      ],
      "cwd": "repo_root",
      "required_paths": [
        "crates/memory-storage-sqlite/Cargo.toml",
        "crates/memory-storage-sqlite/tests/forget_t1_t2.rs"
      ],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "(?m)^test t1_fences_projects_and_enqueues_without_reclaiming \\.\\.\\. ok$"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "",
      "coverage_complete": true
    },
    {
      "id": "RT-13",
      "assertion": "T2 maintenance retry and long-running SQLite readers",
      "criterion": "Maintenance blocked by a long-running reader must exit or retry safely and complete after the reader releases its lock without corrupting authority state.",
      "command": [
        "cargo",
        "test",
        "--offline",
        "--manifest-path",
        "crates/memory-storage-sqlite/Cargo.toml",
        "--test",
        "rt_13_maintenance_reader_contention",
        "t2_retry_scheduler_completes_after_reader_releases_during_backoff",
        "--",
        "--exact",
        "--nocapture"
      ],
      "cwd": "repo_root",
      "required_paths": [
        "crates/memory-storage-sqlite/Cargo.toml",
        "crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs"
      ],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT13_MAINTENANCE_RETRY_AFTER_READER_RELEASE"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "",
      "coverage_complete": true
    },
    {
      "id": "RT-14",
      "assertion": "WAL, SHM, Journal, Backup and Snapshot purge evidence",
      "criterion": "Each physical database copy must expose an independently auditable purge result rather than inheriting success from the main database cleanup.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT14_PHYSICAL_PURGE_EVIDENCE_MATRIX_COMPLETE"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No dedicated independent WAL/SHM/Journal/Backup/Snapshot purge evidence matrix test is registered.",
      "coverage_complete": false
    },
    {
      "id": "RT-15",
      "assertion": "AuthenticatedTransportIdentity and TransportContext",
      "criterion": "BMCP dispatch must derive identity from verified TransportContext and must never accept params.principal_id as an authority override.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "Existing transport_auth inline tests are not a registered end-to-end params.principal_id dispatch test.",
      "coverage_complete": false
    },
    {
      "id": "RT-16",
      "assertion": "BMCP cross-tenant search/read authorization",
      "criterion": "An unauthorized principal must not retrieve another tenant's protected candidates or verified reads, and rejection must be fail-closed.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT16_CROSS_TENANT_SEARCH_READ_DENIED"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "No registered end-to-end cross-tenant search and read authorization test is available.",
      "coverage_complete": false
    },
    {
      "id": "RT-17",
      "assertion": "TaintSet, ContentTrust and ProvenanceRecord",
      "criterion": "Untrusted Taint must propagate irreversibly through Search, Read, Compression and Projection.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT17_UNTRUSTED_TAINT_IRREVERSIBLE"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "TaintSet, ContentTrust and untrusted_source symbols are absent from the inspected repository; required APIs must be implemented before testing.",
      "coverage_complete": false
    },
    {
      "id": "RT-18",
      "assertion": "BMCP catalog, schema, dispatch, authorization and output parity",
      "criterion": "All eight parity dimensions must be independently checked, and unknown tools must be rejected rather than dispatched.",
      "command": [],
      "cwd": "repo_root",
      "required_paths": [],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "RT18_EIGHT_PARITY_DIMENSIONS_PASS"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "Existing dispatch tests cover selected Phase-1 behavior and unknown-tool rejection but not the complete eight-dimensional parity contract.",
      "coverage_complete": false
    },
    {
      "id": "RT-19",
      "assertion": "memory-compiler Cargo dependency graph and default features",
      "criterion": "memory-compiler must not depend on rusqlite and its default feature set must not include sqlite.",
      "command": [
        "python",
        "-m",
        "pytest",
        "scripts/ci/test_rt_19_crate_layering.py",
        "-v"
      ],
      "cwd": "repo_root",
      "required_paths": [
        "scripts/ci/test_rt_19_crate_layering.py",
        "scripts/ci/rt19_pending_removal.json"
      ],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "(?m)^.*\\bpassed\\b.*$"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "",
      "coverage_complete": true
    },
    {
      "id": "RT-20",
      "assertion": "Fourteen crate dependency graph and brain-bench concurrent stress",
      "criterion": "The complete fourteen-crate plus brain-bench dependency graph must satisfy the frozen boundaries, and concurrent stress checks must also execute successfully.",
      "command": [
        "python",
        "-m",
        "pytest",
        "scripts/ci/test_rt_20_crate_graph.py",
        "-v"
      ],
      "cwd": "repo_root",
      "required_paths": [
        "scripts/ci/test_rt_20_crate_graph.py"
      ],
      "expected": {
        "exit_code": 0,
        "stdout_regex": "(?m)^.*\\bpassed\\b.*$"
      },
      "on_missing_path": "UNVERIFIED",
      "unverified_reason": "The existing test covers dependency graph constraints only; concurrent stress coverage is absent.",
      "coverage_complete": false
    }
  ]
}
```

## B. architecture-freeze-v3-contract.md §4 (verbatim)
# §4 红队验收门禁（`RT-01`–`RT-20`）

以下 20 项为独立验收门禁。每项均须以实际实现及可核验证据验证。

**当前所有门禁状态均为 `Pending`。**

| Gate | Requirement Summary | Primary Issues | Status |
|---|---|---|---|
| `RT-01` | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof | `#2180`, `#2181`, `#2182` | Pending |
| `RT-02` | FTS writes gated by current D Authority; no local projection self-decision | `#2181`, `#2182` | Pending |
| `RT-03` | Concurrent Forget/Read/Index fails closed with zero split-brain | `#2181`, `#2182`, `#2185` | Pending |
| `RT-04` | Evidence structs reject `serde` deserialization & unchecked construction | `#2181` | Pending |
| `RT-05` | Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected | `#2181`, `#2185` | Pending |
| `RT-06` | PermissionEpoch advance invalidates stale Evidence | `#2181`, `#2185` | Pending |
| `RT-07` | `IndexWatermark -> DerivedIndexWatermark` single auditable conversion preserving gaps/unknowns | `#2181` | Pending |
| `RT-08` | Multi-turn User/Assistant history ordering intact across Region Stage changes | `#2183`, `#2184` | Pending |
| `RT-09` | Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound | `#2183` | Pending |
| `RT-10` | `High-Cache` / `Balanced` / `Low-Cache` satisfy 5 semantic-equivalence invariants | `#2183`, `#2184` | Pending |
| `RT-11` | `High-Cache` tail rotation rotates whole `ConversationTurn`s preserving `ToolCall`/`ToolResult` | `#2183`, `#2184` | Pending |
| `RT-12` | T1 online Forget completes without waiting for `VACUUM` or global connection close | `#2182`, `#2184` | Pending |
| `RT-13` | T2 maintenance retries cleanly when blocked by long-running readers | `#2182` | Pending |
| `RT-14` | WAL / SHM / Journal / Backup purge state independently auditable | `#2182` | Pending |
| `RT-15` | BMCP rejects/ignores untrusted `params.principal_id`; uses `TransportContext` identity | `#2186` | Pending |
| `RT-16` | Unauthorized principal blocked from cross-tenant search/read (fail-closed) | `#2186` | Pending |
| `RT-17` | `Untrusted` Taint persists across Search, Read, Compression, Projection | `#2184`, `#2186` | Pending |
| `RT-18` | BMCP `Schema<->Dispatch<->Authz`, `OutputSchema<->Return`, and unknown-tool deny CI parity | `#2186` | Pending |
| `RT-19` | `memory-compiler` removes `rusqlite` & `default = ["sqlite"]` | `#2180` | Pending |
| `RT-20` | Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI | `#2180`, `#2184`, `#2186` | Pending |

---


## C. Appendix A (BR-01..BR-07) condensed
## A.1 `BR-01` — Single SQLite Unit of Work / Split-Brain Authority
**问题范围：**
SQLite 写入协调及 D Fence 权威必须避免物理文件、连接、事务和逻辑权威之间的分裂。
**冻结约束：**
- 区分 `Same physical file`、`Same Connection`、`Same Transaction` 和 `Same logical authority`。
- 使用单一 `SqliteUnitOfWork`。
- 单一协调器开启 `BEGIN IMMEDIATE`，产生 `&mut ActiveWriteTx`。
- D Fence 更新、Storage Fence Projection 同步、Canonical mutation 和 Index invalidation 必须在同一事务中完成。

## A.2 `BR-02` — Anti-Forgery Evidence
**问题范围：**
跨模块 Evidence 必须防止通过反序列化、unchecked construction 或不受约束的转换伪造可信授权状态。
**冻结约束：**
- `AuthorizationEvidence`、`ForgetFenceEvidence`、`CommitEvidence` 使用 private fields。
- 禁止 `#[derive(Deserialize)]`。
- 默认禁止 `Serialize`。
- 禁止 `new_unchecked()`。

### A.2.1 `BR-02b` — Watermark Convergence
**问题范围：**
持久化 Index Watermark 与经过验证的运行时 Derived Index Watermark 必须保持不同语义，不得通过默认值或隐式转换制造验证状态。
**冻结约束：**
- `memory-storage::IndexWatermark` 表示 persisted state。
- `memory-runtime::DerivedIndexWatermark` 表示 verified runtime state。
- 两者通过一个明确、可审计的纯转换函数关联。
- 不得伪造 `verified_generation`。

## A.3 `BR-03` — Two-Layer Prompt / Wire Contract
**问题范围：**
Brain Semantic Regions 与 Provider Wire Adapter 必须分层，避免语义结构、消息角色、Tool pairing 和缓存元数据在映射过程中丢失或混淆。
**冻结约束：**
- 固定十个 Brain Semantic Regions。
- Provider Wire Adapter 必须保留合法的 User/Assistant 角色交替。
- 保持完整 `ToolCall`/`ToolResult` pairing。
- Host State Read-Back 必须保持 turn-bound，并区分 `Visible`、`Redacted`、`Hidden`。

## A.4 `BR-04` — Two-Stage Forget
**问题范围：**
在线 Forget 生效与 SQLite 物理清理必须分离，避免慢速维护操作阻塞在线安全保证。
**冻结约束：**
- T1 在线原子抑制和失效。
- T2 独立异步物理清理。
- T1 不等待 `VACUUM`、WAL checkpoint `TRUNCATE` 或 global connection close。
- T2 采用 durable worker。

## A.5 `BR-05` — Zero-Trust Caller Authentication
**问题范围：**
BMCP 调用方身份必须来自可信传输上下文，而不是客户端可控的 JSON-RPC 参数。
**冻结约束：**
- `CallerAuthenticator` 从可信 `TransportContext` 派生 `AuthenticatedCaller`。
- `AuthenticatedCaller` 使用 private fields。
- 可信身份来源为 HTTP、mTLS 或 controlled stdio process identity。
- `params.principal_id` 和 client namespace fields 均为不可信输入。

### A.5.1 `BR-05b` — Verified Read Does Not Establish Content Trust
**问题范围：**
授权读取成功不代表内容本身可信。Provenance、ContentTrust 和 Taint 必须持续保留。
**冻结约束：**
`memory.search_candidates` 和 `memory.read_verified` 必须附带：
- `ProvenanceRecord`
- `ContentTrust`
- `TaintSet`

## A.6 `BR-06` — 原始诊断内容待原文核验
V3 来源明确记录独立红队提出了 `BR-01`–`BR-07` 共七项 Blocking Findings，并记录最终收敛已采用全部七项。
但本次提供的 V3 来源正文没有独立列出 `BR-06` 的原始诊断标题、问题描述及对应冻结条款。
因此：
- 保留 `BR-06` 编号。
- 不虚构原始发现内容。
- 不将其他 BR 的内容重新分配给 `BR-06`。
- `BR-06` 的独立原文及具体映射须以原始红队报告核验。

## A.7 `BR-07` — Seven Orthogonal Capability Ports
**问题范围：**
`memory-event-store` 的职责必须拆分为七个正交能力 Ports，避免宽泛接口将不同权威和决策职责混合。
**冻结约束：**
以下七个 Ports 必须独立存在：
1. `EventAcceptancePort`
2. `DAuthorityPort`
3. `CanonicalCommitPort`

## D. Appendix B (NT-01..NT-10) condensed
## B.1 `NT-01` — Cursor/Epoch Domain Non-Interchangeability
以下 cursor/epoch domains 必须严格不可互换、不可比较：
- `PermissionEpoch`
- `ForgetFenceCursor`
- `CanonicalCommitCursor`
- `LifecycleEventCursor`
不得使用 max/default/alias 合成不同 domain。
Index `generation` 不得替代 `CanonicalCommitCursor`。

## B.2 `NT-02` — Projection Stage Inversion Correction
Canonical Stage 顺序固定为：
`Stage0Full` → `Stage1Compressed` → `Stage2Pointer` → `Stage3Offloaded`。
要求：
- 修复 enum docs。
- 修复 `promote()`。
- 修复 `demote()`。
- 修复 `classify()`。

## B.3 `NT-03` — CacheBreakpoint Structural Metadata
`CacheBreakpoint` 必须作为结构化 metadata 存在。
必须包含：
- `provider`
- `model`
- `prefix_digest`
- `schema_digest`
- `cache_policy`

## B.4 `NT-04` — Minimal ThinkingView Extension
保留：
- `RecoverableRef`
- `ThinkingWindow`
- `RetentionPolicy`
增加：
- `ViewId`
- `ViewRef`

## B.5 `NT-05` — Bounded Lexical Fallback
Lexical Fallback 必须限制：
- max scan bytes
- max versions
- max tokens
- max candidates
- timeout
所有具体限制为 `[待实测校准]`。

## B.6 `NT-06` — Single SQLite Write Coordinator
必须采用统一的 SQLite 写事务协调机制：
- 一个 coordinator 创建 `SqliteUnitOfWork`。
- 开启单一 `BEGIN IMMEDIATE`。
- 生成 `&mut ActiveWriteTx`。
- 所有相关 adapters 在同一事务中完成写操作。
禁止：
- Nested transactions。

## B.7 `NT-07` — Single-Source Tool Catalog
使用单一 `tool_catalog.rs`。
`ToolDescriptor` 必须包含：
- `ToolIdentity`
- `InputSchema`
- `OutputSchema`
- `RequiredCapability`
- `RequiredPrincipalClass`

## B.8 `NT-08` — Declarative Tool Parity CI
Parity CI 必须检查：
1. `Schema<->Dispatch`
2. `Catalog<->Authz`
3. `OutputSchema<->ActualReturn`
4. `InputParity`
5. `PhaseParity`
6. `IdentityParity`

## B.9 `NT-09` — Cache Policy Semantic Equivalence
以下 Cache Policies 必须满足五项语义等价：
- `High-Cache`
- `Balanced`
- `Low-Cache`
五项不变量：
1. Authorization。
2. Forget Visibility。

## B.10 `NT-10` — Mandatory Concurrent Stress Calibration
`benchmarks/brain-bench` 必须纳入以下并发及压力场景：
1. Concurrent Forget+Read/Index。
2. Multi-tenant scan。
3. Oversized scope。
4. Long-reader WAL growth。
5. T1/T2 latency。
6. Crash recovery。

## E. RT test inventory (machine-extracted: test fn names + assertion macro kinds + inline comments)

### RT-01
- FILE crates/memory-storage-sqlite/tests/uow_atomicity.rs (593 lines)
  header: ! `RT-01` / `RT-02` evidence: FTS writes run inside the caller's single | ! `ActiveWriteTx` and are gated by `DAuthorityPort`, not by the local Storage | ! Fence projection.
  - uow_atomicity_rolls_back_fence_and_index_together // Inject a failure after both the authoritative fence and a different // memory's FTS document have been written in the same transaction. // Transaction-local visibility and drop rollback are asserted inside // the crate (`uow.rs` unit test); the rollback itself is verified // through an independent connection below. // Deliberately do not commit: dropping the active UoW must roll back // both the fence and the successful FTS write. // Commit control: the same fence and FTS writes must persist when the // caller commits the shared transaction.
  - uow_fts_write_path_requires_active_write_tx /// Drops any produced guard so the connection borrow ends before the test /// inspects the connection again; only the error kind is observed. /// A writer initially encounters SQLITE_BUSY. The lock holder releases /// its transaction while the writer is waiting between attempts.
  - uow_begin_retries_and_succeeds_after_lock_release // The writer's first attempt uses a 1ms busy timeout and then // waits for its configured 100ms retry backoff. // Verify that begin restores the caller's original timeout. /// A continuously held write lock exhausts the configured retry budget. /// The same connection must remain usable after the lock is released.
  - uow_begin_returns_lock_busy_after_retry_exhaustion // A failed begin must not poison the connection. /// SQLITE_ERROR caused by an already-open transaction is not a lock /// contention error and must fail immediately without retrying.
  - uow_begin_does_not_retry_non_busy_sqlite_errors // The failed nested BEGIN must not poison the connection.
  - rt02_stale_when_cursor_advances_without_generation_change
    asserts: {'expect(': 17, 'assert_eq!': 5, 'panic!': 1}
- FILE crates/memory-storage-sqlite/tests/rt_01_single_uow.rs (730 lines)
  header: ! RT-01 (`#2180`, `#2181`, `#2182`): D Fence + Storage Projection + the seven | ! Ports inside one unit of work. | ! | ! The gate's own statement of the contract: | ! | ! > One coordinator creates `SqliteUnitOfWork` and opens a single | ! > `BEGIN IMMEDIATE` producing `&mut ActiveWriteTx`; adapters 
  - five_steps_land_in_one_commit_cursor // 1. Validate: the target exists and the scope is allowed. // 2. Write/Advance D Fence: mint the D commit cursor, then record the //    fence against it. The caller supplies no numbers. // 3. Sync Storage Fence Projection: project exactly what D returned. // 4. Apply the fenced Canonical mutation. // 5. Record Index invalidation on the same transaction. // 6. The single COMMIT. // All four states are now visible on an independent connection, and all // four agree on one commit cursor. // The fence is the only authority record: nothing was written to the // retired legacy projection table. /// (b) A second `SqliteUnitOfWork::begin` while the first is open returns an /// explicit lock error. It never blocks and never reuses the open transaction.
  - second_begin_inside_the_uow_returns_explicit_error /// (c) A failure at step 5 rolls every table back to its pre-transaction /// contents. The D cursor that step 2 minted is gone too: this is a rollback, /// not "the write never ran".
  - failure_at_index_invalidation_rolls_every_table_back // Step 5 is rejected by the index's own validation: no partition. // No commit: dropping the guard rolls back. /// (d) While the unit of work is open, an independent connection cannot write: /// SQLite refuses it as busy. There is no second writing connection.
  - independent_connection_write_probe_is_rejected_as_busy // Nothing leaked: the row is still the pre-transaction value. /// (e) Positive half of the compile-time assertion: every port write is /// implemented for the unit-of-work handle, and the bound admits no other /// write type. The negative half lives in the `compile_fail` doctests named in /// this module's header.
  - port_writes_are_gated_on_the_uow_handle /// GID writes are real (not `Unsupported`) and they land on the caller's /// transaction, which the port type is the only way to reach.
  - gid_decisions_land_on_the_callers_transaction /// (f) The one-attempt arm of the retry loop. With `max_attempts: 1` the /// coordinator reports the first `SQLITE_BUSY` as `WriteLockBusy` without /// sleeping for a backoff and without spending a second attempt. /// This is the policy `SqliteUnitOfWork::begin` derives from the connection's /// own busy timeout (`config_from_connection`), so the arm is reachable in /// production and not only through an explicit config.
  - single_attempt_config_reports_busy_without_a_second_attempt // Hold the writer slot the contender will contend for. // The `Err` payload is Copy, so the match above only read `result`; drop it // to release its mutable borrow of `contender` before inspecting it. // The one attempt really waited out its busy timeout... // ...and nothing else: a second attempt would cost another full attempt // plus the backoff, i.e. at least per_attempt + backoff more. // The failed acquisition leaves the contender in autocommit with its // caller-configured timeout restored, not the per-attempt one. /// The `attempts` field in `WriteLockBusy` is the number of attempts actually /// spent, so an `attempts == 1` under contention means no retry was performed. /// Pinning both ends of the same code path (1 and 3) keeps that reading honest: /// the field tracks the configured maximum instead of being constant.
  - retry_attempt_count_equals_configured_max_attempts
    asserts: {'expect(': 2, 'assert_eq!': 1, 'panic!': 2}
- FILE crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs (248 lines)
  header: ! RT-01 event acceptance and compile outbox integration tests. | ! | ! Both adapters must use the same ActiveWriteTx supplied by | ! memory-storage-sqlite. Neither adapter may open its own connection, | ! start a nested transaction, or commit independently.
  - event_acceptance_and_compile_outbox_share_one_transaction
  - identical_acceptance_and_outbox_replay_preserve_original_rows
  - missing_accepted_event_cannot_create_compile_outbox
  - acceptance_and_outbox_roll_back_together
  - active_write_tx_rejects_nested_transaction_control
    asserts: {'expect(': 4, 'assert!': 3, 'is_err(': 3}

### RT-02
- FILE crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs (103 lines)
  header: ! `RT-01` / `RT-02` evidence: FTS writes run inside the caller's single | ! `ActiveWriteTx` and are gated by `DAuthorityPort`, not by the local Storage | ! Fence projection.
  - rt02_d_fence_advanced_in_same_tx_fails_closed // 1. Advance D Authority inside this very transaction. // 2. The FTS write must observe the advanced fence and fail closed. // 3. The active transaction exposes no connection or nested-transaction // entry point to external crates; that boundary is a compile-time // visibility guarantee covered by the `ActiveWriteTx` compile-fail doctest. // 4. After commit the fence is authoritative for reads as well.
    asserts: {'expect(': 5, 'assert_eq!': 1, 'panic!': 1, 'assert!': 1}
- FILE crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs (205 lines)
  header: ! `RT-02` evidence: FTS writes are gated by D Authority, and a raw write that | ! bypasses `upsert_fts5_entry_in_tx` cannot manufacture canonical authority. | ! | ! Recorded limitation (not a claim of PASS-shape behaviour): `search_fts5` | ! joins `memories` and applies fence / lifecycle / scope fil
  - rt02_gated_write_succeeds_and_is_searchable
  - rt02_raw_fts_insert_bypass_is_visible_without_authority_gate // Deliberately bypass the D Authority write API: raw SQL only. // A raw FTS write must not manufacture canonical authority. // Drop the raw connection before using the storage read APIs. // Recorded current behaviour: the read path has no canonical-version // existence check, so an unfenced raw projection is searchable. // The canonical store is unaffected by the raw projection write.
    asserts: {'expect(': 13, 'assert_eq!': 7}
- FILE crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs (456 lines)
  header: ! RT-02 — `FTS/production read path gated by D authority`. | ! | ! What this file pins today, against the implementation as it stands on | ! `origin/main`: | ! | ! * The production FTS read path (`search_fts5` / `retrieve(Fts5)`) and every | !   storage read path (`read_memory`, `read_current`, `rea
  - unfenced_target_is_visible_on_every_production_read_path
  - d_authority_fence_row_alone_hides_the_read_path // The gate is the D fence, not a rewrite: lifecycle and index are untouched. // The write path asks the D authority too.
  - version_fence_row_hides_only_the_fenced_version
  - production_fence_writer_retires_the_target_in_the_same_transaction // The production entry point is a full forget, not a bare fence row.
  - legacy_projection_row_alone_never_answers_the_d_authority_question // Write path: D-only verdict, so the local projection cannot veto a write. // Read path: deny-only union, strictly more restrictive than D alone.
    asserts: {'expect(': 1, 'assert!': 3, 'assert_eq!': 2}

### RT-03
- FILE crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs (452 lines)
  header: ! RT-03 — `Concurrent Forget/Read/Index rebuild`. | ! | ! Real threads, real connections, one database file: | ! | ! * A forget (T1) racing a reader must never expose the target once T1 has | !   returned. Reads either see the pre-forget value or are denied; a | !   half-forgotten value (visible row
  - concurrent_reader_never_observes_the_target_after_t1_returns // Let the reader warm up so the race is observed, not merely spawned. // Keep the reader racing for a few more reads after the commit.
  - index_rebuild_racing_a_forget_never_resurrects_the_target // A bounded lock loss is a determinate rejection, not a split brain. // Retry once the rebuild thread is gone: the forget must still land. // Final state must be fully forgotten, however the race interleaved.
  - write_lock_wait_is_bounded_and_reported_without_partial_state // A rejected T1 must leave nothing behind. // With the lock free the same call lands immediately.
    asserts: {'expect(': 7, 'panic!': 1, 'assert_eq!': 4, 'assert!': 5}

### RT-04
- FILE crates/bmcp-server/tests/rt_04_evidence_construction.rs (564 lines)
  header: ! RT-04: evidence construction cannot be forged. | ! | ! Why runtime rejection plus real-compilation probes, not doctests: the gate | ! lives outside `memory-runtime`, so the `compile_fail` doctests on | ! `ForgetFenceEvidence` / `CommitEvidence` never run under `cargo test -p | ! bmcp-protocol`. Th
  - harness_runs_rustc_and_rejects_a_broken_snippet
  - struct_literals_cannot_construct_either_evidence_type
  - untrusted_json_cannot_deserialize_evidence // `Deserialize` is deliberately absent: deriving it would let any // `serde_json::from_str` reproduce a structurally valid evidence value. // Harness control: the same call shape compiles for a Deserialize type.
  - no_unchecked_or_numeric_evidence_constructors_exist // The minting entrances themselves stay reachable through the test-fixture // feature; otherwise every probe below would be vacuous.
  - the_two_same_named_forget_fence_evidence_types_cannot_impersonate // `memory-runtime::ForgetFenceEvidence` is a private-field authorization // witness; `memory-storage-sqlite::ForgetFenceEvidence` is a public // D-minted number triple. Assigning one where the other is expected must // never compile, in either direction. // Control: each type is nameable and its own accessors compile.
  - authorization_evidence_cannot_be_forged_outside_its_issuer
  - all_authority_evidence_types_reject_serde_round_trips // --------------------------------------------------------------------------- // Tampering with any minted dimension is rejected by the verification gate. // ---------------------------------------------------------------------------
  - an_untampered_triple_is_accepted // Positive control: the negative cases below must not pass because // verification rejects everything.
  - a_tampered_epoch_is_rejected_as_expired // A same-height but different epoch is a mismatch, not an expiry; the two // error codes must stay distinguishable.
  - tampered_identity_dimensions_are_rejected_individually // Operation tamper: the fence must flip with the commit, otherwise the // operation check and the fence-operation check disagree.
  - tampered_cursor_and_canonical_commit_are_rejected // Fence cursor ahead of the canonical commit: the commit cannot be older // than the fence it claims to observe. // A zero canonical cursor can never be minted in the first place. // An empty idempotency key (the receipt digest dimension) is refused. // Empty scope set is refused rather than minted as "unscoped".
  - tampered_fence_state_is_rejected
    asserts: {'expect(': 1, 'assert_eq!': 2}

### RT-05
- FILE crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs (274 lines)
  header: ! RT-05 (type-identity half): the four L0 cursor/epoch domains are pairwise | ! incomparable, unaddable and unconvertible, and none of them is `Default`. | ! | ! The negative cases are real compilations: each snippet is handed to `rustc` | ! against the just-built `memory_domain` rlib, and the test 
  - harness_rejects_a_broken_snippet_and_accepts_a_valid_one // Guards the harness itself: a green suite must not mean "rustc never ran".
  - four_domains_are_pairwise_incomparable_unaddable_and_unconvertible
  - same_domain_operations_remain_available
  - no_cursor_or_epoch_is_default_constructible
  - no_cross_domain_max_or_min_synthesis
  - index_generation_is_not_a_canonical_commit_cursor
- FILE crates/memory-runtime/tests/rt_05_replay_rejection.rs (132 lines)
  header: ! RT-05 (replay half): evidence issued for one principal / tenant / scope can | ! never be replayed against another, and a cursor hit never short-circuits the | ! identity checks.
  - a_consistent_triple_is_accepted
  - tenant_a_evidence_cannot_read_tenant_b_candidates
  - principal_replay_is_rejected
  - scope_replay_is_rejected
  - matching_fence_and_commit_cursors_do_not_short_circuit_the_scope_check // Identical epoch, fence cursor and canonical commit cursor: only the scope // differs. A "cursor hit means allow" shortcut would accept this.
    asserts: {'assert_eq!': 1}

### RT-06
- FILE crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs (261 lines)
  - permission_epoch_is_persisted_across_storage_reopen
  - stale_authorization_evidence_is_rejected_after_persisted_epoch_advance
  - concurrent_epoch_advance_and_evidence_check_fail_closed_after_advance
  - concurrent_advances_are_monotonic_and_grants_follow_the_epoch
    asserts: {'expect(': 5, 'assert_eq!': 3}

### RT-07
- FILE crates/memory-runtime/tests/rt_07_watermark_conversion.rs (234 lines)
  header: ! RT-07: persisted watermarks are converted only through verified authority.
  - conversion_is_deterministic_and_uses_authoritative_metadata
  - a_reported_gap_is_preserved_and_has_no_verified_generation
  - an_unreported_fence_leaves_gap_and_generation_unknown
  - an_imbalanced_partition_is_not_silently_max_merged
  - persisted_commit_ahead_of_verified_commit_is_rejected
  - unregistered_partition_is_rejected
  - duplicate_partition_ids_are_rejected_as_a_batch
  - exactly_one_audited_conversion_exists_in_the_workspace
    asserts: {'expect(': 5, 'assert_eq!': 1}

### RT-08
- FILE crates/memory-context/tests/rt_08_history_ordering.rs (120 lines)
  - rt_08_history_ordering_survives_region_stage_transitions // Promotion: Stage2 -> Stage1. // Demotion: Stage1 -> Stage2. // Entity/symbol jump promotes only the target region. // Global stage reflects the most offloaded remaining region. // All User/Assistant turns retain their original ordering.
    asserts: {'assert_eq!': 16, 'panic!': 1, 'assert!': 1}

### RT-09
- FILE crates/memory-context/tests/rt_09_thinking_readback_isolation.rs (385 lines)
  - rt09_thinking_window_is_isolated_from_context_selection
  - rt09_window_digest_changes_for_every_semantic_mutation
  - rt09_unrecoverable_references_fail_closed_on_new_and_deserialize
  - rt09_a_readback_isolated_and_digest_only_rejected
  - rt09_b_redacted_and_hidden_never_expose_body
  - rt09_c_epoch_forget_digest_and_idempotence
  - rt09_d_lifecycle_precedes_digest_validation
  - rt09_e_all_twelve_lifecycle_and_body_state_combinations
    asserts: {'assert_eq!': 2}

### RT-10
- FILE crates/memory-context/tests/rt_10_cache_policy_equivalence.rs (237 lines)
  - layouts_differ_without_changing_selection_semantics
  - lifecycle_forget_suppression_is_policy_independent
  - authorization_scope_is_enforced_under_every_policy
  - provenance_and_digest_integrity_are_policy_independent
  - ordering_truncation_and_suppression_are_deterministic
    asserts: {'assert_eq!': 2, 'assert!': 2, 'is_err(': 1}

### RT-11
- FILE crates/memory-context/tests/rt_11_conversation_turn_rotation.rs (245 lines)
  - max_turns_one_drops_oldest_two_complete_turns_and_keeps_newest
  - max_turns_zero_drops_every_complete_turn
  - max_turns_equal_to_length_keeps_every_turn
  - max_turns_greater_than_length_keeps_every_turn
  - max_turns_one_retains_turn_two_from_a_two_turn_input
    asserts: {'assert_eq!': 3}

### RT-12
- FILE crates/memory-storage-sqlite/tests/rt_12_online_forget.rs (461 lines)
  header: ! RT-12 — `Online Forget`. | ! | ! The chain under test is the production one: | ! `forget_t1` → D fence forward (`authoritative_canonical_fences` + | ! `canonical_authority_watermarks`) → index invalidation | ! (`fts5_documents`) → payload tombstone → durable `forget_cleanup_tasks` | ! enqueue, all
  - t1_moves_every_observable_state_in_one_commit // Pre-state: visible, indexed, unfenced, no cleanup debt. // D fence forward. // Projection + payload: lifecycle flips, claims are stripped. // Index invalidation + durable cleanup debt. // The retired projection gains no row. // Visibility is gone on every read path, in the same breath.
  - t1_is_online_while_an_old_reader_snapshot_is_open // A reader that started before the forget keeps its snapshot open. // The old snapshot still sees the pre-forget world: no global lock-out. // A fresh connection sees the committed forget, and nothing was reclaimed.
  - t2_finalizes_the_debt_and_zeroes_the_canary
  - t1_is_idempotent_on_the_d_path_and_keeps_the_projection_empty
  - a_rejected_t1_leaves_no_trace
    asserts: {'assert_eq!': 5, 'assert!': 1}
- FILE crates/memory-storage-sqlite/tests/forget_t1_t2.rs (731 lines)
  - t1_fences_projects_and_enqueues_without_reclaiming // T1 is a visibility change, not a reclaim: the bytes are still there. // ... and the cleanup debt is durable. // Projection: the memory reads as gone.
  - t1_median_latency_is_millisecond_scale // ponytail: 50 ms is a generous Windows-CI ceiling. Tighten once the // pipeline reports real numbers.
  - t2_reclaims_canary_across_db_wal_and_shm
  - t2_without_t1_is_rejected /// Direct-SQL probe helpers: the acceptance evidence must never go through the /// public read gate, which could hide a surviving plaintext copy. /// Every assertion in the T1 acceptance list, read straight out of SQLite.
  - t1_commit_leaves_no_direct_sql_copy_of_the_payload // Seed must be observable, else a zero below proves nothing. // Materialise the vector index table so T1's invalidation is observable // rather than skipped as "table absent". /// A fence written without a purge (older build, or an operator-applied fence) /// must not be allowed to short-circuit the artifact purge forever.
  - t1_idempotent_reentry_finishes_an_unpurged_fence /// `canary_hits > 0` is a failed T2: the task must stay pending.
  - t2_keeps_the_task_pending_when_the_canary_survives // A second memory keeps the same bytes alive, which is what a canary hit // looks like from the file-level probe. /// RT-13: a long reader blocks the truncate; T2 must fail, stay pending, and /// succeed on a clean retry once the reader is gone.
  - t2_fails_while_a_long_reader_blocks_truncate_and_completes_after_release // A second T2 on a finished task is a no-op, not a failure.
  - default_retrieval_is_the_bounded_fail_closed_lexical_fallback // Fail-closed: an invalid scope set yields nothing rather than everything.
  - t1_without_d_authority_singleton_fails_closed_and_writes_nothing // Establish a nonzero legacy sequence belonging to another target. // Remove the D cursor singleton: no D authority to record against. // No D authority singleton must mean no forget operation, even though a // legacy fence sequence is available: storage reads neither source. // The failed transaction must not create either fence row.
  - t1_uses_d_authority_values_not_legacy_max_plus_one // Establish a legacy maximum of 7 and independent D authority values. // The D-issued generation is 501 and the cursor comes from // `canonical_commit_authority`, not from the legacy sequence. // Inspect the actual persisted authoritative values.
    asserts: {'expect(': 10, 'assert_eq!': 4, 'assert!': 1, 'assert_ne!': 1}

### RT-13
- FILE crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs (480 lines)
  header: ! RT-13: a blocked T2 maintenance checkpoint must be reportable, not silent. | ! | ! `PRAGMA wal_checkpoint(TRUNCATE)` reports contention as a status tuple | ! `(busy, log, checkpointed)`; it does not raise an SQL error. A long-lived | ! reader holding a WAL snapshot therefore turns a failed WAL tru
  - t2_checkpoint_blocked_by_long_reader_reports_busy
  - t2_checkpoint_success_reports_truncated_wal
  - t2_checkpoint_succeeds_after_reader_releases
  - t2_retry_scheduler_alerts_and_returns_pending_when_reader_remains
  - t2_retry_scheduler_completes_after_reader_releases_during_backoff
  - t2_pending_cleanup_resumes_after_database_reopen
    asserts: {'expect(': 8, 'assert!': 4, 'matches!(': 1, 'assert_eq!': 3}

### RT-14
- FILE crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs (309 lines)
  header: ! RT-14: WAL / SHM / Journal / Backup purge state is independently auditable. | ! | ! One audit row per physical artifact, never a single opaque "purged" flag. | ! The restore gate is the only path that rewrites the live database, and it | ! must leave every companion artifact in a state the operato
  - rt_14_each_purge_artifact_is_audited_separately // 1. A production store builds the real schema and WAL journal. // 2. Snapshot the database file. The backup is a byte copy, not a second //    authority: it keeps the pre-purge rows on purpose. // 3. Purge through the only authorised path: a D-issued restore gate. // 4. Audit every companion artifact BEFORE any new connection can //    recreate WAL/SHM state. Each row is asserted on its own. // 5. The backup artifact is audited on its own: untouched bytes, and the //    purged rows are still inside it. A backup is evidence of what was //    restored from, never proof that the live database is purged. // 6. The live database artifact is audited on its own. // 7. WAL/SHM that exist from here on are live connection state, not //    leftover purge state: a live writer recreates them, and a clean //    close checkpoints them away again. // 8. The snapshot cannot be re-applied without D authority. // 9. The purged-and-reopened database kept its write path (the append in //    step 7 succeeded) and no artifact silently reverted to pre-purge state.
    asserts: {'expect(': 8, 'assert_eq!': 12, 'assert!': 8, 'matches!(': 1}

### RT-15
- FILE crates/bmcp-server/tests/rt_15_transport_identity.rs (172 lines)
  header: [derive(Default)]
  - rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params // Deliberately supply attacker-controlled identity fields in params. // The server must ignore them and construct the port request from the // authenticated out-of-band transport identity.
  - rt_15_invalid_transport_credential_never_reaches_memory_port
    asserts: {'panic!': 1, 'expect(': 4, 'assert_eq!': 2, 'assert!': 1}

### RT-16
- FILE crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs (808 lines)
  - rt_16_cross_tenant_spoofing_never_reaches_port
  - rt_16_argument_tenant_and_principal_spoofing_is_rejected
  - rt_16_missing_or_invalid_credentials_fail_closed
  - rt_16_missing_scope_or_capability_fails_closed // --------------------------------------------------------------------------- // RT-16 content-leak cases (fault injection). // The cases above prove that spoofed transport parameters never reach the // adapter. The cases below inject the complementary defect: the adapter itself // answers a tenant-a request with a resource owned by tenant-b. The server must // refuse before any candidate or content leaves it. // --------------------------------------------------------------------------- /// Answers every request with a resource whose authoritative owner is fixed at /// construction time, regardless of the requesting tenant.
  - rt_16_cross_tenant_resource_is_rejected_without_disclosure // The adapter deliberately returns resources owned by tenant-b even // though the request is bound to tenant-a.
  - rt_16_same_tenant_resource_is_returned_with_exact_facts // Ownership metadata stays internal: the tool output shape is unchanged.
  - rt_16_missing_tenant_is_rejected_at_the_transport_boundary // `from_verified_claims` rejects an empty tenant before dispatch, so this // covers the transport authentication entry only. It does not exercise a // caller that reaches dispatch with an empty tenant field.
  - rt_16_sqlite_search_and_read_are_isolated_by_authenticated_tenant
    asserts: {'expect(': 12, 'assert_eq!': 20, 'assert!': 8}

### RT-17
- FILE crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs (696 lines)
  header: [test]
  - rt17_protocol_envelope_preserves_direct_untrusted_taint
  - rt17_protocol_envelope_preserves_derived_taint
  - rt17_protocol_envelope_preserves_both_taint_bits
  - rt17_protocol_envelope_does_not_accept_duplicate_taint_keys
  - rt17_protocol_envelope_rejects_trailing_data_after_taint_payload // --------------------------------------------------------------------------- // Propagation paths: Search / Read / Compression / Projection // The envelope tests above prove the wire format keeps a taint object intact. // The tests below drive one taint payload through each path and assert the // output still carries it. Compression and projection outputs are derived by // `TaintSet::derived_from`, which is the only taint algebra available to those // producers; the assertion is on that algebra plus its wire round-trip. // ---------------------------------------------------------------------------
  - rt17_search_path_keeps_each_candidates_taint
  - rt17_read_path_keeps_content_taint_and_content
  - rt17_compression_path_derivation_retains_taint // A compressor derives its output from its inputs. A single untrusted // input must yield BOTH bits: direct origin plus derivation.
  - rt17_projection_path_derivation_retains_taint // A projection over one tainted parent and one clean parent is tainted; // merging clean input must not dilute it.
  - rt17_empty_taint_is_never_inflated
  - rt17_partial_taint_object_is_rejected_not_defaulted_clean // A taint object that omits a bit must fail to deserialize. If serde // defaulted the missing field, a producer could silently drop taint.
  - rt17_merge_is_monotonic_and_never_clears
  - rt17_tainted_input_is_refused_at_the_trust_boundary /// Seeds one tenant version, optionally with a trust declaration.
  - search_and_read_return_the_declared_taint_not_a_constant
  - undeclared_rows_stay_conservative_in_the_adapter
  - clean_content_entering_context_stays_clean_across_projection
  - untrusted_content_stays_tainted_across_search_read_compression_projection
    asserts: {'expect(': 5, 'assert!': 5, 'assert_eq!': 1}

### RT-18
- FILE crates/bmcp-server/tests/rt_18_catalog_parity.rs (482 lines)
  header: ! RT-18: BMCP `Schema <-> Dispatch <-> Authz`, `OutputSchema <-> Return`, | ! and unknown-tool rejection stay in parity with the published catalog. | ! | ! The catalog pin below is deliberately external to `tool_catalog.rs`: it is | ! the contract the transport boundary publishes to clients. If a to
  - rt_18_published_catalog_matches_the_pinned_contract
  - rt_18_schema_dispatch_parity_rejects_arguments_the_schema_forbids // Every published tool declares `additionalProperties: false`, so the // dispatcher must reject an unexpected member before reaching a handler. // Start from a schema-valid object so the only violation is the // unexpected member; a missing required member would mask it. // Explicit regression coverage: an empty nested object must remain intact // when the unexpected member is inserted into the outer argument object. // Missing required members fail closed with the member named. // A schema-valid argument reaches the handler instead of being rejected.
  - rt_18_authz_parity_gates_every_identity_tool_fail_closed // No transport identity at all. // Identity without the pinned scope. // Identity without the pinned capability. // Identity with the wrong principal class. // The identity-free tool stays callable without a transport identity.
  - rt_18_unknown_and_phase2_tools_are_rejected_not_silently_dispatched
  - rt_18_return_shape_matches_the_published_output_envelope
    asserts: {'assert_eq!': 4, 'assert!': 3, 'expect(': 2}

### RT-19
- FILE scripts/ci/test_rt_19_crate_layering.py (309 lines)
  header: Direct dependencies the V3 matrix bans regardless of feature activation. | ``optional = true`` gates feature activation, not the architecture edge.
  - test_layer_matrix_covers_the_workspace_exactly_once
  - test_every_exemption_still_reproduces
  - test_no_reverse_edge_outside_the_exemption_list
  - test_compiler_declares_no_banned_dependency_or_feature
  - test_actual_banned_edges_equal_the_registered_baseline
  - test_head_baseline_is_subset_of_base_branch_baseline
  - test_empty_baseline_turns_a_banned_edge_into_a_hard_failure
  - test_expanding_the_baseline_fails_even_if_actual_matches_it
  - test_rusqlite_is_declared_in_no_dependency_table
  - test_no_compiler_source_references_the_rusqlite_api
  - test_default_graph_activates_neither_the_adapter_nor_rusqlite

### RT-20
- FILE scripts/ci/test_rt_20_crate_graph.py (188 lines)
  - test_workspace_membership_is_pinned
  - test_each_member_maps_to_its_physical_crate
  - test_layer_order_is_contiguous_and_each_layer_owns_members
  - test_no_cross_layer_reverse_edges
  - test_dependency_graph_is_acyclic
  - test_concurrent_metadata_resolution_matches_the_serial_baseline
  - test_concurrent_graph_derivation_is_deterministic_and_acyclic
  - test_dense_synthetic_graph_stays_acyclic_and_stable_under_stress

