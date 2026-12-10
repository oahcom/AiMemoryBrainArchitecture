---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate Pure-Arch companion contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-163; candidate Pure-Arch companion contract; no normative Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Verified 1:1 parity against 09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md@8199b75773398ab033010252bb645d8a62307aad."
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
    canonical_scope: "SEC14-04 partial-scope projection domain-separated JCS digest, full-page pre-emission filtering, stateless AEAD cursor, and existence/timing/MIA side-channel defense contract"
    canonical_scope_id: "security-governance/partial-scope-projection-digest-and-side-channel-defense-contract"
    canonical_scope_keywords:
      - "partial-scope-projection"
      - "jcs-digest"
      - "aead-cursor"
      - "side-channel"
      - "sec14-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
---

# Partial-Scope Projection Domain-Separated Digest and Side-Channel Defense Contract (SEC14-04)

- Source: [Normative source specification](../../../09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- Source revision: 8199b75773398ab033010252bb645d8a62307aad

> **Candidate Pure-Arch Companion Contract**: Pending Owner adjudication. Preserves invariants `I-01`–`I-24` (zero `I-25`, zero `crates/**`).

## 1. Scope, Baseline Anchors, and Zero-Collision Boundary

This Pure-Arch companion contract closes the `SEC14-04` authorization-leakage and side-channel gaps tracked by Issue `#3407` (Parent Umbrella `#1872`, invariants `I-13`, `I-23`, `I-24`). It strictly preserves the 24 frozen architectural invariants (`I-01`–`I-24`), adds zero new invariant IDs, and makes zero changes to `crates/**`.

- **Anchored upstream baseline**: `09-security-governance/partial-scope-projection-addendum.md` (L51–85) and `09-security-governance/scope-and-revocation-policy.md` (L92–110).
- **Zero-collision boundary**: Upstream hotspot files are deferred for mechanical folding after concurrent PRs merge; this standalone companion contract is 100% file-disjoint from all open PRs.
- **Primary owners**: Owner I (Lead) + Owner F (runtime retrieval pagination) + Owner B (projection envelope model) + Owner G (context projection).

## 2. Threat Model and Side-Channel Surface (OWASP API1 / API3)

1. **Canonical digest oracle**: Reusing canonical `memory_version_id` or full `content_digest` allows low-privilege callers to infer edits or existence of unauthorized fields/scopes.
2. **Post-filtering short-page and count leak**: Paginating before authorization filtering yields short pages (`len(items) < page_size`) or exposes `total_count` / `filtered_count`, leaking exact counts of hidden confidential records.
3. **Cursor tampering and cross-principal replay**: Plaintext or predictable pagination cursors enable boundary probing and cross-principal replay.
4. **Existence, timing, and budget-truncation side channels**: `403` vs `404` response shape divergence (CWE-204), timing skew between unauthorized and nonexistent paths (CWE-208), and context-budget truncation Membership Inference Attacks (BudgetLeak MIA).

## 3. Field-Level Normative Contracts

### 3.1 `ScopedProjectionEnvelope` and Effective Scope Intersection

- **Effective Scope Rule (`I-13`)**: `effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector`. Client selectors MUST ONLY narrow and NEVER amplify authoritative principal scopes.
- **Required fields**:
  - `is_canonical`: constant `false` (prohibits masquerading as a canonical full view).
  - `projection_id`: opaque per-projection identifier.
  - `projection_digest`: domain-separated RFC 8785 JCS digest (§3.2).
  - `items[]`: authorized projected items only.
  - `next_cursor`: optional opaque stateless AEAD cursor (§3.3).
- **Strictly Forbidden Plaintext Output Fields**: `memory_version_id`, canonical full `content_digest`, `total_count`, `filtered_count`, `redacted_count`, `hidden_ref_count`. Presence of any forbidden field in a projection payload is a hard contract violation.

### 3.2 Domain-Separated Projection Digest (RFC 8785 JCS)

```text
projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1
" || JCS(authorized_subset)))
```

- **Pre-serialization pruning**: Prior to RFC 8785 JCS canonicalization, `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` MUST be strictly pruned to the **authorized visible subset only** and deterministically sorted lexicographically. Mutations to unauthorized scopes or unauthorized references MUST leave `projection_digest` bit-for-bit identical.

### 3.3 Pre-Emission Filtering Full-Page Invariant & Stateless Fixed-Length AEAD Cursor

- **Full-Page Invariant**: Authorization filtering MUST be pushed down prior to pagination/emission. Whenever unauthorized records exist alongside remaining authorized records, every non-terminal page MUST satisfy `len(items) == page_size` (zero filtering-induced short pages).
- **Stateless Fixed-Length AEAD Cursor**: `next_cursor` MUST be a fixed-length padded AEAD ciphertext whose Associated Authenticated Data (AAD) binds all 5 dimensions:
  `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`.
  Any tampered, expired-epoch, cross-scope, or cross-principal cursor MUST be rejected uniformly without differentiated oracle errors.

### 3.4 Uniform Response Shape & Quantitative Side-Channel Bounds

| Defense Axis | Normative Requirement |
| --- | --- |
| Existence Oracle (CWE-204) | Unauthorized single-object lookup and nonexistent object lookup MUST return indistinguishable `404` responses; list queries return empty sets `[]`. |
| Timing Side Channel (CWE-208) | Constant-shape verification path; DudeCT statistical test Welch's `\|t\| < 4.5` between unauthorized and nonexistent paths. |
| BudgetLeak MIA | Red-team membership inference ROC AUC MUST remain `<= 0.52` (indistinguishable from random chance). |

## 4. Falsifiable Red-Team Acceptance Gates (`GATE-SEC-PROJ-01..06`)

| Gate ID | Verification Scenario | Pass Criterion |
| --- | --- | --- |
| `GATE-SEC-PROJ-01` | Static/dynamic payload scan of projection responses | Zero occurrences of `memory_version_id`, `content_digest`, `total_count`, `filtered_count`, `redacted_count`, `hidden_ref_count`; `is_canonical == false` |
| `GATE-SEC-PROJ-02` | Mutate unauthorized scope fields or invisible `provenance_refs` | Low-privilege `projection_digest` remains bit-for-bit unchanged |
| `GATE-SEC-PROJ-03` | Paginate over a dataset with 90% unauthorized records | Every non-terminal page satisfies `len(items) == page_size` with zero count leakage |
| `GATE-SEC-PROJ-04` | Replay principal A's `next_cursor` as principal B or flip 1 bit | 100% uniform rejection with zero differentiated error oracle |
| `GATE-SEC-PROJ-05` | Statistical existence, timing, and BudgetLeak MIA suite | Uniform `404`/empty-set shape, Welch's `\|t\| < 4.5`, MIA ROC AUC `<= 0.52` |
| `GATE-SEC-PROJ-06` | Bilingual parity audit across root, `docs/en`, and `docs/zh-CN` | 100% alignment on digest formula, 5D AAD fields, and statistical bounds (`I-23`/`I-24`) |

## 5. Authoritative References

- OWASP API1:2023 (Broken Object Level Authorization) & API3:2023 (Broken Object Property Level Authorization)
- RFC 8785 (JSON Canonicalization Scheme — JCS)
- CWE-204 (Observable Response Discrepancy) & CWE-208 (Observable Timing Discrepancy)
