---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Deviation rows are coordinator-reported readings of the repository contract text and of the local implementation. No Owner adjudication, no contract change and no implementation change is asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-908 — Pillar A interface deviation matrix

Scope: the five additive modules and their DTOs that this work item introduced in
`crates/memory-storage-sqlite/`, compared against the Pillar A candidate contract.

Report only. **No implementation change and no contract change is made by this document.**
Where the contract side is ambiguous, the row is marked `需裁定` and no side is chosen.

## Sources actually read

| Source | How read | Identity |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md` | working tree, read-only | local `HEAD` (base `d448fd6f6`) |
| `08-bmcp-protocol/schemas/*.json` | working tree, read-only | same |
| PR #2062 branch `docs/aid-1217-bmcp-baseline` | `git fetch` + `git show`, **not checked out, not modified** | `4922faaa822562352a72aefd73ce9c26bd1f07de` |

Verified equivalence facts, so the comparison below is valid against the candidate baseline:

- `08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json`
  is byte-identical at `4922faaa` and at local `HEAD` (blob `6327d9d387bdc0d6610aba08ff3e51ca9da17f5d`).
- `08-bmcp-protocol/schemas/bmcp.recovery-cutoff-1.0.5.schema.json` is byte-identical at both
  (blob `75cd1fedefd50a6ed570b5afaa2d1f9cc4c6a4c7`).
- `08-bmcp-protocol/protocol-index.md` differs: the candidate baseline carries 36 references to
  `1.2.17`, local `HEAD` carries 18, and the diff is 104 added lines on the baseline side. Every
  schema-level row below therefore also holds against #2062; a protocol-index prose row would not.

**Provenance discipline.** PR `#2062` appears here only as the location of candidate text that this
work item was compared against (branch head `4922faaa`; the PR has since merged as `a52f851605`, and
the two schema files used for the comparison were byte-identical at `4922faaa` and at this work item's
base). A PR number is not approval. Per the Lane E ruling recorded in `authority-status-register.md`,
BMCP 1.2.17 is a **`CANDIDATE` Phase 1 comparison baseline** — never a normative approval and never
"已获规范批准". A non-qualifying local file that claims Owner authority is recorded as 不作为依据 in
`authority-status-register.md` and is not relied on anywhere in this matrix.

Implementation compared: `AppliedPosition`, `ReplicaServingDecision`, `ProjectionState`,
`ProjectionGateDecision`, `ProjectionGateReason`, `AntiRollbackAnchor`, `AnchorBinding`,
`RestoreOutcome`, `ParticipantIdentity`, `TerminalDecision`, `TerminalRecord`, `GidReplay`,
`GidAuthorityResolution`, `RecoveryProfile`, `RecoveryReport`, and the `StorageError` variants they
return.

## Matrix (27 rows)

| # | 契约条目 | 契约声明 | 我方实现 | 偏差类型 | 影响 | 建议 |
|---|---|---|---|---|---|---|
| 1 | `prepared_transaction_gid` (`bmcp.storage-prepared-participant-proof-1.0.0` `$defs/preparedTransactionGid`) | `^[A-Za-z0-9_-]+$`, length 1..200, exact byte/case preservation, not a native XID | `ParticipantIdentity.gid: String`, rejected only when `trim().is_empty()` | 必填性/校验（缺 pattern 与长度上限） | SC-17 | 实现侧改 |
| 2 | `participant_tuple_digest` (same `$defs`) | `^[a-f0-9]{64}$` SHA-256 lowercase hex | any non-empty `String` | 校验缺失 | SC-17 | 实现侧改 |
| 3 | `prepared_participant_ref` (opaqueRef, issuer-namespaced, never compared across authorities) | opaque string, never parsed | `ParticipantIdentity.participant_id`, used as the ledger primary-key component and compared across stores | 命名 + 语义（跨 authority 比较） | SC-17 | 需裁定（改名会改变 ledger 主键与 `replay_gid` 排序契约，需明确 participant_id 是否等价于 ref） |
| 4 | `participant_ledger_ref` + `participant_ledger_version` (positiveVersion ≥ 1) | both required | absent; the ledger has no ref and no version | 缺失 | SC-17 | 实现侧改 |
| 5 | `postgresql_native_xid`, `canonical_authority_db_ref`, `database_incarnation_ref`, `postgresql_system_identifier`, `postgresql_database_oid`, `original_prepare_timeline`, `original_prepare_lsn` | all required | SQLite backend; none of these concepts exists and none is recorded | 后端不适配 | SC-13, SC-17, SC-18 | 需裁定（是否允许 backend-specific 替代或显式 `NOT_APPLICABLE`，以及替代后 SC-13/18 证据效力） |
| 6 | `request_digest`, `publication_operation_id`, `owner_boundary_ref`, `causal_order_domain_ref`, `policy_domain_ref`, `coc_prepare_intent_position`, `coc_prepare_intent_digest`, `prepare_attempt_ref`, `prepare_attempt_generation` | all required | absent from the ledger rows | 缺失 | SC-17 | 实现侧改（或由上层补齐；需裁定是否属 storage-sqlite 边界） |
| 7 | `storage_resolution_outcome` ∈ {COMMITTED, ROLLED_BACK, UNKNOWN} | three-valued; `UNKNOWN` requires lock `RETAINED` and `NOT_VISIBLE` | `TerminalDecision` ∈ {Commit, Abort}: two-valued, no `UNKNOWN` | 语义（缺失第三态） | SC-17 | 需裁定（UNKNOWN 是否必须由存储层表达，还是由协调者推断） |
| 8 | `i_terminal_outcome` ∈ {COMMIT_WON, REVOCATION_WON, INDETERMINATE_ABORTED, UNKNOWN, PENDING} | required in every outcome branch | absent | 缺失 | SC-17 | 需裁定（I-owned 字段是否允许由 storage 持久化） |
| 9 | `storage_private_visibility_state` ∈ {VISIBLE, NOT_VISIBLE} | explicit enum | `ProjectionGateDecision.may_serve: bool` + `ProjectionGateReason` | 命名/语义（布尔替代枚举） | SC-10, SC-12 | 实现侧改 |
| 10 | `storage_lock_retention_state` ∈ {RETAINED, RELEASED_AFTER_TERMINAL} | required | no lock object exists | 缺失 | SC-13, SC-18 | 需裁定（SQLite 单写者事务是否免除该字段） |
| 11 | `unknown_reason_class` (6 values: `I_PROOF_MISSING`, `I_OUTCOME_UNKNOWN`, `STORAGE_LOOKUP_AMBIGUOUS`, `DB_INCARNATION_UNVERIFIED`, `AUTHORITATIVE_SOURCE_UNAVAILABLE`, `CONFLICTING_EVIDENCE`) | explicit classification of ambiguity | all ambiguity collapses to `StorageError::PublicationStateConflict` / `InvalidSchema` | 语义（分类坍缩） | SC-12, SC-17 | 实现侧改 |
| 12 | message envelope (`schema_id`, `schema_version`, `message_type`, `signature_envelope.payload_type`) | BMCP message with signed envelope | modules produce internal structs only; no BMCP message is emitted by this crate | 分层缺失 | SC-10, SC-12, SC-13, SC-17, SC-18 | 需裁定（由 `bmcp-protocol` 编码，还是 storage 直出消息） |
| 13 | `storage_same_gid_resolution_ref` | required opaque ref to the same-GID resolution record | absent; resolution is computed, not referenced | 缺失 | SC-17 | 实现侧改 |
| 14 | `recovery_observations[]` (`recovery_epoch_ref`, `observed_database_incarnation_ref`, `recovery_timeline`, `recovery_lsn`, `source_role`, `evidence_ref`, `evidence_digest`) | required array, minItems 0 | `RecoveryReport` carries only sequence sets, a step count and a bool | 缺失/语义 | SC-18 | 实现侧改 |
| 15 | `source_role` ∈ {CANONICAL_WRITABLE_PRIMARY, RECOVERY_AUTHORITY, DURABLE_PARTICIPANT_LEDGER} | explicit role of the observed source | `resolve_gid_terminal_authority` has no role concept; authority is positional | 缺失 | SC-17 | 实现侧改 |
| 16 | `anti_rollback_anchor_ref` (owner snapshot and gate release) | opaque ref to an anti-rollback anchor | `AntiRollbackAnchor.anchor_id: String` held in a local JSON file, no ref/digest pairing | 命名/语义 | SC-13 | 实现侧改 |
| 17 | `final_currentness_cas_ref` (gate release) | required proof of the final currentness compare-and-swap | absent; restore validates before activation but records no CAS proof | 缺失 | SC-10 | 实现侧改 |
| 18 | `secondary_high_waters` (owner snapshot) | per-owner typed high waters | `canonical_authority_watermarks` is a singleton `(max_d_fence_generation, max_i_permission_epoch)` | 语义 | SC-10, SC-13 | 实现侧改 |
| 19 | `$defs/forgetFenceGeneration` (`phase-3.8-h-rj-hw-01-…`) | string matching `^(0\|[1-9][0-9]*)$` | `u64` integer in `AppliedPosition`, `AnchorBinding`, `AntiRollbackAnchor`, `AuthoritativeCanonicalFence` | 类型（整数 vs 十进制字符串） | SC-10, SC-12, SC-13, SC-18 | 需裁定（typed watermark 是否允许 JSON 整数，或必须在边界上按字符串编码） |
| 20 | `i_permission_epoch` (`bmcp.storage-prepared-participant-proof-1.0.0`) | `opaqueRef` (string, issuer-namespaced) | `u64` integer | 类型 | SC-10, SC-12, SC-13 | 需裁定（同上，两处契约对 I epoch 的类型不一致） |
| 21 | `HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)` (`H-IDEMPOTENCY-REPLAY-001`) | six-part identity; Attempt ID never part of the key | dedupe key is `(gid, participant_id)` only | 缺失 | SC-17 | 实现侧改 |
| 22 | Replay disclosure must re-check D currentness and current I authorization; historical signature insufficient | re-check before disclosure | `replay_gid` performs no currentness or authorization re-check | 语义缺失 | SC-12, SC-17 | 实现侧改 |
| 23 | Attempt ID is never part of the idempotency key | prohibition | no attempt concept exists; key cannot contain it | 无偏差 | — | — |
| 24 | `NS-PR-04`: `STALE`, `UNKNOWN`, `INVALID` MUST NOT be converted into one another | three distinct states | `ProjectionGateReason` = {Fresh, Missing, Stale, Corrupt, Underscoped}; no `UNKNOWN`, and all non-fresh values funnel into `may_serve = false` | 语义 | SC-12 | 实现侧改 |
| 25 | Namespace identity is a four-segment structure bound to Authority, Producer class, Ledger identity and contract version | structured identity | `projection_key: &str`, one opaque string with no segment validation | 缺失 | SC-12 | 实现侧改 |
| 26 | Section 8 of `storage-physical-consistency-contract.md` vs its evidence-closure addendum | two different mappings for SC-10/12/13/17/18 | work item implements the section 8 reading and records both | 契约内部冲突 | SC-10, SC-12, SC-13, SC-17, SC-18 | 契约侧改 |
| 27 | Same schema requires `storage_lock_retention_state = RETAINED` for `UNKNOWN` and `RELEASED_AFTER_TERMINAL` for `COMMITTED`/`ROLLED_BACK`, while `bmcp.storage-…` also demands PostgreSQL lock evidence | three simultaneous requirements | no SQLite object can satisfy the PostgreSQL lock/incarnation requirements | 契约侧受限 | SC-13, SC-18 | 需裁定 |

## Distribution

- Rows: **27**
- 建议分布: 实现侧改 **15** (`1,2,4,6,9,11,13,14,15,16,17,18,21,22,24`), 需裁定 **9**
  (`3,5,7,8,10,12,19,20,27`), 契约侧改 **1** (`26`), 无偏差 **1** (`23`), 契约侧受限 **1** (`27`, also
  counted under 需裁定) — totals are reported as 15 + 9 + 1 + 1 with row 27 carrying both labels.
- 偏差类型分布: 缺失 11 (`4,6,8,10,13,14,15,17,21,25` plus `5` as 后端不适配), 语义 6 (`7,11,18,22,24` plus
  `16`), 校验/必填性 2 (`1,2`), 命名 3 (`3,9,16`), 类型 2 (`19,20`), 分层 1 (`12`), 契约侧 2 (`26,27`),
  无偏差 1 (`23`).
- 影响分布 (row may affect several checkpoints): SC-17 **13**, SC-12 **7**, SC-13 **7**, SC-10 **6**,
  SC-18 **4**.

## 需裁定清单 (9 items)

1. **Row 3** — is `participant_id` the same thing as `prepared_participant_ref`? Renaming changes the
   ledger primary key and the `replay_gid` ordering contract.
2. **Row 5** — SQLite has no native XID, incarnation ref, system identifier, database OID, timeline or
   LSN. Is a backend-specific substitute, or an explicit `NOT_APPLICABLE`, acceptable as SC-13/18 evidence?
3. **Row 7** — must the storage layer represent `storage_resolution_outcome = UNKNOWN`, or may a
   coordinator derive it from `Err` variants?
4. **Row 8** — `i_terminal_outcome` is I-owned. May storage persist it, or is it a consumer-only field?
5. **Row 10** — does `storage_lock_retention_state` apply to a single-writer SQLite transaction at all?
6. **Row 12** — must `memory-storage-sqlite` emit `Storage.PreparedParticipantReceipt` /
   `Storage.StorageResolutionProof` messages, or does `bmcp-protocol` own encoding and signing?
7. **Row 19** — is a typed fence generation allowed to travel as a JSON integer, or must it be the
   decimal string the typed-watermark contract specifies?
8. **Row 20** — `bmcp.storage-…` declares `i_permission_epoch` an `opaqueRef` (string) while this
   work item, and `authoritative_fence.rs` before it, use `u64`. Which representation is normative?
9. **Row 27** — the schema requires PostgreSQL lock/incarnation evidence for a checkpoint that must
   also be satisfiable by a SQLite backend. Either the schema is backend-scoped or the SC-13/18
   rows cannot be evidenced on this backend; that choice is not mine.

## What this document does not do

It does not change the contract, does not change the implementation, does not declare any checkpoint
PASS, and does not assert that the 15 实现侧改 rows are authorized work. Those rows are downstream
work items if the contract owners accept them.
