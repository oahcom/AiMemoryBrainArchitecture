---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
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
    canonical_scope: "Governance: Pre-Approved Full-Owner Fast-Track Auto-Merge and Release-Train Strict-Review Exemption Contract"
    canonical_scope_id: "architecture/release-fast-track-preapproval-contract"
    canonical_scope_keywords:
      - release-train
      - fast-track
      - owner-ack
      - receipt
      - fail-closed
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/release-fast-track-preapproval-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/release-fast-track-preapproval-contract.md"
---

# Release Fast-Track Pre-Approval & Train Strict-Review Exemption Contract

- Source: [00-governance/release-fast-track-preapproval-contract.md](../../../00-governance/release-fast-track-preapproval-contract.md)
- Source revision: 19f8720ef82ae56518b5ef8cd1c32540a149b6e5

- **Document ID**: `GOV-RT-FT-001`
- **Version**: `1.0.0`
- **Status**: `DRAFT / Normative Candidate` (Pending Owner A & Owner I Ratification)
- **Parent Umbrella**: `#3855`
- **Tracking Issue**: `#3856`
- **Aligned Contracts**: `#3401` (Three-Layer Release Train State Machine & Review Evidence), `#3423` (Approval Expiry, Reapproval Severity Matrix & Human/Machine Attestation Separation), `#2829` (Mandatory PR–Issue Binding & Lifecycle Sync)
- **Baseline Anchor**: `origin/release/2026-12-10` @ `88ec0983d2d39b085fe346dda07566c610d26a84`
- **Machine-Readable Schemas (Draft 2020-12)**:
  - `scripts/ci/fast_track/schemas/owner_ack.v1.schema.json` (`<!-- AIMBA_OWNER_ACK {...} -->`)
  - `scripts/ci/fast_track/schemas/fast_track_ack_verdict.v1.schema.json` (`fast_track_ack_verdict.v1`)
  - `scripts/ci/fast_track/schemas/fast_track_receipt.v1.schema.json` (`aimba.fast_track.receipt.v1`)

---

## 1. Scope, Authority & Single-Source Alignment

This English mirror reflects the normative source specification in `00-governance/release-fast-track-preapproval-contract.md`, establishing the single authoritative, machine-verifiable, Fail-Closed contract for the **Pre-Approved Full-Owner Fast-Track** workflow in `oahcom/AiMemoryBrainArchitecture`:

1. **Deterministic Full-Owner Resolution & Pre-Merge ACK Validation** (`PR -> release/YYYY-MM-DD`, implemented by `#3857` in `scripts/ci/fast_track/path_owner_resolver.py` and `scripts/ci/fast_track/owner_ack_validator.py`);
2. **Controlled Serial Auto-Merge & Cryptographic Receipt Signing** (`PR -> release/YYYY-MM-DD`, implemented by `#3858` in `scripts/ci/fast_track/receipt_signer.py` and the serial automerge workflow);
3. **Per-Commit Release-Train Exemption Verification** (`release/YYYY-MM-DD -> main`, implemented by `#3859` in `scripts/ci/fast_track/train_commit_verifier.py`);
4. **Incremental Compatibility & Agent Guidance** (implemented by `#3861`).

### 1.1 Zero-Conflict Layering with Existing Governance

- **With `#3401` (Release Train & Review Evidence)**: Preserves the unidirectional three-layer train (`Topic PR -> release/YYYY-MM-DD -> main`), the `Asia/Shanghai (UTC+08:00)` 1-CST-day rolling window, exact 40-char SHA binding, and the `--admin` prohibition. Crucially, `AIMBA_OWNER_ACK.head_sha` and `aimba.fast_track.receipt.v1.head_sha` bind the **PR HEAD** prior to `release/*` integration, whereas `#3401`'s `AIMBA_RELEASE_APPROVAL.signed_sha` binds `train_head_sha` at the train promotion layer; pre-merge ACKs and fast-track receipts NEVER conflate SHA semantics with `AIMBA_RELEASE_APPROVAL` and NEVER replace train-level integration CI or `main` branch protection.
- **With `#3423` (Approval Expiry & Human/Machine Separation)**: Enforces strict separation between machine verification (CI checks) and Owner ratification (`AIMBA_OWNER_ACK`). CI bots MUST NEVER forge Owner ACKs; all ACKs and receipts are time-bounded and invalidated on SHA or semantic diff drift.
- **With `#2829` (PR–Issue Binding & Lifecycle Sync)**: Fast-track PRs bind repository-local Issues and preserve idempotent lifecycle sync.
- **Pure-Architecture Boundary (`I-01..I-24`, `I-23`/`I-24`)**: Introduces no `I-25`, strictly forbids `crates/**` on fast-track (`FORBIDDEN_PREFIXES = ("crates/",)`), and keeps EN/ZH-CN mirrors synchronized in the same change set.

---

## 2. Additive Backward-Compatibility Principle (Opt-In Fast-Track)

The fast-track mechanism is **strictly additive (opt-in)** and **MUST NOT break or degrade the existing workflow**:

1. **Legacy Path 100% Preserved**: Any PR without full pre-merge `AIMBA_OWNER_ACK` acknowledgements—or failing any fast-track check—is NEVER blocked from normal development or review. `#3857` exits `0` in default non-strict mode and emits `FAST_TRACK_STATUS: FALLBACK_TO_TRAIN_STRICT_REVIEW`, allowing the PR to proceed through existing release-train strict Owner review (`release/YYYY-MM-DD -> main`).
2. **Orthogonality to Mandatory CI**: Fast-track NEVER skips or weakens required repository CI checks (`enforce-release-base`, `Session Evidence`, `GOV-DOC-001`, `GOV-DOC-002`, `Repository hygiene`, etc.).
3. **Fail-Closed Degradation**: Any ambiguity, unmapped path, forbidden `crates/` touch, stale SHA, semantic diff drift, missing receipt, invalid HMAC, or manual merge degrades deterministically to `FALLBACK_TO_TRAIN_STRICT_REVIEW` (pre-merge) or `TRAIN_STRICT_OWNER_REVIEW_REQUIRED` (on the train).

---

## 3. Authoritative A–I Owner Resolution Rules (`L-01`)

For every PR targeting `release/YYYY-MM-DD`, `#3857` (`path_owner_resolver.py`) computes `required_owners` deterministically as a **non-reducible union**:

```text
required_owners = sort_unique(PathOwners ∪ HighRiskOverlays ∪ LabelOwners)
```

No label or Issue metadata may ever subtract an Owner derived from changed file paths or high-risk overlays.

### 3.1 Real AIMBA A–I Authoritative Directory Mapping Matrix (`DIRECTORY_TO_OWNER`)

| Owner | Authoritative Top-Level Directories / Mapped Root Files |
| :--- | :--- |
| **Owner A** | `01-system-architecture`, `11-roadmap-and-phases`, `12-testing-and-acceptance`, `13-engineering-decisions`, `ARCHITECTURE_ROADMAP.md` |
| **Owner B** | `02-domain-model` |
| **Owner C** | `07-agent-integration` |
| **Owner D** | `03-memory-brain` |
| **Owner E** | `04-memory-compiler` |
| **Owner F** | `05-memory-runtime` |
| **Owner G** | `06-memory-context` |
| **Owner H** | `08-bmcp-protocol` |
| **Owner I** | `00-governance`, `09-security-governance`, `10-storage-consistency`, `14-ai-development`, `.github`, `scripts`, `tests`, `.governance` (including CI governance prefixes `.github/`, `scripts/ci/`, `tests/ci/`) |

### 3.2 Path Normalization, Bilingual Stripping, Renames & Fail-Closed Rules

1. **Path Safety Normalization**: Every path MUST be a clean relative POSIX path. Empty paths, NUL bytes (`\x00`), backslashes (`\`), leading `/`, or `.` / `..` segments immediately fail closed (`PathResolutionError`).
2. **Forbidden Prefixes**: Any path under `crates/` is strictly prohibited on fast-track and fails closed immediately.
3. **Bilingual Mirror Prefix Stripping**: `docs/en/` and `docs/zh-CN/` prefixes are stripped prior to top-segment lookup (preserving root-level mapped files such as `ARCHITECTURE_ROADMAP.md` and requiring `<layer>/<subpath>` otherwise).
4. **Add / Modify / Delete / Rename Dual-Path Coverage**: Every changed file in the PR MUST be evaluated; **renamed/copied** entries MUST resolve BOTH `filename` AND `previous_filename`; **deleted** entries MUST resolve the deleted path.
5. **Unmapped Path & Empty Set Fail-Closed**: Empty `changed_files` or ANY path whose top-level segment does not map to `A`–`I` raises `PathResolutionError` and rejects fast-track (`FALLBACK_TO_TRAIN_STRICT_REVIEW`).
6. **High-Risk Co-Trigger Overlays (`HIGH_RISK_OVERLAY_RULES`)**:
   - `security_forget_fence_auth`: case-insensitive segment match `(?:^|[/._-])(forget|fence|auth)(?:$|[/._-])` unions **`{"D", "I"}`**;
   - `governance_fast_track_ratchet_receipt`: case-insensitive segment match `(?:^|[/._-])(fast[-_]?track|ratchet|receipt)(?:$|[/._-])` unions **`{"I"}`**.
7. **Owner Labels (`owner:A`..`owner:I`)**: Valid `owner:[A-I]` labels on the PR/linked Issues are unioned into `required_owners`; malformed `owner:*` labels fail closed.

---

## 4. Machine-Readable Contracts (`#3857`, `#3858`, `#3859`)

All three JSON contracts are frozen in JSON Schema Draft 2020-12 under `scripts/ci/fast_track/schemas/` (PEP 420 namespace package; no `__init__.py`).

### 4.1 Single-Owner ACK Payload (`<!-- AIMBA_OWNER_ACK {...} -->`)

- **Schema**: `scripts/ci/fast_track/schemas/owner_ack.v1.schema.json`
- **Dual Controlled Transport Channels (`L-02`)**:
  1. `cross_account_approved_review`: Native GitHub `APPROVED` PR review (latest non-dismissed review on exact `commit_id == head_sha`) by a GitHub account distinct from `pr_author`, `worker_login`, and `committer_login`, containing `<!-- AIMBA_OWNER_ACK {...} -->`;
  2. `shared_account_ratchet_comment`: Non-minimized (`is_minimized == false`) PR issue comment posted under a shared account, strictly gated by `SessionIdentityRatchetContext` requiring non-empty producer session IDs (`worker_session_id` / `author_session_id` / `committer_session_id`), a valid 36-char canonical UUID `owner_session_id` distinct from all producer/retired/other-owner sessions, and an allowed `owner_role` (`owner`, `architect`, `owner:<a-i>` — strictly forbidding `worker`, `author`, `committer`).
- **Injection & Veto Defenses**: PR body (`pr_body`) is NEVER parsed for ACK blocks; minimized comments are ignored; any active `CHANGES_REQUESTED` review acts as an absolute veto (`unresolved_changes_requested_veto`).
- **Timestamp & TTL (`L-07`)**: `ack_timestamp` MUST be `>= head_commit_timestamp` and within `ACK_TTL_HOURS` (default `168` hours).
- **Semantic Diff Binding (`L-05`)**: When `diff_text` is evaluated, `semantic_patch_hash` MUST match `compute_semantic_patch_hash(diff_text)` (SHA-256 of normalized semantic diff lines); any added/removed line or path change invalidates prior ACKs.

### 4.2 Full-Owner Verdict (`fast_track_ack_verdict.v1`)

- **Schema**: `scripts/ci/fast_track/schemas/fast_track_ack_verdict.v1.schema.json`
- **Key Fields**: `schema_version` (`"fast_track_ack_verdict.v1"`), `fast_track_status` (`"ELIGIBLE" | "FALLBACK_TO_TRAIN_STRICT_REVIEW"`), `eligible`, `fast_track_eligible`, `repo`, `pr_number`, `head_sha`, `bound_head_sha`, `required_owners` (`owner:A`..`owner:I`), `approved_owners`, `missing_owners`, `vetoed_by_changes_requested`, `semantic_patch_hash`, `ack_ttl_hours` (default `168`), `evaluated_at`, `acks`, `approved_records`, `failures`.
- **Idempotent PR Status Comment Marker**: `<!-- AIMBA_FAST_TRACK_STATUS_COMMENT -->` reporting `FAST_TRACK_STATUS`, `MISSING_OWNERS`, `BOUND_HEAD_SHA`, `REQUIRED_OWNERS`, `APPROVED_OWNERS`, optional `SEMANTIC_PATCH_HASH`, and `DIAGNOSTICS`.

### 4.3 Signed Release Receipt (`aimba.fast_track.receipt.v1`)

- **Schema**: `scripts/ci/fast_track/schemas/fast_track_receipt.v1.schema.json`
- **Persistence Ref**: `refs/fast-track/receipts/<pr_number>-<head_sha>` (controlled ref written exclusively by `#3858` after CAS merge).
- **Canonical Digest & HMAC Signing (`L-06`)**:
  - `payload_sha256 = SHA-256(canonical_json_bytes(payload_without_hashes))` (`sort_keys=True, separators=(",", ":"), ensure_ascii=False`);
  - `hmac_sha256 = HMAC-SHA256(FAST_TRACK_HMAC_SECRET, payload_sha256.encode("ascii"))` with `len(secret) >= 32` bytes.
- **Key Fields**: `schema_version` (`"aimba.fast_track.receipt.v1"`), `repo`, `base_branch` (`^release/\d{4}-\d{2}-\d{2}$`), `pr_number`, `head_sha`, `merge_commit_sha`, `expected_patch_id` (`git patch-id --stable`), `worker_session_id`, `required_owners`, `acks` (covering 100% of `required_owners` on `head_sha` with `approved != false`), `automerge_actor_id` (default `"41898282"` for `github-actions[bot]`), `issued_at`, `expires_at` (`expires_at > issued_at`), `payload_sha256`, `hmac_sha256`.

---

## 5. Release-Train Per-Commit Exemption & Fail-Closed Fallback (`#3859`)

During `release/YYYY-MM-DD -> main`, `TrainCommitVerifier` (`scripts/ci/fast_track/train_commit_verifier.py`) inspects **every first-parent commit** in `main..release/YYYY-MM-DD`:

1. **Single Associated Merged PR (`L-04`)**: Zero PRs (direct push / unbound commit) or `> 1` PRs fails closed with `L04_DIRECT_PUSH_OR_UNBOUND_COMMIT`.
2. **Controlled Automerge Actor (`L-06`)**: Both `pr.merged_by_id` and `receipt.automerge_actor_id` MUST equal `CONTROLLED_AUTOMERGE_ACTOR_ID` (default `"41898282"`). Manual `gh pr merge` fails closed with `L06_MANUAL_MERGE_FORBIDDEN`.
3. **Receipt Presence, Schema & HMAC (`L-06`)**: Receipt at `refs/fast-track/receipts/<pr_number>-<head_sha>` MUST exist (`L06_RECEIPT_NOT_FOUND`), parse cleanly (`L06_INVALID_RECEIPT_PAYLOAD`), and match both `payload_sha256` and `hmac_sha256` (`L06_HMAC_SIGNATURE_INVALID`).
4. **Identity, Repo, Branch & TTL Binding (`L-07`)**: `receipt.pr_number == pr.pr_number`, `receipt.head_sha == pr.head_sha` (`L07_HEAD_SHA_MISMATCH`), `receipt.repo == expected_repo` (`L07_REPO_MISMATCH`), `receipt.base_branch == target_branch` matching `^release/\d{4}-\d{2}-\d{2}$` (`L07_TARGET_BRANCH_MISMATCH`), and `now_utc <= expires_at` (`L07_RECEIPT_EXPIRED`).
5. **Per-Commit Diff Integrity (`L-04`)**: `git diff-tree --no-commit-id -p --binary <commit_sha> | git patch-id --stable` MUST match `receipt.expected_patch_id` (`L04_COMMIT_DIFF_TAMPERED`).
6. **Full Owner Coverage (`L-01`)**: `required_owners ⊆ extract_approved_ack_owners(receipt.acks, receipt.head_sha)` (`L01_REQUIRED_OWNERS_INCOMPLETE`).

Only commits passing ALL 6 checks achieve `verified=True` (`FAST_TRACK_VERIFIED`) and skip per-PR strict Owner re-review. Any failure forces `TRAIN_STRICT_OWNER_REVIEW_REQUIRED`. Train-level integration CI and `main` branch protection remain mandatory in all cases.

---

## 6. Zero-Loophole Anti-Bypass Matrix (`L-01` – `L-07`)

| ID | Threat / Bypass Vector | Normative Fail-Closed Enforcement | Enforcing Sub-Issues |
| :--- | :--- | :--- | :--- |
| **L-01** | Under-reporting Owners (editing/renaming/deleting unlabelled paths or high-risk domains) | Non-reducible union `DIRECTORY_TO_OWNER (add/mod/del/rename dual-path + docs/{en,zh-CN}/ strip) ∪ HIGH_RISK_OVERLAY_RULES (D+I / I) ∪ owner:* labels`; unmapped paths, `crates/`, or empty sets fail closed. | `#3857`, `#3858`, `#3859` |
| **L-02** | Self-approval / PR body injection / minimized comment / bare bot comment | Ignore `pr_body` and `is_minimized=true`; enforce dual channel (`cross_account_approved_review` or `shared_account_ratchet_comment` with `SessionIdentityRatchetContext` UUID distinctness and forbidden producer roles `worker`/`author`/`committer`). | `#3857`, `#3858`, `#3861` |
| **L-03** | Post-ack TOCTOU push, force-push, or concurrent base drift | Exact 40-char `head_sha` binding in every ACK, verdict (`bound_head_sha`), and receipt + serial queue per `release/YYYY-MM-DD` + GitHub Merge API `sha=<head_sha>` CAS lock. | `#3857`, `#3858` |
| **L-04** | Post-merge tampering or direct push piggybacking on `release/*` | Per-commit scan of `main..release/YYYY-MM-DD` verifying 1:1 merged PR association and `git patch-id --stable == expected_patch_id` (`L04_DIRECT_PUSH_OR_UNBOUND_COMMIT`, `L04_COMMIT_DIFF_TAMPERED`). | `#3858`, `#3859` |
| **L-05** | Laundering extra edits via `update-branch` or conflict resolution | Any `head_sha` change or `compute_semantic_patch_hash(diff_text)` mismatch invalidates prior ACKs (`head_sha_mismatch` / `semantic_patch_hash_drift`) and requires full re-acknowledgement. | `#3857`, `#3858`, `#3859` |
| **L-06** | Manual `gh pr merge`, forged receipt/trailer, or skipping mandatory CI | Controlled automerge workflow only (`automerge_actor_id == merged_by_id == CONTROLLED_AUTOMERGE_ACTOR_ID`); `payload_sha256` + `hmac_sha256` (`>=32B` secret) persisted under `refs/fast-track/receipts/<pr>-<head_sha>`; mandatory CI allowlist must be green before merge. | `#3858`, `#3859`, `#3861` |
| **L-07** | Replay of expired or cross-branch/cross-repo ACKs or receipts | Enforce `ack_timestamp >= head_commit_timestamp`, `ACK_TTL_HOURS` (default `168h`), `expires_at > issued_at`, `now_utc <= expires_at`, and exact `repo` + `base_branch` (`release/YYYY-MM-DD`) + `pr_number` + `head_sha` binding. | `#3857`, `#3858`, `#3859` |

---

## 7. Falsifiable Conformance Gates (`GATE-GOV-FT-01` – `GATE-GOV-FT-07`)

- **`GATE-GOV-FT-01`**: All three JSON Schemas in `scripts/ci/fast_track/schemas/` validate as Draft 2020-12 and accept 100% of real outputs from `#3857`, `#3858`, and `#3859` while rejecting malformed/forged payloads.
- **`GATE-GOV-FT-02` (`L-01`)**: Unmapped paths, `crates/` paths, empty file lists, or missing rename `previous_filename` owners fail closed (`PathResolutionError` / `FALLBACK_TO_TRAIN_STRICT_REVIEW`).
- **`GATE-GOV-FT-03` (`L-02`)**: PR-body ACKs, minimized comments, self-approval, forbidden roles (`worker`/`author`/`committer`), and colliding/retired session UUIDs are rejected.
- **`GATE-GOV-FT-04` (`L-03`/`L-05`)**: Any `head_sha` mismatch, `semantic_patch_hash` drift, or active `CHANGES_REQUESTED` veto invalidates fast-track eligibility.
- **`GATE-GOV-FT-05` (`L-04`/`L-06`)**: Direct pushes, manual merges (`L06_MANUAL_MERGE_FORBIDDEN`), tampered commit diffs (`L04_COMMIT_DIFF_TAMPERED`), or invalid HMACs (`L06_HMAC_SIGNATURE_INVALID`) force `TRAIN_STRICT_OWNER_REVIEW_REQUIRED`.
- **`GATE-GOV-FT-06` (`L-07`)**: Pre-commit timestamps, expired ACKs/receipts, or repo/branch mismatches are rejected.
- **`GATE-GOV-FT-07`**: Source contract and `docs/{en,zh-CN}/00-governance/release-fast-track-preapproval-contract.md` pass `check_source_revision_pointers.py`, `check_document_management.py`, `check_work_item_manifest_schema.py`, and `check_work_item_documentation_links.py` with 0 new violations.
