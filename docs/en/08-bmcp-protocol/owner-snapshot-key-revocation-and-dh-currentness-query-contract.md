---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    source: "08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md"
---
- Source: [`08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md`](../../../08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md)
- Source revision: 823695489b4c7008d7b3d28a358bc87045b29995

# Owner Snapshot Key Revocation & D-H Currentness Query Contract (PG5-04)

## 1. Scope, Closure & Authority
- **Closure**: Resolves `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` §9 `NOT_DECIDED` items **#2, #3, #5, #8, #10** as a standalone zero-collision contract (`#3478`, explicitly excluding #4/`SR20` and #6/`PG3-03`).
- **Owners**: **Owner H** (primary), **Owner D** (ForgetFence & currentness authority), **Owner I** (key registry & permission epoch).
- **Invariants**: `I-13` (fail-closed verification), `I-16` (deterministic precedence), `I-20` (ForgetFence dominance), `I-22` (bounded propagation & query timeout), `I-23` (domain-scoped trust), `I-24` (protocol purity; zero physical code bindings).

## 2. `KeyRegistryEntry` Lifecycle & Revocation Semantics (#2)
Each signing key in the registry MUST declare:
`{ key_id, owner_domain, status, activated_at_utc, retired_at_utc, revoked_at_utc, retroactive_cutoff_utc, revocation_reason_code, i_permission_epoch }`
where `status ∈ { ACTIVE, ROTATED_RETIRED, REVOKED_COMPROMISED }`:
- `ROTATED_RETIRED`: Disallowed for new signatures; previously issued proofs remain `VALID`.
- `REVOKED_COMPROMISED`: Immediately invalidates all proofs signed by `key_id` whose `issued_at_utc >= retroactive_cutoff_utc` (retroactive invalidation). Any `REVOKED_COMPROMISED` entry missing `retroactive_cutoff_utc`, any unknown `status`, or any proof missing `issued_at_utc` MUST fail closed (`INVALID -> DENY_FAIL_CLOSED`).

## 3. Hybrid Push+Pull `KeyRegistrySnapshot` Distribution (#3)
- **TUF-Style Anti-Rollback & Anti-Freeze**: Every `KeyRegistrySnapshot` carries a monotonically increasing `snapshot_version`, `this_update_utc`, and `next_update_utc`, signed by the registry root/timestamp authority. Verifiers MUST persist a trusted `highest_verified_snapshot_version` baseline across restarts and MUST reject any snapshot with `snapshot_version < highest_verified_snapshot_version`, invalid signature, or malformed window (`next_update_utc <= this_update_utc`) (`ROLLBACK_DETECTED -> DENY_FAIL_CLOSED`).
- **Bounded Freshness (`I-22`)**: Target propagation `T_prop_p99 <= 10s` (`[TO_VALIDATE]`); hard expiry window `next_update_utc - this_update_utc <= 300s [TO_VALIDATE]`.
- **Fail-Closed Expiry (`I-13`)**: Any verifier holding an expired or rolled-back `KeyRegistrySnapshot` MUST fail closed (`UNKNOWN -> DENY_FAIL_CLOSED`).

## 4. `CurrentnessProof` Envelope & Verdict Precedence (#5)
- **Canonical JCS + DSSE v1 Schema**: DSSE v1 envelope `{ payloadType: "application/vnd.aimba.currentness-proof+json", payload: base64url(JCS(body)), signatures: [{ keyid, sig }] }`, where RFC 8785 JCS `body` carries `{ proof_schema_version, key_id, issued_at_utc, expires_at_utc, authoritative_forget_fence_generation, installed_high_water, captured_high_water, i_permission_epoch, barrier_epoch }`. `authoritative_forget_fence_generation`, `installed_high_water`, and `captured_high_water` remain Owner D-authoritative, `i_permission_epoch` remains Owner I-authoritative, and orthogonal counters MUST NOT be collapsed or forged by Owner H.
- **Strict Verdict Precedence (`I-16`)**: Evaluation MUST resolve conflicts strictly in the order: `INVALID > UNKNOWN > STALE > VALID`. Any proof with `expires_at_utc <= issued_at_utc` MUST be `INVALID`, and `now >= expires_at_utc` MUST be `STALE` (`DENY_FAIL_CLOSED`, zero SWR).

## 5. D–H `QueryFenceCurrentness` Protocol (#8 / #10)
- **Authenticated & Replay-Bound RPC**: `QueryFenceCurrentnessRequest` and `QueryFenceCurrentnessResponse` MUST traverse mTLS, and `QueryFenceCurrentnessRequest` MUST carry `request_nonce` / `correlation_id` bound into the DSSE v1-signed `QueryFenceCurrentnessResponse` payload (aligned with Issue `#3478` §4; `QueryFenceCurrentnessRequest` uses mTLS client identity without requiring a DSSE v1 signature).
- **Retry & Timeout Budget (`I-22`)**: At most `<= 3 [TO_VALIDATE]` exponential-backoff retries within a hard end-to-end budget of `<= 1500ms [TO_VALIDATE]`.
- **Zero Stale-While-Revalidate (`I-13`, `I-20`)**: If Owner D is unreachable, times out, or returns an unverifiable or nonce-mismatched proof, Owner H MUST classify the state as `UNKNOWN` and enforce `DENY_FAIL_CLOSED`; serving stale cached proofs is strictly forbidden.
- **Single-Flight Monotonic Recovery**: Concurrent misses MUST coalesce via Single-Flight and advance local `installed_high_water` monotonically without regression.

## 6. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-PG5-04-01` | `ROTATED_RETIRED` keeps prior proofs `VALID`, whereas `REVOKED_COMPROMISED` retroactively marks proofs with `issued_at_utc >= retroactive_cutoff_utc` as `INVALID`; missing cutoff or unknown status fails closed. |
| `GATE-PG5-04-02` | Rolled-back `snapshot_version`, malformed window, or expired `KeyRegistrySnapshot` (`next_update_utc - this_update_utc > 300s` or past `next_update_utc`) fails closed (`DENY_FAIL_CLOSED`). |
| `GATE-PG5-04-03` | `CurrentnessProof` verifies JCS + DSSE v1, preserves orthogonal Owner D/I counters, enforces `INVALID > UNKNOWN > STALE > VALID`, and rejects expired/malformed proofs. |
| `GATE-PG5-04-04` | Non-mTLS `QueryFenceCurrentnessRequest`/`Response`, unsigned `QueryFenceCurrentnessResponse`, or `request_nonce` mismatch is rejected; retries cap at `<= 3 [TO_VALIDATE]` within `<= 1500ms [TO_VALIDATE]` E2E timeout. |
| `GATE-PG5-04-05` | Unreachable Owner D or proof verification failure resolves to `UNKNOWN -> DENY_FAIL_CLOSED` with verified `0` Stale-While-Revalidate responses. |
| `GATE-PG5-04-06` | Concurrent cache misses coalesce into a Single-Flight query and update `installed_high_water` monotonically without regression. |
