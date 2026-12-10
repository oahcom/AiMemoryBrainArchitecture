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
      last_verified_date: "2026-12-10"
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

## 1. Eligibility & 100% Legacy Fallback Rules

A PR is eligible for fast-track self-merge into `release/*` and release-train receipt verification **only** when **all** of the following hold:

1. **Target Branch**: `base_branch` matches `release/*` (never `main`).
2. **Allowed Paths**: No changed file (nor its `previous_filename` on rename) touches `crates/**` or any unmapped path outside the AIMBA Authoritative Directory Mapping Matrix.
3. **Complete Owner Resolution**: Every changed file, high-risk domain overlay, and linked Issue `owner:*` label resolves deterministically to a non-empty subset of `A`–`I`.
4. **Verified Owner ACKs**: Every required Owner has a valid, unrevoked, `head_sha`-bound `AIMBA_OWNER_ACK` comment or distinct-account native `APPROVED` review, with zero unresolved `CHANGES_REQUESTED` reviews.

### Mandatory 100% Fallback to Legacy Path

Fast-track **immediately fails closed** and falls back 100% to the standard legacy review workflow (no fast-track receipt issued, no strict-review exemption on the release train) if **any** of the following occur:

- `base_branch` is `main` or any branch other than `release/*`.
- Any changed file touches `crates/**` or fails path normalization / mapping (`UnmappedPathError`).
- `changed_files` is empty or `SessionIdentityRatchetContext` (`worker_session_id` / `author_session_id`) is missing or unparseable.
- Any required Owner lacks a valid ACK bound to the exact current 40-character `head_sha`.
- Any reviewer has an unresolved `CHANGES_REQUESTED` state.

## 2. Authoritative Directory Mapping & Overlays (No `CODEOWNERS`)

Because this repository has no `CODEOWNERS` or `.github/CODEOWNERS` file, `path_owner_resolver.py` computes `required_owners` from the union of:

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
2. **Localized Docs Normalization**: `docs/en/<layer>/...` and `docs/zh-CN/<layer>/...` strip the `docs/{en,zh-CN}/` prefix and resolve by `<layer>`.
3. **Rename Dual-Path Check**: Renamed files evaluate both `filename` and `previous_filename`.
4. **High-Risk Domain Overlays**:
   - Paths matching `forget`, `fence`, or `auth` domains overlay `D` + `I`.
   - Paths matching `fast[-_]?track`, `session[-_]identity`, `ratchet`, or `receipt` overlay `I`.
5. **Issue `owner:*` Labels**: All `owner:<A..I>` labels on linked Issues are unioned into `required_owners`.

## 3. Issuing `AIMBA_OWNER_ACK` (Shared GitHub Account / AI Owner Sessions)

Since Owners `A`–`I` operate as independent AI sessions that often comment through a shared GitHub account or App—and GitHub blocks PR authors from submitting native `APPROVED` reviews on their own PRs—Owners must post a structured `AIMBA_OWNER_ACK` block in a **PR comment** (never in the PR body).

### Required Format

```markdown
<!-- AIMBA_OWNER_ACK {"repo":"oahcom/AiMemoryBrainArchitecture","pr_number":3861,"head_sha":"0123456789abcdef0123456789abcdef01234567","owner_id":"I","owner_session_id":"550e8400-e29b-41d4-a716-446655440000","ack_timestamp":"2026-12-10T16:30:00Z"} -->
```

### Three-Layer Anti-Forgery Rules (`L-02` / `L-03` / `L-04`)

1. **Exact Binding**:
   - `repo` and `pr_number` must match the target repository and PR.
   - `head_sha` must be the exact 40-character lowercase hex SHA of the current PR `HEAD`.
   - `owner_id` must be a single letter in `A`–`I` belonging to `required_owners`.
   - `owner_session_id` must be a valid UUID.
   - `ack_timestamp` must be UTC ISO-8601 (`Z` or `+00:00`), not earlier than `head_commit_timestamp`, and within allowed clock skew (`<= now + 5m`).
2. **`SessionIdentityRatchetContext` Mutual Exclusion**:
   - `owner_session_id` must be strictly different from `worker_session_id`, `author_session_id`, and all `committer_session_ids` on the PR.
   - `owner_session_id` must not appear in `retired_session_ids`, and if bound in `session_role_bindings`, must match `owner:<owner_id>`.
   - When multiple Owners are required, each `owner_id` must use a **distinct** `owner_session_id` (one AI session cannot sign for two Owners).
3. **Comment Integrity**:
   - ACKs inside the PR description (`pr_body`) or minimized comments (`is_minimized: true`) are rejected.

## 4. Distinct-Account Native GitHub `APPROVED` Review

If a human or separate bot account (strictly distinct from `pr_author_login` and all PR committers) submits a native GitHub `APPROVED` review:

- It is accepted for its mapped `owner_id` **only if** `review.commit_id == head_sha` and its latest review state is `APPROVED` (not subsequently `DISMISSED` or overridden by `CHANGES_REQUESTED`).
- Any unresolved `CHANGES_REQUESTED` review blocks fast-track regardless of `AIMBA_OWNER_ACK` comments.

## 5. Automatic Invalidation on Conflict Resolution or New Push

Any new commit pushed to the PR branch—including rebase, merge-conflict resolution, or post-review fixups—changes `head_sha`. Because every `AIMBA_OWNER_ACK` and native `APPROVED` review is bound to an exact 40-character `head_sha`, **all prior ACKs automatically become invalid** upon a new push. The responsible Owner session(s) must re-inspect the updated diff and issue fresh `AIMBA_OWNER_ACK` comments bound to the new `head_sha` before `receipt_signer.py` can issue a `FastTrackReceipt`.

## 6. Non-Collision Boundary

This document is purely additive. Fast-track agents and contributors must not modify `00-governance/document-scope-registry.yaml`, `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.{en,zh-CN}.md`, `crates/**`, or `.github/PULL_REQUEST_TEMPLATE.md` as part of fast-track adoption.
