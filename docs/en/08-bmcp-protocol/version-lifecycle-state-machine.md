---
document_metadata:
  steward: "H Owner / Architecture Governance (delegated authoring)"
  domain: protocol
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-07"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #2912: Bug-06 lifecycle-state-machine acceptance requirements"
        - "Issue #3122: 6x6 version lifecycle alignment under L48 gate, bmcp:// & MCP transport SSOT"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative design recorded; conformance and downstream implementation are not claimed by this document."
    usage_status: Active
    modification_status: Modified
  bilingual_counterpart:
    source: "08-bmcp-protocol/version-lifecycle-state-machine.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/version-lifecycle-state-machine.md"
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "BMCP protocol-version lifecycle and request disposition"
    canonical_conflict_status: None
    normative_status: Normative
---

# BMCP Protocol Version Lifecycle State Machine and Request Disposition

- Source: [08-bmcp-protocol/version-lifecycle-state-machine.md](../../../08-bmcp-protocol/version-lifecycle-state-machine.md)
- Source revision: 541ee674ba4e22705b63cd7769b2dcd573eeb1fa

## 1. Authority, scope, and machine-validation boundary

This specification and `08-bmcp-protocol/version-release-policy.yaml` together are the sole authority for BMCP version lifecycle. This document defines the six lifecycle meanings, transitions, and request dispositions. The YAML remains the machine-readable registry of artifacts, the Phase 1 baseline, Canonical Current declaration, Owner decision references, and supersession evidence. On conflict, do not infer; reject under Default-Deny and repair the authoritative record first.

This specification governs BMCP protocol versions only. It does not govern ContextVersion, change wire/schema codecs, alter ForgetFence, or close the cryptographic-signature loop.

**Conformance schema boundary (important):** `08-bmcp-protocol/scripts/check_version_release_policy.py` currently validates the YAML with closed top-level and nested key sets and a closed artifact-status registry. The top-level keys are exactly `policy_version`, `policy_status`, `format`, `version_ordering`, `artifact_identity`, `default_artifact_status`, `allowed_artifact_statuses`, `required_signatories`, `signature_requirements`, `decision_references`, `phase1_baseline_declaration`, `canonical_current_declaration`, `supersession_records`, `equivalence_required_families`, `phase_scope`, and `families`; unknown keys fail. Current artifact registry statuses are `CANDIDATE`, `DECIDED`, `SUPERSEDED`, and `ARCHIVED`. `DECIDED` is the signed-decision registry status, not a synonym for Baseline or Canonical Current in this lifecycle model. Therefore this change adds no unknown YAML keys, does not overload the artifact-status enum with six lifecycle labels, and does not change the checker/schema. This document defines lifecycle semantics while existing YAML fields continue to carry the machine-supported facts. Do not claim that the current script machine-verifies every transition rule in this document.

## 2. Six independent lifecycle states

1. **Candidate:** Draft, review, or pending decision. It cannot carry production new requests and cannot be a Phase 1 Baseline or Canonical Current.
2. **Phase 1 Baseline:** The sole supported protocol baseline for Phase 1, frozen by a formal Owner H and Owner A decision. It is currently `bmcp.coc-jf10-unified-1.2.17`. This phase-scoped status does not automatically make it the global Canonical Current.
3. **Canonical Current:** The globally unique default-recommended version. `NOT_DECLARED` is valid. If declared, at most one exists at any time. It may coexist indefinitely with the Phase 1 Baseline; these are distinct semantic slots.
4. **Deprecated:** No longer unconditionally eligible for new integrations, but within an explicit compatibility window. No approved `legacy_compat_grant` schema or independent validator currently exists, so all new requests targeting a Deprecated version must fail closed (be rejected). Only after the independent grant schema, validator, and runtime enforcement defined by §5.1 are formally approved and enabled, and the grant passes every validation, may an authorized new request be conditionally admitted within a controlled compatibility window. Existing in-flight requests may complete or drain under control.
5. **Superseded:** A formal supersession record identifies a successor. The compatibility window is closed. New requests and in-flight execution on the old version are prohibited; only the successor pointer and read-only historical audit mapping remain.
6. **Archived:** A terminal read-only state fully removed from runtime. Only offline audit, historical traceability, and read-only recovery adjudication are permitted. It cannot be reverted or reactivated.

These six states are lifecycle semantics, not aliases for the YAML registry's existing four artifact-status values. For 1.2.17, registry `DECIDED`, `phase1_baseline_declaration`, and `canonical_current_declaration` respectively represent signed decision, Phase 1 baseline, and the global-current slot.

### 2.1 Informative 6-State-to-4-State YAML Registry Projection Table (Issue #3145 / #3122)

This subsection is explicitly labeled **`Informative`**. It projects the six-state lifecycle semantics onto the existing four-value `08-bmcp-protocol/version-release-policy.yaml` registry enum (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`) without altering the YAML file schema or `08-bmcp-protocol/scripts/check_version_release_policy.py`; dual version-axis disambiguation is authoritatively defined once in `08-bmcp-protocol/protocol-index.md` (`### Two version axes (measured)`):

| 6-State Lifecycle Label | YAML `allowed_artifact_statuses` | Slot Disambiguator in `version-release-policy.yaml` | Default Runtime Disposition (New Requests) |
|---|---|---|---|
| `Candidate` | `CANDIDATE` | Registered artifact not listed in `phase1_baseline_declaration` or `canonical_current_declaration` | Fail-closed reject (`VERSION_DENIED`) |
| `Phase 1 Baseline` | `DECIDED` | Artifact explicitly referenced by `phase1_baseline_declaration.artifact` (`canonical_current_declaration` may stay `NOT_DECLARED`) | Deterministic admit after checks |
| `Canonical Current` | `DECIDED` | Artifact explicitly referenced by `canonical_current_declaration.artifact` (currently `NOT_DECLARED`) | Deterministic admit after checks |
| `Deprecated` | `DECIDED` | Artifact marked deprecated by a joint Owner H+A deprecation notice prior to supersession (no unknown enum key) | Fail-closed today (`VERSION_DENIED`); bounded grant admission only after §5.1.1 validator ratification |
| `Superseded` | `SUPERSEDED` | Artifact formally recorded in `supersession_records` | Fail-closed reject (`VERSION_DENIED`; new & in-flight forbidden) |
| `Archived` | `ARCHIVED` | Retired historical artifact retained strictly for read-only audit | Fail-closed reject (`VERSION_DENIED`; offline read-only audit only) |

## 3. Complete 6×6 transition matrix (36 cells)

Every cell is deterministic. Every `Forbidden` cell and every transition not explicitly listed is Default-Deny and fails closed. All diagonal cells are forbidden (no self-loops).

| Source \ Target | Candidate | Phase 1 Baseline | Canonical Current | Deprecated | Superseded | Archived |
|---|---|---|---|---|---|---|
| Candidate | Forbidden | Allow: Owner H+A signed baseline-freeze decision | Allow: Owner H+A signed global-current declaration; no conflicting active item | Forbidden | Forbidden | Forbidden |
| Phase 1 Baseline | Forbidden | Forbidden | Allow: Owner H+A signed promotion; Canonical Current is NOT_DECLARED or prior current has first moved out | Allow: Owner H+A signed deprecation notice and compatibility-window end conditions | Forbidden | Forbidden |
| Canonical Current | Forbidden | Forbidden | Forbidden | Allow: Owner H+A signed deprecation notice and compatibility-window end conditions | Allow: formal Owner H+A supersession record + Admission Close Fence + post-fence zero-in-flight proof + compatibility-window closure proof | Forbidden |
| Deprecated | Forbidden | Forbidden | Forbidden | Forbidden | Allow: first activate and keep the Admission Close Fence effective; formally close the compatibility window; prove all in-flight requests completed or reached an explicitly controlled abort terminal state with count zero while the fence remains effective; and write the formal supersession record | Forbidden |
| Superseded | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Allow: read-only historical audit mapping and offline archive-integrity checks ready |
| Archived | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden |

**The unique explicit precondition for each of the eight allowed transitions:**

1. Candidate → Phase 1 Baseline: Owner H and Owner A jointly sign a Phase 1 baseline-freeze decision naming the artifact.
2. Candidate → Canonical Current: Owner H and Owner A jointly sign a global Canonical Current declaration naming the artifact; no other Canonical Current may exist at activation.
3. Phase 1 Baseline → Canonical Current: Owner H and Owner A jointly sign the promotion decision; the global slot must be `NOT_DECLARED`, or the former Canonical Current must first move to Deprecated/Superseded. At most one remains after commit.
4. Phase 1 Baseline → Deprecated: Owner H and Owner A jointly sign a deprecation notice specifying compatibility-window start/end or cutoff conditions. This does not itself create a supersession relation.
5. Canonical Current → Deprecated: Owner H and Owner A jointly sign a deprecation notice and compatibility-window cutoff conditions. New requests follow Deprecated grant rules; existing in-flight requests are not silently aborted.
6. Canonical Current → Superseded: Emergency replacement only. Owner H+A formally record the successor artifact and reason; activate the old-version Admission Close Fence first; then prove zero in-flight requests while the fence remains effective; and provide compatibility-window closure proof (if never opened, a written ruling that it was not opened and is closed; if opened, the closure decision and effective time). All three proofs and a formal `supersession_records` entry must exist and remain valid at commit. Otherwise reject; if requests remain in flight, transition through Deprecated and drain first.
7. Deprecated → Superseded: First activate and keep the Admission Close Fence effective; formally close the compatibility window; while the fence remains effective, prove that every in-flight request has completed or reached an explicitly controlled abort terminal state and that the count is zero; Owner H+A record the replacement in a complete `supersession_records` entry including signatures, evidence, summary, and record-signature evidence.
8. Superseded → Archived: Read-only historical audit mapping, evidence-chain resolvability, and offline archive-integrity checks are all ready.

The other 28 cells are forbidden. No implicit transition, rollback, self-loop, ordinary shortcut around Deprecated, or reactivation from Archived is permitted. Concurrent version changes are serialized by a single decision lock. The Admission Close Fence and zero-in-flight proof belong to one auditable cutover protocol; if the fence fails or a concurrent new request invalidates the zero count, the cutover fails closed immediately.

## 4. Non-negotiable global invariants

- At most one global Canonical Current exists. `NOT_DECLARED` is valid and must never be filled by inference from the baseline.
- `Phase 1 Baseline=1.2.17` and `Canonical Current=NOT_DECLARED` validly coexist. The current policy keeps `phase1_baseline_declaration` at `bmcp.coc-jf10-unified-1.2.17` / `DECIDED`; `canonical_current_declaration` remains `NOT_DECLARED`, `artifact: null`, and `decision_reference: null`.
- Never disguise, alias, or infer the Baseline as Canonical Current. The Phase 1 baseline is not the “latest global default” by implication.
- Never infer Superseded solely from SemVer magnitude, filename, publication date, directory ordering, schema differences, or the existence of a newer artifact.
- `1.2.0–1.2.16` must not be automatically labelled Deprecated/Superseded/Archived by this specification. Their retirement scope, per-artifact successor, and effective date require a formal joint Owner H + Owner A ruling and an individual entry in YAML `supersession_records`. Until that ruling and valid records are committed, do not claim they are retired and do not fabricate records.
- `supersession_records` is necessary evidence for Superseded, not a record that can be generated from version ordering. Each record must satisfy the existing checker’s fields, signers, evidence references, digests, same-family and numerically newer-successor constraints. Protected families also require `equivalence_evidence_refs`.
- Superseded and Archived are independent: the former means explicitly replaced; the latter means terminal removal from runtime. They are not synonyms and cannot be inferred from one another.
- Do not insert logical lifecycle states into the existing registry `allowed_artifact_statuses` enum. If machine persistence for Deprecated or transition state is later required, approve a separate checker/schema/test evolution first and retain fail-closed behavior.

## 5. Four-class request disposition matrix

| Request class | Lifecycle state / condition | Disposition | Required record / prohibition |
|---|---|---|---|
| New request | Phase 1 Baseline | Deterministically admit after format and security validation, including when Canonical Current=NOT_DECLARED | Do not reject due to NOT_DECLARED; do not disguise Baseline as Canonical Current |
| New request | Declared Canonical Current | Deterministically admit after format and security validation | Exactly one global declaration |
| New request | Candidate / Superseded / Archived / Unknown | Default-Deny; ignore any grant and return `VERSION_DENIED` | Any non-active state or unknown version MUST ignore `legacy_compat_grant` and fail closed with `VERSION_DENIED`; no runtime admission |
| New request | Formally retired 1.2.0–1.2.16 | Fail-closed reject | “Formally retired” requires joint Owner H+A ruling and registry records; no retirement is presumed now |
| New request | Deprecated | Current runtime always fails closed (`VERSION_DENIED`); only after the §5.1 contract, independent validator/schema, and runtime enforcement are formally approved and enabled may a valid in-window grant admit the request with a warning audit | §5.1 defines fields, strict validation, revocation checks, and error codes (`GRANT_INVALID` / `GRANT_REVOCATION_UNAVAILABLE`); no independent validator is currently enabled, so no grant authorizes admission |
| New request | Deprecated without valid grant during window, or after cutoff/cutoff ruling | Fail-closed reject | No exceptions after cutoff |
| In-flight request | Deprecated | Existing request may complete or drain under control | Never silently discard; window-policy changes affect only later new requests |
| In-flight request | Candidate / Superseded / Archived | Fail-closed; these states cannot own runtime in-flight execution | Do not create or continue execution |
| In-flight request | Direct Canonical Current → Superseded | Commit only while fence effective, post-fence in-flight count is zero, formal supersession record exists, and compatibility window closure proof is valid | Any missing/invalid evidence or race rejects; drain through Deprecated if requests remain |
| Historical audit | Deprecated / Superseded / Archived / historical 1.2.0–1.2.16 | Read-only parsing and audit remain available | Preserve original version, evidence, and replacement mapping; never rewrite history |
| Recovery request | Recovery/replay bound to a historical version | Controlled replay under that record’s original version rules, or explicit rejection | Never silently rewrite an old record’s version; Superseded/Archived cannot execute at runtime |

### 5.1 Deprecated compatibility grant (`legacy_compat_grant`): minimum normative contract

This section defines a minimum normative contract for a possible future compatibility grant. It does not mean the current YAML or runtime implements the mechanism. Before any implementation is enabled, the schema, independent validator, runtime enforcement path, and tests must be separately approved. Do not add unapproved fields to the existing `version-release-policy.yaml`, and do not treat this section as current admission authority.

Each grant must be a structured, immutable, independently verifiable record containing at least:

| Field | Minimum constraint |
|---|---|
| `grant_id` | Non-empty, globally unique, immutable grant identifier; missing, malformed, or duplicate IDs are rejected. |
| `bound_version` | Exact binding to one canonical BMCP version identifier; it must equal the request version, with no prefix, range, or wildcard matching. |
| `target_scope` | Non-empty explicit scope reference binding at least the requester/consumer identity and permitted request class or operation; exact matching only, with no wildcard or runtime scope expansion. |
| `window_start_utc` | Grant issuance / window start as an RFC 3339 UTC timestamp with `Z`, satisfying `window_start_utc <= now_utc` (future issuance timestamps MUST be rejected). |
| `window_expiry_utc` | Grant-window expiry as an RFC 3339 UTC timestamp with `Z`, strictly later than `window_start_utc` and bounded by max TTL (`window_expiry_utc - window_start_utc <= policy_max_ttl`, where `policy_max_ttl <= 2592000` seconds / 30 days). The valid interval is `window_start_utc <= now_utc < window_expiry_utc`. |
| `revocation_epoch` | Monotonic unsigned integer (`u64`) verified against the #2915 & #3117 trust chain and authoritative `current_epoch`: requires `grant.revocation_epoch == current_epoch` and non-membership of `grant_id` in the authoritative revocation list; `revocation_epoch < current_epoch`, `revocation_epoch > current_epoch`, or a revoked `grant_id` MUST return `GRANT_INVALID`. |
| `dual_owner_approval` | Owner H and Owner A dual-owner approval reference verifiable against the #2915 & #3117 trust chain (registered trust-root key IDs, allowlisted signature algorithm, and shared decision reference); signers must be distinct and signatures must cover all grant fields; unknown keys, algorithm downgrade, or signature failure MUST be rejected. |
| `audit_warning_code` | Fixed normative code `BMCP_DEPRECATED_LEGACY_COMPAT_ADMITTED`; it cannot be selected or overridden by the requester and must be recorded for every successful admission. |

Once separately approved and enabled, the independent validator MUST reject missing or unknown fields, duplicate `grant_id`, inexact version or scope matches, malformed or unordered timestamps, future `window_start_utc`, TTL exceeding `policy_max_ttl`, requests outside the window, missing/invalid/unknown-key/mismatched dual-owner approvals, revoked grants or mismatched `revocation_epoch`, and a mismatched warning code, deterministically returning `GRANT_INVALID`. Whenever the authoritative revocation list is unreachable or stale, or the signing trust-root state cannot be resolved, the validator MUST fail closed with `GRANT_REVOCATION_UNAVAILABLE`. Validation must use a trusted UTC clock at the new-request admission linearization point. A requester-supplied grant assertion, historical audit record, or cached expired validation result is never sufficient for admission.

| Decision case | Normative outcome (only after the independent validator and runtime enforcement are separately approved and enabled) |
|---|---|
| Within the window, a grant exists and all fields, signatures, version, scope, and revocation checks validate | Admit only the exact authorized scope and record `audit_warning_code`, `grant_id`, request identity, version, scope, and decision time in the same admission decision. |
| Within the window, no grant exists or any field/TTL/version/scope/signature/revocation-epoch check fails | Fail closed with `GRANT_INVALID`; never fall back to ordinary Deprecated admission. |
| Authoritative revocation list unreachable/stale or trust-root key state unresolvable | Fail closed with `GRANT_REVOCATION_UNAVAILABLE`; never admit using stale cached state. |
| Outside the window (before `window_start_utc` or at/after `window_expiry_utc`) | Fail closed with `GRANT_INVALID`; no grace period, automatic renewal, or retroactive approval. |
| Current runtime (independent validator/schema/runtime enforcement not approved or not enabled) | Fail closed with `VERSION_DENIED` for every Deprecated new request, whether or not it carries a grant that appears valid. |

Accordingly, the current policy YAML/checker does not define or validate `legacy_compat_grant`, and no independent validator or corresponding runtime enforcement is currently enabled. The current runtime must therefore fail closed in all cases. The first three future decision cases do not claim present capability and do not authorize creating grants based only on these documented fields.

#### 5.1.1 Closed `legacy_compat_grant` Schema Contract (JSON Schema Draft 2020-12, Issue #3145 / #3122)

Any future independent validator MUST validate with `format-assertion` enabled against the following closed Draft 2020-12 schema, enforce strict RFC3339 UTC timestamp parsing for `window_start_utc` / `window_expiry_utc` and strict `YYYY-MM-DD` calendar date parsing for `signed_on` (failing closed on malformed or non-UTC values), and additionally enforce `window_start_utc <= now_utc`, `window_expiry_utc > window_start_utc`, `window_expiry_utc - window_start_utc <= policy_max_ttl` (`policy_max_ttl <= 2592000` seconds / 30 days), `revocation_epoch == current_epoch`, and strictly distinct signer `identity` values fail-closed, and MUST NOT add unapproved top-level keys to `version-release-policy.yaml`; all Deprecated new requests remain fail-closed (`VERSION_DENIED`) until validator and runtime enforcement are ratified and enabled:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://aimba.local/schemas/bmcp.legacy-compat-grant-1.0.0.schema.json",
  "type": "object",
  "additionalProperties": false,
  "required": ["grant_id", "bound_version", "target_scope", "window_start_utc", "window_expiry_utc", "revocation_epoch", "dual_owner_approval", "audit_warning_code"],
  "properties": {
    "grant_id": { "type": "string", "minLength": 1 },
    "bound_version": { "type": "string", "pattern": "^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$" },
    "target_scope": {
      "type": "object", "additionalProperties": false, "required": ["consumer_identity", "allowed_operations"],
      "properties": { "consumer_identity": { "type": "string", "minLength": 1 }, "allowed_operations": { "type": "array", "minItems": 1, "uniqueItems": true, "items": { "type": "string", "minLength": 1 } } }
    },
    "window_start_utc": { "type": "string", "format": "date-time", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]+)?Z$" },
    "window_expiry_utc": { "type": "string", "format": "date-time", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]+)?Z$" },
    "revocation_epoch": { "type": "integer", "minimum": 0 },
    "dual_owner_approval": {
      "type": "object", "additionalProperties": false, "required": ["decision_reference", "signers"],
      "properties": {
        "decision_reference": { "type": "string", "minLength": 1 },
        "signers": {
          "type": "array", "minItems": 2, "maxItems": 2,
          "allOf": [{ "contains": { "required": ["role"], "properties": { "role": { "const": "H_OWNER" } } } }, { "contains": { "required": ["role"], "properties": { "role": { "const": "ARCHITECTURE_OWNER" } } } }],
          "items": { "type": "object", "additionalProperties": false, "required": ["role", "identity", "signed_on", "signature_ref"], "properties": { "role": { "enum": ["H_OWNER", "ARCHITECTURE_OWNER"] }, "identity": { "type": "string", "minLength": 1 }, "signed_on": { "type": "string", "format": "date", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$" }, "signature_ref": { "type": "string", "minLength": 1 } } }
        }
      }
    },
    "audit_warning_code": { "const": "BMCP_DEPRECATED_LEGACY_COMPAT_ADMITTED" }
  }
}
```

### 5.2 Deterministic Negative Fail-Closed Test Vectors

| Vector ID | Target Version State | Input Condition | Expected Deterministic Error Code |
|---|---|---|---|
| `V-VL-01` | `Candidate` | New request without grant or carrying any syntactically valid grant | `VERSION_DENIED` |
| `V-VL-02` | `Superseded` | New request without grant or carrying any syntactically valid grant | `VERSION_DENIED` |
| `V-VL-03` | `Archived` | New request without grant or carrying any syntactically valid grant | `VERSION_DENIED` |
| `V-VL-04` | `Unknown` | Unregistered protocol version, without grant or carrying any grant | `VERSION_DENIED` |
| `V-VL-05` | `Deprecated` | Missing required field, `bound_version`/`target_scope` mismatch, `window_start_utc > now_utc`, `window_expiry_utc <= now_utc`, or TTL exceeding `policy_max_ttl` | `GRANT_INVALID` |
| `V-VL-06` | `Deprecated` | `revocation_epoch != current_epoch`, `grant_id` on authoritative revocation list, or `dual_owner_approval` signature verification failure / unknown key | `GRANT_INVALID` |
| `V-VL-07` | `Deprecated` | Authoritative revocation list unreachable or stale (past freshness window) | `GRANT_REVOCATION_UNAVAILABLE` |
| `V-VL-08` | `Deprecated` | Signing trust-root / key-state service unreachable or indeterminate | `GRANT_REVOCATION_UNAVAILABLE` |

## 6. Minimum downstream compatibility obligations for 04/05/06

| Downstream domain | Existing relevant carrier (verified at baseline) | Minimum obligation | Explicitly not owned |
|---|---|---|---|
| 04 Memory Compiler | `phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md` (BMCP 1.2.17 producer contract) | Consult authoritative registration/lifecycle decision before producing or publishing; send new requests only under Baseline or declared Canonical Current; all Deprecated new requests currently fail closed; only a valid §5.1 grant may be used after validator/schema/runtime enforcement are formally approved and enabled; fail closed for Candidate/Superseded/Archived and formally retired versions; never infer replacement from version numbers | No wire codec definition, no Canonical Current decision, no historical-retirement signature |
| 05 Memory Runtime | `runtime-overview.md` decision-status section; `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` | Distinguish Baseline from Canonical Current at admission/activation/retrieval; accept valid Baseline when NOT_DECLARED; apply consistent Deprecated grant/cutoff and Superseded/Archived runtime rejection | Do not promote Baseline to global current; do not extend ForgetFence semantics |
| 06 Memory Context | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` and `context-version-contract-convergence.md` | Preserve BMCP protocol-version identity when consuming messages; retain original version binding for historical audit/recovery; never conflate BMCP lifecycle with ContextVersion; runtime accepts only Baseline/declared Canonical Current and valid Deprecated-grant requests | Do not change ContextVersion rules; do not implement ForgetFence Bug-07 |

These are minimum downstream-consumer obligations, not claims that code or runtime behavior is implemented. 04/05/06 must refer to this document and `version-release-policy.yaml`, not copy a second state machine or infer version status independently. Owners E/F/G own consumption within their domains; Owner H maintains protocol authority; Owner A jointly signs decisions that require dual approval.

## 7. Phase 1 acceptance A6-1 through A6-4

| Acceptance | Recorded definition / pass condition | Fail-closed condition |
|---|---|---|
| A6-1 Independent six-state definitions | §2 defines all six states separately, especially Superseded vs Archived | Merge those states or conflate Baseline/Canonical Current |
| A6-2 36-cell transition matrix | §3 contains the complete 6×6 table, all eight allowed transitions with one explicit precondition each, all 28 forbidden cells, and Default-Deny | Any undefined cell, unconditional allow, bypass of Deprecated, missing fence/zero-in-flight/supersession/window-closure proof, duplicate Canonical Current, version-number retirement, or Archived rollback |
| A6-3 NOT_DECLARED and coexistence | §4 explicitly permits Baseline=1.2.17 with Canonical Current=NOT_DECLARED and forbids impersonation | Reject valid Baseline or implicitly declare Canonical Current |
| A6-4 Four request classes and race | §5 covers new, in-flight, historical-audit, and recovery requests; §5.1 specifies grant ID/version/scope/UTC window/dual Owner H+A approval/warning code and the valid-in-window admit+warn, in-window no-grant reject, and outside-window reject outcomes; current validator/runtime remains disabled and rejects all | Missing fields/signatures, version/scope mismatch, revocation, invalid/out-of-window time, no grant, disabled validator, or missing warning audit must never permit admission |

## 8. Verification and non-goals

This documentation change does not modify `scripts/ci/**`, `crates/**`, Rust protocol codecs, or the BMCP checker. The actual workflow is named `BMCP conformance canary` (`.github/workflows/bmcp-conformance.yml`), and its job is named `BMCP conformance suite (canary)`; it invokes `08-bmcp-protocol/scripts/check_version_release_policy.py`, `08-bmcp-protocol/tests/test_version_release_policy.py`, and `python3 -m unittest discover -s 08-bmcp-protocol/tests/conformance`. The policy checker strictly parses JSON-compatible YAML, rejects duplicate keys, enforces closed top-level/nested key sets, checks registry-to-disk schema alignment, dual signatures, evidence references, SHA-256, and supersession structure. This change preserves the existing YAML fields and value shapes. Whether the full suite passes must be established by actual CI results.

Non-goals: do not declare a Canonical Current; do not decide the specific retirement relationships for `1.2.0–1.2.16`; do not touch ForgetFence Bug-07, cryptographic-signature closure Bug-09, or ContextVersion Bug-05; do not claim production implementation, host production exercise, or cryptographic verification.
