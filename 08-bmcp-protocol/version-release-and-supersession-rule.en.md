---
document_metadata:
  domain: "protocol"
  role: "normative-standard"
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approval_applicability: "Not-Applicable-To-Current-Version"
      approved_version:
        scheme: "content-hash"
        value: "7396d860a697584755fdfb167c6c7a7d33bf631bb1fce8052d745162f4e4e461"
      approval_scope:
        type: "Full-document"
    evidence_verification:
      verification_status: "Unverified"
      last_verification_note: "H Owner and Architecture Owner dual-sign design-stage approval completed 2026-12-02; OWNER_RULING_20261201#2 governs the 1.2.17 baseline; implementation and checker verification remain Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Candidate"
    canonical_scope_id: "protocol/version-release-and-supersession"
    canonical_conflict_status: "None"
    normative_status: "Informative"
---

# BMCP Version Release and Supersession Rule

> **Lifecycle authority update (Issue #2912):** The four values below describe the existing machine-checked artifact-registry status, not the complete BMCP lifecycle. The six independent lifecycle states, transition matrix, and request disposition are normatively defined in [BMCP Protocol Version Lifecycle State Machine](version-lifecycle-state-machine.md). Where the older shorthand is ambiguous, the six-state specification governs; the YAML registry schema remains closed and is not extended by this note.


## 1. Purpose and Scope

This rule defines version ordering, release status, authoritative decision references, dual-signature requirements, and supersession conditions for BMCP schema artifacts. Its purpose is to make protocol-baseline status independently and reproducibly auditable from the repository policy and on-disk artifacts, while failing closed when evidence is incomplete or status is inconsistent.

This rule applies to BMCP schema artifacts registered under `08-bmcp-protocol/schemas/`. The sole `DECIDED` Phase 1 protocol baseline is `bmcp.coc-jf10-unified-1.2.17`, corresponding to external Owner ruling items `#2186`, `#2062`, and `#1999`, with its basis registered under the symbolic reference `OWNER_RULING_20261202#16` (continuing `OWNER_RULING_20261201#2`); the global `Canonical Current` slot remains explicitly `NOT_DECLARED`.

This rule does not treat the numerically highest version as automatically authoritative. An artifact without a valid decision reference and complete dual-signature records must not be marked `DECIDED`.

## 2. Authority and Audit Boundary

The authoritative inputs for decisions under this rule are limited to:

1. Artifact registrations, statuses, decision-reference registrations, signatories, and supersession records in `version-release-policy.yaml`;
2. Actual schema artifact files under `schemas/`, including their `$id` values and exact file bytes.

**`protocol-index.md` is not an authoritative source for this rule.** The checker for this rule must not read, parse, or depend on `protocol-index.md`, and this rule does not modify that index. Index state is maintained independently by the workstream associated with `#2062` / `#1999`; this rule validates only consistency between the policy and on-disk facts under `schemas/`.

An external ruling document may reside outside the repository. The policy does not require copying that document into the repository and must not fabricate an in-repository path for it. External rulings are referenced symbolically through `decision_reference`; the top-level `decision_references` registry in the policy provides an audit summary that remains understandable without access to the external file.

## 3. Version Ordering and Artifact Identity

### 3.1 Numeric Semantic-Version Ordering

BMCP artifact versions use three-part semantic versions: `MAJOR.MINOR.PATCH`. Versions must be parsed into three non-negative integers and compared numerically as `(MAJOR, MINOR, PATCH)` tuples.

Lexicographic string comparison is prohibited. For example, `1.0.10` must compare greater than `1.0.9`.

Registered versions within a family must be in numeric ascending order, and registered patch sequences must be contiguous under this rule. Duplicate versions, descending order, or patch gaps must fail validation. Authority must never be inferred from filename sorting, directory enumeration order, or the highest observed version.

### 3.2 Filename and `$id`

Each artifact must have a unique registered `family`, `version`, `filename`, and exact `schema_id` in the policy. The checker must confirm that:

- Every policy-registered file exists under `schemas/`;
- Every managed schema file under `schemas/` is registered, with no unknown artifact;
- The family and version parsed from the filename match the registered values;
- The file is valid JSON and its `$id` exactly matches the registered `schema_id`.

Filenames may contain an identity suffix after the version. The suffix does not determine the `$id`. For example, the two existing `bmcp.applied-ack` artifacts have distinct filename suffixes and separately registered `$id` values. The `$id` of `bmcp.applied-delivery-evidence-1.0.0.schema.json` is also validated against its actual registered value; it must not be derived or rewritten from a generic `$id` template.

### 3.3 Registered Baseline

The highest registered version of `bmcp.coc-jf10-unified` is `1.2.17`. It is not a baseline merely because it is the highest version; its `DECIDED` status comes from the Owner ruling reference and the H Owner / Architecture Owner dual signatures registered by this rule.

## 4. Status Model and Decision Order

Every registered artifact must declare a status explicitly. The allowed statuses are:

- `CANDIDATE`: a candidate version that has not met the requirements for `DECIDED`;
- `DECIDED`: a protocol decision version confirmed by a valid authoritative decision reference and complete dual signatures;
- `SUPERSEDED`: an artifact explicitly replaced by a valid signed supersession record;
- `ARCHIVED`: an archived artifact; this does not automatically establish a replacement relationship or imply that it was once the current baseline.

### 4.1 Status Evaluation Priority

The checker evaluates final status in this order:

1. **Evaluate `SUPERSEDED` first**: if a valid supersession record targets the artifact, its final status is `SUPERSEDED`, taking priority over its former `DECIDED` status.
2. **Evaluate `DECIDED` next**: an artifact may be `DECIDED` only if it has a valid, registered `decision_reference` and complete signatures from both H Owner and Architecture Owner.
3. **Otherwise evaluate as `CANDIDATE`**: without a valid `decision_reference`, an artifact can only be `CANDIDATE`. Version number, filename, commit history, or unilateral approval cannot promote it to `DECIDED`.
4. `ARCHIVED` must be declared explicitly. Archiving cannot replace supersession evidence or bypass the decision-reference and dual-signature requirements.

### 4.2 Status Decision Table

| Policy declaration and evidence | Result | Rule |
|---|---|---|
| `DECIDED` + valid `decision_reference` + H Owner and Architecture Owner dual signatures | **PASS** | Authoritative decision requirements are met |
| `DECIDED` with no `decision_reference` | **FAIL** | No artifact may be `DECIDED` without an authoritative ruling reference |
| `DECIDED` with incomplete signatories or an incomplete signature record | **FAIL** | Both required signatory roles and their signature evidence are mandatory |
| Status not declared | **FAIL** | Every registered artifact must have an explicit status |

A valid supersession record is an independent status-priority condition: when the requirements in Section 6 are met, the old artifact's final status is `SUPERSEDED`, even if it was previously `DECIDED`.

## 5. Authoritative Decision References and Dual Signatures

### 5.1 `decision_reference` Format

A `decision_reference` must match this format:

`OWNER_RULING_<YYYYMMDD>#<n>`

For example: `OWNER_RULING_20261201#2`.

This value is a symbolic reference, not a repository path. The referenced Owner ruling document may reside outside the repository. The policy's `decision_references` registry must provide the following for every symbolic reference in use:

- Symbolic ID;
- Ruling name;
- Ruling date;
- Applicable scope;
- A one-sentence statement of the ruling basis.

The reference must exist in the registry, and its date, identifier format, and applicable scope must match the artifact's decision scope. An unregistered reference, malformed reference, or scope mismatch is invalid.

### 5.2 Required Signatories

A `DECIDED` artifact must have two distinct signatory-role records:

- `H_OWNER`: H Owner;
- `ARCHITECTURE_OWNER`: Architecture Owner.

Each signatory record must contain an explicit role, signer identity, signing date, and signature-evidence reference. The same role cannot be used twice to satisfy both requirements. The registered signature evidence must be associated with the corresponding `decision_reference`.

### 5.3 Current Phase 1 Decision

The sole `DECIDED` Phase 1 protocol baseline is:

- Artifact: `bmcp.coc-jf10-unified-1.2.17`;
- `decision_reference`: `OWNER_RULING_20261202#16` (continuing `OWNER_RULING_20261201#2`);
- Global `Canonical Current`: `NOT_DECLARED`;
- Associated work items: `#2186`, `#2062`, `#1999`, `#3366`;
- Required signatories: H Owner and Architecture Owner.

No other artifact may become `DECIDED` merely because it belongs to the same family, has a lower version, or has been used historically.

## 6. Supersession

### 6.1 Triggered Only by an Explicit Signed Record

A higher version number, later publication date, similar filename, schema-content change, or newly written artifact does not independently trigger supersession.

Every supersession record must contain at least:

- A unique record ID;
- The artifact being replaced and its successor;
- Signing date;
- Decision-evidence references;
- A summary of the content change;
- SHA-256 content digests for the old artifact and successor;
- Dual-signature records from H Owner and Architecture Owner;
- A signature-evidence reference for the record itself.

The checker must confirm that both artifacts are registered and exist, belong to the same family, have distinct identities, and that the successor has a numerically higher version. Both digests must match the exact bytes of the files on disk. Missing evidence, incomplete signatories, digest mismatch, or nonexistent artifact references invalidate the supersession and must fail validation.

### 6.2 Equivalence-Sensitive Protected Families

The following families must not be treated as semantically equivalent or automatically superseded merely because their versions increase:

- `bmcp.recovery-cutoff`
- `bmcp.recovery-join`
- `bmcp.i-owner-snapshot-attestation`

Supersession of these families requires an explicit equivalence/migration review evidence reference, in addition to all dual-signature and digest requirements in this section. No replacement relationship may be established without that evidence.

### 6.3 Status When No Record Exists

Without a valid supersession record, the checker must not infer that an artifact is `SUPERSEDED`. An artifact without an authoritative decision remains `CANDIDATE`; an artifact with an authoritative decision remains `DECIDED` until a valid supersession record or an explicit archive status applies.

## 7. Phase 1 Freeze Scope and Phase 2 Evolution

The sole `DECIDED` Phase 1 baseline is locked at BMCP `1.2.17`. All `1.3.0` features beyond the `1.2.17` baseline scope are classified as `Phase-2` candidate evolution.

The policy expresses the `1.3.0` feature candidates in a separate phase-scope declaration. It does not represent a `1.3.0` file that does not yet exist under `schemas/` as a registered artifact. Such features must be marked `CANDIDATE`, carry `phase: "Phase-2"`, and explicitly set `phase_1_blocking: false`.

Phase 2 candidate features must not block Phase 1 baseline freeze, merge, or acceptance. If actual `1.3.0` schema artifacts are published in the future, their real filenames, versions, and `$id` values must first be registered and then subjected to the complete on-disk checks in this rule. Publication alone still does not make them `DECIDED`.

## 8. Checker Behavior and Failure Conditions

The checker reads only this policy file and on-disk artifacts under `schemas/`. It must not read `protocol-index.md`. The checker must use the Python standard library for parsing and validation of the JSON-compatible YAML policy; PyYAML and other third-party dependencies are not required.

The policy uses a JSON-compatible YAML subset. JSON is valid YAML; this rule intentionally restricts the policy format to content that the standard-library `json` parser can validate strictly. Duplicate keys, invalid JSON, missing required keys, unknown fields, type errors, and invalid enum values must fail closed and must not be silently ignored.

At minimum, the following conditions must fail:

- Unknown on-disk artifacts or missing policy-registered artifacts;
- Duplicate versions, numeric ordering violations, or patch gaps;
- Filename family/version mismatches;
- Invalid schema JSON or `$id` mismatch;
- An artifact with no declared status;
- `DECIDED` without a valid decision reference or complete dual signatures;
- An unregistered decision reference or scope mismatch;
- Supersession referencing nonexistent artifacts, incomplete signatures, or mismatched digests;
- Missing equivalence-review evidence for a protected family;
- Duplicate policy keys, unknown fields, or structural errors.

The checker must not automatically repair the policy, rewrite schemas, modify the index, or infer signatures. A passing check means that structure, registrations, evidence references, and content digests satisfy this rule. Unless a separate cryptographic verification process is provided, structural validation must not be described as completed cryptographic signature verification.

## 9. Current Decision Summary

| Item | Current value |
|---|---|
| Sole `DECIDED` Phase 1 baseline | `bmcp.coc-jf10-unified-1.2.17` |
| Global `Canonical Current` | `NOT_DECLARED` |
| Decision reference | `OWNER_RULING_20261202#16` (and `OWNER_RULING_20261201#2`) |
| Associated work items | `#2186`, `#2062`, `#1999`, `#3366` |
| Dual-signature roles | H Owner, Architecture Owner |
| `1.3.0` features | `CANDIDATE`, `Phase-2` |
| Do `1.3.0` features block Phase 1? | No |
| Supersession | Triggered only by a valid signed record |
| Historical retirement (`1.2.0–1.2.16`) | Never auto-classified as `Deprecated`/`Superseded`/`Archived`; active `version-lifecycle-state-machine.md` §3 6x6 matrix prohibits direct `Candidate -> Archived`; Issue `#3366` `archival_records`/per-artifact `sha256` proposal awaits post-`#3184` coordinated state-machine amendment and `check_version_release_policy.py` upgrade |
| Index authority | `protocol-index.md` is not an input to this rule |

## 10. Unified Cryptographic Verification Foundation, Historical Archival, and `1.2.17 -> 1.3.0` Promotion Gate (Issue #3366 / PG2-03)

1. **Outer Signing Envelope and TUF Dual-Role Trust Root**: Repository-wide BMCP protocol artifacts standardize on the `DSSE-v1` + `DSSEv1-PAE` + `RFC 8785 JCS` outer signing envelope anchored to `TUF-ROOT-METADATA-V1` dual-role quorum (`H_OWNER` + `ARCHITECTURE_OWNER`). Allowed algorithms are `Ed25519` (RFC 8032, preferred) and `ECDSA-P256-SHA256`; `none`, `RSA-PKCS1v1.5`, `SHA-1`, and `Ed25519ph` are explicitly prohibited. `AUTHORITY_SCOPE` and `KEY_SCOPE` are revoked independently, key rotation uses a `30`-day overlap window, maximum clock skew is `300s`, and offline verification bundles align with Sigstore Bundle semantics; any verification failure, indeterminate result, unavailable verification service, or missing metadata fails closed (`DENY`). This outer envelope is reused by `PG2-06` (in-toto Statement v1) and maintains zero-cycle layering with `PG2-04` (SCITT transparency receipts) and `PG2-05` (runtime delegation trust chain).
2. **Artifact Digest Pinning, Historical Retirement Boundary, and Cross-PR Sequencing**: Under the target specification, every registered artifact in `version-release-policy.yaml` (all 32 registered artifacts including `1.2.17`) MUST pin its measured lowercase `sha256` digest computed from exact on-disk file bytes once the registry schema upgrade is activated; for historical pre-baseline `CANDIDATE` artifacts (`1.2.0–1.2.16`), per `version-lifecycle-state-machine.md` §3–§4 (lines 67, 85, 93), the active 6x6 matrix strictly prohibits direct `Candidate -> Archived` and forbids auto-classifying `1.2.0–1.2.16` as `Deprecated`, `Superseded`, or `Archived`, so any retirement disposition requires formal Owner H + Owner A joint adjudication while strictly preserving the closed 4-value `allowed_artifact_statuses` enum (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`) without fabricating `Superseded` records. **Cross-PR Activation and Zero-Collision Boundaries**: (a) Because in-flight PR `#3184` is still open and the active CI validator `08-bmcp-protocol/scripts/check_version_release_policy.py` strictly rejects undeclared top-level `archival_records` and per-artifact `sha256` keys (and Issue `#3366` forbids modifying Python CI scripts in this pure-spec PR), `version-release-policy.yaml` retains its current closed schema and `cryptographic_verification: NOT_IMPLEMENTED` status until a coordinated post-`#3184` PR jointly amends `version-lifecycle-state-machine.md`, upgrades the validator, and activates the registry entries; (b) `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (§7/§9), referenced by Issue `#3366`, is exclusively modified by in-flight OPEN PR `#3597`, so this PR intentionally leaves it untouched to maintain zero merge collision and sequences its authority/key-separation closure after `#3597` merges.
3. **`1.2.17 -> 1.3.0` Anti-Silent-Downgrade Promotion Gate**: Promotion of `1.3.0` and subsequent versions MUST enforce `JSON Schema Draft 2020-12` with `unevaluatedProperties: false` and explicitly preserve the three version axes established in `#3184` (`schema_artifact_revision`, `schema_version`, `protocol_version`), forbidding silent downgrade or cross-axis conflation.
