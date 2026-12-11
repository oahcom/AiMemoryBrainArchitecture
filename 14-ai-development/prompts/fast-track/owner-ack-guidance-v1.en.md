---
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-additive bilingual guidance for release/* fast-track Owner ACK (#3861)."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "AIMBA Fast-Track Owner ACK & Progressive Agent Guidance v1 (English)"
    canonical_scope_id: "ai-development/fast-track-owner-ack-guidance-v1"
    canonical_scope_keywords:
      - "fast-track"
      - "owner-ack"
      - "release-train"
      - "session-identity-ratchet"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# AIMBA Fast-Track Owner ACK & Progressive Agent Guidance (v1)

This normative standard defines when a pull request qualifies for the AIMBA `release/*` fast-track lane, when it must fall back 100% to the legacy strict-review path, and how independent AI Owner sessions (`A`–`I`) issue tamper-proof acknowledgements (`AIMBA_OWNER_ACK`) or native GitHub `APPROVED` reviews.

> **Implementation Status Note**: The fast-track enforcement components referenced below—`owner_ack.v1.schema.json` (Issue `#3856`), `path_owner_resolver.py` (Issue `#3857`), and `receipt_signer.py` (Issue `#3858`)—are planned sibling deliverables under Umbrella `#3855` (`#3856`–`#3859`) and are not yet landed in this repository tree. Until those components are merged and enabled, all PRs follow the 100% legacy review path.

## 1. Eligibility & 100% Legacy Fallback Rules

A PR is eligible for fast-track self-merge into `release/*` and release-train receipt verification **only** when **all** of the following hold:

1. **Target Branch**: `base_branch` matches `release/*` (never `main`).
2. **Allowed Paths**: No changed file (nor its `previous_filename` on rename) touches `crates/**` or any unmapped path outside the AIMBA Authoritative Directory Mapping Matrix.
3. **Complete Owner Resolution (`L-01`)**: Every linked Issue `owner:*` label and requirement ownership metadata declaration, every changed file path, and every high-risk domain overlay resolves deterministically (as an irreducible union) to a non-empty valid Owner set; missing/invalid linked Issues or unparseable requirement ownership metadata fail closed.
4. **Verified Owner ACKs**: Every required Owner has a valid, unrevoked, `head_sha`-bound `AIMBA_OWNER_ACK` comment or distinct-account native `APPROVED` review, with zero unresolved `CHANGES_REQUESTED` reviews.

### Mandatory 100% Fallback to Legacy Path

Fast-track **immediately fails closed** and falls back 100% to the standard legacy review workflow (no fast-track receipt issued, no strict-review exemption on the release train) if **any** of the following occur:

- `base_branch` is `main` or any branch other than `release/*`.
- Any changed file touches `crates/**` or fails path normalization / mapping (`UnmappedPathError`).
- `changed_files` is empty, the linked Issue or requirement ownership metadata is missing/invalid/unparseable, or `SessionIdentityRatchetContext` (`worker_session_id` / `author_session_id`) is missing or unparseable.
- Any required Owner lacks a valid ACK bound to the exact current 40-character `head_sha`.
- Any reviewer has an unresolved `CHANGES_REQUESTED` state.

## 2. Authoritative Directory Mapping & Overlays (No `CODEOWNERS`)

Because this repository has no `CODEOWNERS` or `.github/CODEOWNERS` file, the planned `path_owner_resolver.py` component (Issue `#3857`, not yet landed in this repository) computes `required_owners` from the union of:

1. **Base Layer Matrix**:
   - `A`: `01-system-architecture`, `11-roadmap-and-phases`, `12-testing-and-acceptance`, `13-engineering-decisions`, `ARCHITECTURE_ROADMAP.md`
   - `B`: `02-domain-model`
   - `C`: `07-agent-integration`
   - `D`: `03-memory-brain`
   - `E`: `04-memory-compiler`
   - `F`: `05-memory-runtime`
   - `G`: `06-memory-context`
   - `H`: `08-bmcp-protocol`
   - `I`: `00-governance`, `09-security-governance`, `10-storage-consistency`, `14-ai-development`, `.github`, `scripts`, `tests`, `.governance`
2. **Localized Docs Normalization**: `docs/en/<top-level-dir>/...` and `docs/zh-CN/<top-level-dir>/...` strip the `docs/{en,zh-CN}/` prefix and then resolve through the same authoritative top-level directory matrix above. A bare layer letter (`docs/en/B/...`) is not a resolvable top-level segment and fails closed.
3. **Rename Dual-Path Check**: Renamed files evaluate both `filename` and `previous_filename`.
4. **High-Risk Domain Overlays**:
   - Paths matching `forget`, `fence`, or `auth` domains overlay `D` + `I`.
   - Paths matching `fast[-_]?track`, `session[-_]identity`, `ratchet`, or `receipt` overlay `I`.
5. **Linked Issue `owner:*` Labels & Requirement Ownership Metadata (`L-01`)**: All `owner:<A..I>` labels and declared requirement ownership metadata on linked Issues (and work-item ownership declarations) are unioned into `required_owners`. If a linked Issue is missing/invalid or its requirement ownership metadata cannot be deterministically parsed, resolution fails closed and falls back 100% to the legacy strict-review path.

## 3. Issuing `AIMBA_OWNER_ACK` (Shared GitHub Account / AI Owner Sessions)

Since Owners `A`–`I` operate as independent AI sessions that often comment through a shared GitHub account or App—and GitHub blocks PR authors from submitting native `APPROVED` reviews on their own PRs—Owners must post a structured `AIMBA_OWNER_ACK` block in a **PR comment** (never in the PR body) **through an authenticated GitHub authorized identity or a controlled signing channel (`L-02`)**. Free-text or unauthenticated self-asserted comments are never sufficient and fail closed.

### Required Format

```markdown
<!-- AIMBA_OWNER_ACK {"repo":"oahcom/AiMemoryBrainArchitecture","pr_number":3873,"head_sha":"0123456789abcdef0123456789abcdef01234567","owner":"I","owner_id":"I","owner_role":"owner:I","owner_principal":"github-app:aimba-owner-channel","owner_session_id":"550e8400-e29b-41d4-a716-446655440000","verdict":"APPROVE","evidence_id":"rev-3873-owner-i-001","ack_timestamp":"2026-12-10T16:30:00Z","semantic_patch_hash":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"} -->
```

### Three-Layer Anti-Forgery Rules (`L-02` / `L-03` / `L-04`)

1. **Exact Binding**:
   - `repo` and `pr_number` must match the target repository and PR.
   - `head_sha` must be the exact 40-character lowercase hex SHA of the current PR `HEAD`.
   - `owner` / `owner_id` must identify an Owner in `A`–`I` (or `META_GOV` per Issue `#3856`) belonging to `required_owners` (the `owner:A`..`owner:I` form is accepted too).
   - `verdict` must be `"APPROVE"`, and `evidence_id` must reference the backing review evidence identifier.
   - `owner_principal` and comment authorship must pass authenticated GitHub authorized-identity or controlled signing-channel verification (`L-02`); self-asserted UUIDs or free-text comments from unauthorized channels are rejected.
   - `owner_role` (or its alias `role`) is mandatory and must be a non-producer role; it is matched against `allowed_roles_by_owner[<owner>]` when that Owner has an explicit allow-list, otherwise against the default `{owner, architect, owner:<owner>}` set.
   - `owner_session_id` must be a valid UUID.
   - `ack_timestamp` must be UTC ISO-8601 (`Z` or `+00:00`), not earlier than `head_commit_timestamp`, within allowed clock skew (`<= now + 5m`), and within `ack_ttl_hours`.
   - `semantic_patch_hash` (64 lowercase hex) is mandatory whenever the validator computes the diff hash, i.e. when the CI path reads the PR diff.
2. **`SessionIdentityRatchetContext` Mutual Exclusion**:
   - Both the authenticated `owner_principal` (where distinct accounts apply) and `owner_session_id` must satisfy hard anti-self-approval mutual exclusion (`Author/Worker != Owner Ack Principal/Session`): `owner_session_id` must be strictly different from `worker_session_id`, `author_session_id`, and `committer_session_id` on the PR.
   - `owner_session_id` must not appear in `retired_session_ids`, and the declared `owner_role` must satisfy `allowed_roles_by_owner` / the default role set for that `owner`.
   - When multiple Owners are required, each `owner` must use a **distinct** `owner_session_id` (one AI session cannot sign for two Owners).
3. **Comment Integrity**:
   - ACKs inside the PR description (`pr_body`) or minimized comments (`is_minimized: true`) are rejected.
   - An `AIMBA_OWNER_ACK` block whose JSON is undecodable, lacks `owner`, or carries any key outside the planned `owner_ack.v1.schema.json` contract (Issue `#3856`, not yet landed in this repository) is reported as `malformed_owner_ack_payload` instead of being silently ignored.

## 4. Distinct-Account Native GitHub `APPROVED` Review

If a human or separate bot account (strictly distinct from `pr_author_login` and all PR committers) submits a native GitHub `APPROVED` review:

- It is accepted for its mapped `owner` **only if** `review.commit_id == head_sha` and its latest review state is `APPROVED` (not subsequently `DISMISSED` or overridden by `CHANGES_REQUESTED`).
- Any unresolved `CHANGES_REQUESTED` review blocks fast-track regardless of `AIMBA_OWNER_ACK` comments.

## 5. Automatic Invalidation on Conflict Resolution or New Push

Any new commit pushed to the PR branch—including rebase, merge-conflict resolution, or post-review fixups—changes `head_sha`. Because every `AIMBA_OWNER_ACK` and native `APPROVED` review is bound to an exact 40-character `head_sha`, **all prior ACKs automatically become invalid** upon a new push. The responsible Owner session(s) must re-inspect the updated diff and issue fresh `AIMBA_OWNER_ACK` comments bound to the new `head_sha` before the planned `receipt_signer.py` component (Issue `#3858`, not yet landed in this repository) can issue a `FastTrackReceipt`.

## 6. Non-Collision Boundary

This document is purely additive. Fast-track agents and contributors must not modify `00-governance/document-scope-registry.yaml`, `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.{en,zh-CN}.md`, `crates/**`, or `.github/PULL_REQUEST_TEMPLATE.md` as part of fast-track adoption.
