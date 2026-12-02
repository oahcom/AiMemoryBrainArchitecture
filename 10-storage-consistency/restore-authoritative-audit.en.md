---
document_metadata:
  domain: consistency-recovery
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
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
        - "docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Read-only source inspection at origin/main 61782b0155. brain-cli was not executed, no Fence store was constructed, no restore drill was run; conclusions are limited to the static structure and caller audit of that commit."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# D issuer trust-boundary audit of restore-authoritative

- Version: 0.1.0-draft
- Date: 2026-12-02
- Baseline: `oahcom/AiMemoryBrainArchitecture`, `origin/main = 61782b0155`
- Status: CANDIDATE (informative)
- Steward: user-authorized operator (delegated by account owner); registered by an agent, not signed by a natural-person Owner
- Method: read-only source inspection plus repository-wide caller search; `crates/` unchanged, `brain-cli` not executed

**Summary (one sentence):** `restore-authoritative` lets an operator declare D generation and I permission epoch values that the CLI wraps into an in-memory requirement carrying `issuer="D"`, with no external authority proof at the entry point; the available evidence does not support the claim that the entry point stamps arbitrary persisted projections as D, nor that it can forge cursors, bypass the erasure that actually runs, or skip permission_epoch enforcement. It is therefore a recovery-authorization self-attestation gap, not a proven arbitrary D-issuance vulnerability.

**Correction to the trigger statement:** the claim that `main.rs:1306` restamps local rows to `issuer="D"` is inaccurate. Line 1306 rewrites the `issuer` field of an **in-memory requirement struct**; the same function never calls `apply_projection` / `apply_target_projection`, and `restore_backup_with_gate` ends with `rollback()` on the Fence store transaction. Persisted `issuer` values do not change during this restore.

## 1. Scope and evidence baseline

This document audits exactly one object: the D-issuer trust boundary of the `brain restore-authoritative` verb. It does not audit the Fence subsystem as a whole, does not audit the separate `authoritative_canonical_fences` write path, and claims no runtime behaviour — every conclusion comes from static source.

Evidence layers:

- **Facts**: code structure, constants, caller-search results and `git log` output at the given commit.
- **Inferences**: reachable effects derived from that structure (for example, "the erasure scope is decided by the caller's declaration").
- **Unverified**: deployment file permissions, any D identity system outside this scope, the actual distribution of historical projections. Listed in section 8.

`D_AUTHORITY_ISSUER` is defined at `crates/memory-event-store-sqlite/src/authoritative_fence.rs:58` with the value `"D"`. The audit question therefore narrows to: **who writes this string, who checks it, and can a local operator satisfy that check alone.**

## 2. Trigger surface

The CLI registers the verb at `crates/brain-cli/src/main.rs:518-523` (line 522, `("restore-authoritative", run_restore_authoritative)`); the handler is `main.rs:1251-1330`.

All five arguments are mandatory; a missing one falls through to `usage()` (`main.rs:1257-1292`):

| Argument | Purpose | Supplied by |
|---|---|---|
| `--fence` | Fence store path (holds projection rows) | caller |
| `--backup` | backup file to restore | caller |
| `--live` | live database to be replaced | caller |
| `--required-d-generation` | declared D generation | caller |
| `--required-i-epoch` | declared I permission epoch | caller |

The entry point performs none of the following: external identity authentication, D-side credential check, signature verification, operator authorization, external authority proof for the restore. The comment at `main.rs:1297-1299` states the design intent itself — D generation and I epoch are operator-declared and Storage only supplies the cursor and digest it already holds, it "never invents them".

Two preconditions must be kept separate from "can run a command": the store behind `--fence` must open and yield projection rows; `--backup` / `--live` must be readable and writable (`restore_backup_with_gate` stages a file next to live and `rename`s over it). Control of arguments is not control of files.

## 3. Write surface

Three objects must be separated, or an in-memory label is misread as a persisted stamp:

| Object | Written by the CLI | `issuer` set to `"D"` by the CLI |
|---|---|---|
| `authoritative_forget_projections` | no | no |
| `authoritative_target_fences` | no | no |
| in-memory `required_projections` | yes (constructed) | yes |
| restored live database | yes (whole-file replacement) | not applicable |

Evidence:

- `main.rs:1300-1312`: `fence.projections()` returns stored rows; namespace comes from storage, `issuer` is assigned `D_AUTHORITY_ISSUER.to_owned()`, generation and epoch come from operator input, cursor and digest from the stored row.
- `main.rs:1314-1323`: the call is `restore_backup_with_gate`, not `apply_projection` / `apply_target_projection`.
- `authoritative_fence.rs:914`: `tx.rollback()` — the restore commits nothing to the Fence store itself.
- `authoritative_fence.rs:242-256` and `411-427`: the write APIs check D by plain string equality; `298-303` refuses to overwrite an existing non-D row; `305-380` and `411-554` run monotonicity checks before UPDATE / INSERT.

On WHERE clauses:

- `projections()` (`authoritative_fence.rs:204-225`) has no `issuer` filter; it returns whatever is stored.
- The restore reads one projection per requirement (`587-633`) by `namespace_key=?1` and checks its issuer.
- It reads target fences (`710-722`) with **no WHERE at all** — full table.
- Erasure (`751-880`) issues `DELETE ... WHERE event_row=?1` against the staged copy of the three tables; the rows are selected in Rust by `scope_json.namespace_key` or by `envelope.source_id` / `payload_ref`. There is no issuer predicate in SQL.

So "can arbitrary rows be stamped" answers: **the CLI cannot**. Repository-wide search confirms that the only callers of `apply_projection` and `apply_target_projection` are `#[cfg(test)]` modules and `tests/` integration tests; no production CLI verb writes either table. What can write `"D"` into a row is a caller of the library API (or anyone editing the SQLite file directly) — a file-write capability, not a capability this verb introduces.

## 4. Consumption chain

### 4.1 Order of the restore gate

`restore_backup_with_gate` (`authoritative_fence.rs:556-916`) runs: non-empty gate check (`565-569`) → required shape and `issuer=="D"` validation (`571-585`) → read actual projection and check issuer (`587-616`) → actual values ≥ required, and for the same generation cursor/digest must match (`618-633`) → the same for target fences (`636-700`) → compute the erasure set from the gate's namespaces plus all target fences (`702-708`, `710-722`) → erase from the staged copy (`751-880`) → `integrity_check` (`882-887`) → drop live `-wal`/`-shm` and `rename` (`900-913`).

The property that matters: the gate's authority is backed only by the `issuer` string **inside the same Fence store**. The check and the proof source are one local file. No second party, signature or external credential participates.

### 4.2 Who consumes these rows

| Consumer | Location | Effect |
|---|---|---|
| CLI authority snapshot | `main.rs:1544-1686` | reads namespace fences and projections; `1589` rejects a non-D issuer |
| cursor / epoch roll-up | `main.rs:1596-1600` | max of the three values becomes `active_forget_fence_cursor`, `required_commit_cursor`, `required_permission_epoch` |
| memory isolation | `main.rs:1608-1618`, `1646-1676` | fenced memory ids enter `fenced_memory_ids` |
| activation gate | `main.rs:1724-1734` | those values feed `ActivationGateContext` with `authority_verified: true` |
| compiler fence gate | `memory-compiler/src/authoritative_fence.rs:80-140` | `Suppressed` when observed D/I is below the projection |
| other canonical fence path | `memory-storage-sqlite/src/authoritative_fence.rs:126-240` | writes `authoritative_canonical_fences`, which has **no issuer column**; D is implicit |

### 4.3 Three "worst case" verdicts

**Bypass forget erasure?** Not supported by the evidence. The restore does erase, and the scope is the gate's namespace set plus all target fences. What can be said is that **the scope is caller-declared**: a Fence store that registers only part of the namespaces leads to those namespaces not being purged. That is an incomplete gate input, not a bypass of erasure, and it does not resurrect already-erased data — but it does mean erasure completeness depends on the trustworthiness of the Fence store contents. The full matching semantics (`scope_json` / `source_id` / `payload_ref` shapes) are not verified here.

**Forge cursor monotonicity?** No. Only generation and epoch come from the operator, and only in memory; cursor and digest must come from the stored row; the Fence transaction rolls back; the stored row must still be ≥ the requirement and must match cursor/digest at equal generation. The reachable effect is **choosing a lower threshold so existing projections pass** — distinct from forging a persisted cursor.

**Skip D's permission_epoch check?** No. The requirement epoch must be > 0, the stored epoch must be ≥ the requirement, the CLI snapshot and activation gate consume that value, and the compiler gate suppresses when the observed epoch is short. The defect is not "the check can be skipped"; it is "the D identity itself is a string".

## 5. Threat-level assessment

Prerequisites, and whether each is established:

| Prerequisite | Established |
|---|---|
| Can invoke `restore-authoritative` and control the five arguments | yes (no entry check) |
| Can read the Fence store and have a projection row for the target namespace | yes (file read only) |
| Can read `--backup` and write next to `--live` | yes (the restore requires it) |
| Can persist `issuer="D"` into the projection table | **not established**; no production caller, requires the library API or direct edits |
| Can make storage accept a non-D issuer | no (`298-303`, `612`, `678` reject it) |
| Can forge a D-side signature | no signature mechanism exists; not applicable |
| Can bypass an external D identity check | the entry has none, but no evidence an external system exists |

Conclusion: **this is not a privilege-escalation vulnerability; it is a recovery-authorization self-attestation gap.** Triggering it requires "can run the CLI locally plus read/write on these three SQLite files"; an actor with those rights can already edit the store or swap the file, so this path crosses no privilege boundary. Its real significance is auditability: on the restore path, "D authority" degrades into an operator assertion, and the log cannot tell the difference.

**Threat level: medium (recovery-authorization risk), not high.** One sentence: it only matters to someone who already has arbitrary local command execution and database file access, so it is a self-attestation gap in an operations tool rather than a remotely exploitable vulnerability.

## 6. Candidate safeguards and costs

| Dimension | 1. External credential at the entry | 2. Restore rows carry `issuer="restored-local"` | 3. Signature required at the checks |
|---|---|---|---|
| Goal | constrain who may declare a restore threshold | separate local declaration from D authority | stop `"D"` from being self-provable |
| Change sites | `main.rs:1251-1330` | restore gate plus every projection consumer | write APIs, gate, CLI snapshot, compiler gate |
| Implementation cost | medium | medium to high | high |
| Operational cost | issue, store, rotate, revoke credentials | two identity semantics and two restore modes | key system, signing, verification, rotation |
| Effect on existing data | schema unchanged, no migration; historical backups may lack credentials and fail | D rows can stay, but cannot be read as `restored-local`; consumers need explicit branches | no signature column; a proof store is needed; historical rows cannot pass verification |
| Dominant failure mode | leaked credential, weak binding, offline restore unavailable | a consumer treats `restored-local` as D, or the D-only gate refuses the restore outright | leaked key, under-specified signed fields, one missed consumer |

Implementation constraints that must be stated, or the safeguard is cosmetic:

- Option 2 cannot be a single string change at `main.rs:1306`. The comparisons at `apply_projection` (`252`), `restore_backup_with_gate` (`574`, `612`, `640`, `678`) and the CLI snapshot (`1589`) are all plain equality; changing one site makes the restore path fail closed, so a second identity class and its gate semantics must be defined together.
- Option 3 must cover at least `apply_projection`, `apply_target_projection`, `restore_backup_with_gate`, `read_cli_authority_snapshot` and `AuthoritativeCompilerFenceGate::evaluate_scopes`, with signatures binding namespace/target, issuer, generation, cursor, epoch and reason_digest.
- Priority: option 1 first (lowest cost, closes the demonstrable gap); option 2 as identity-semantics governance; option 3 as the long-term answer.

## 7. Relationship to #2129

`#2129` is `9e9aa5312f`, titled `fix(event-store): close legacy local Fence issuance entry (AID-2026-912)`. Its changed files are only: the three AID-2026-912 records, `crates/memory-event-store-sqlite/src/forget_fence.rs`, and the tests `forget_fence.rs` / `forget_fence_real_schema.rs` / `legacy_fence_fail_closed.rs`.

It does **not** touch `authoritative_fence.rs` and does **not** touch `brain-cli/src/main.rs`. `git log -1` per file: `forget_fence.rs` = `9e9aa5312f`; `authoritative_fence.rs` = `1dce654c49` (`fix(storage): make D the sole issuer of authoritative Fence sequences`, the commit that introduced `D_AUTHORITY_ISSUER` and `main.rs:1306`); `main.rs` = `7ecd1d5955`.

`#2129` closed the legacy `forget_fence` / `fence_meta` local issuance entry. That is a different pair of tables and a different code path from this restore path. **Conclusion: not covered.** The closure of the legacy entry does not imply that the authoritative restore path now verifies D identity.

## 8. Unverified items

- Filesystem permissions in deployment: who may execute `brain`, who may write the directories holding `--fence` / `--live`.
- Any D identity system or operational authorization layer outside this scope (if one exists, the cost of option 1 drops sharply).
- The actual distribution of historical projection rows and their issuer values.
- How completely the `scope_json` and `envelope` matching rules cover erasure.
- The real verification behind `require_candidate_fence_proof` and its relation to this restore path.
- No restore drill was run for this document; "erasure executes" is a static-reading conclusion, not an observation.

All of the above are `NOT_VERIFIED` and must not be read as either "absent" or "established".
