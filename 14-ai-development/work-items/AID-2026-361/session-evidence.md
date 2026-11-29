---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-28"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-361/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: >-
        This record preserves the authoring-session output and the supplied
        repository facts. The coordinator has not yet applied or executed the
        proposed files. No CI, independent review, merge, or Owner acceptance
        is claimed.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-361"
      - "manifest base commit pointers"
      - "base pointer checker"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This document records the authoring session for AID-2026-361.

The requested work is to provide a standalone, read-only checker for manifest
base commit pointers, its real-Git regression tests, an independent baseline
and ratchet, and workflow wiring.

The coordinator is responsible for applying the authored files, running the
commands, committing, pushing, and opening the pull request. This authoring
record does not claim that any of those operations have happened.

# Actual AI input

The authoring session received:

- Target repository: `oahcom/AiMemoryBrainArchitecture`.
- Target base: `origin/main` at
  `f0843a8f38a420883921cfda96b515204967f885`.
- Issue: #1499, "Audit and repair invalid manifest base_commit_sha pointers".
- Inventory: 167 manifests and 168 base-family field occurrences across 19
  field names.
- 159 declarations are 40-character hexadecimal strings, representing 108
  distinct values.
- 105 distinct values are ancestors of the supplied `origin/main`.
- Three non-ancestor values are an absent object, a tree object, and another
  absent object.
- Nine values are non-hexadecimal; explanatory note/source fields are excluded,
  while the remaining declarations include an unverified sentinel, abbreviated
  SHAs, and prose.
- The AID carrier directory is not expected to exist in its PR base tree.
- Prompt content SHA-256 values are not Git object IDs.
- The existing blob-pin checker is owned by PR #1530 and is out of scope.

# AI-visible output

The authored output for this work item consists of:

1. `scripts/ci/check_manifest_base_pointers.py`
   - Explicit `--commit`, optional `--root`, and optional `--baseline`.
   - Exact supported base field-name inventory.
   - Explicit note/source exclusions.
   - Commit object-type verification.
   - `git merge-base --is-ancestor` candidate-tree validation.
   - Fail-closed shallow/partial repository handling.
   - Stable `INVALID`, `POLICY`, and `INCOMPLETE` diagnostics.
   - Exact-set comparison for the optional baseline.
2. `scripts/ci/test_check_manifest_base_pointers.py`
   - Temporary Git repositories.
   - Ancestor, non-ancestor, absent object, tree object, abbreviated SHA,
     prose value, note/source exclusion, missing CLI argument, shallow clone,
     and baseline exact/stale/new cases.
3. `scripts/ci/baselines/manifest-base-pointers.txt`
   - Seven supplied findings, without converting them into valid pointers.
4. `scripts/ci/gate_ratchet.py`
   - A baseline ID registration for `manifest-base-pointers`, to be merged with
     the baseline seed prerequisite before workflow wiring is enabled.
5. `.github/workflows/repository-hygiene.yml`
   - Independent base measurement, negative-case test execution, candidate
     measurement, and exact-set ratchet steps.
6. This work-item manifest and session evidence record.
7. One AID-2026-361 row in `14-ai-development/work-items/INDEX.md`.

# Nine session identity fields

The nine fields are recorded below. Values that cannot be verified from the
available session record are explicitly marked; no UUID, prompt digest, byte
count, or session identifier is fabricated.

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | `["#1499"]` |
| `implementing_ai_session` | `NOT_RECORDED` |
| `executed_prompt_snapshot_file` | `NOT_VERIFIED` |
| `executed_prompt_sha256` | `NOT_VERIFIED` |
| `executed_prompt_bytes` | `NOT_VERIFIED` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `NOT_RECORDED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-361/session-evidence.md` |

The session identity ratchet requires `implementing_ai_session` and
`session_reference_status`. Both are set to `NOT_RECORDED`, rather than
inventing a session UUID or asserting that a session reference was recorded.

# Technical disposition

## What this checker proves

For each supported base pointer, the checker establishes:

1. The declaration is a full 40-character hexadecimal SHA.
2. The SHA resolves to a Git object in the available object database.
3. The resolved object is a commit.
4. The commit is an ancestor of the explicit `--commit` target.

A valid commit that is not an ancestor of the target is reported as `POLICY`.
A tree or other non-commit object is `INVALID`. A missing object in a shallow
or partial object database is `INCOMPLETE`, because absence cannot be proven.
A missing object in a complete object database is `INVALID`.

## What this checker deliberately does not prove

- It does not require the AID work-item directory to exist in the declared base
  tree. The declared base is a PR base, not the work-item carrier tree.
- It does not infer path identity from the existence of a commit object.
- It does not verify `frontmatter_blob_sha` or other blob identity fields.
- It does not treat SHA-256 content digests as Git object IDs.
- It does not repair or rewrite any existing manifest.
- It does not change `scripts/ci/check_manifest_blob_pins.py`.

The five AID-2026-109 `frontmatter_blob_sha` missing-object findings remain a
separate blob-object issue and are not represented as base commit pointer
findings.

# Scope and authorization boundary

Issue #1499 currently contains a non-goal prohibiting new AID carriers. This
requested carrier therefore requires an explicit amendment or superseding
authorization before it can be represented as an Issue-compliant registration.

Issue #1499 also contains path/blob acceptance criteria. This checker implements
the narrower commit-pointer identity and ancestry portion only. It does not
claim to close the path/blob portion of that Issue.

# Execution boundary

At authoring time:

- The proposed files have not been applied to the coordinator's worktree.
- The test suite has not been executed by the coordinator.
- No repository-wide test result is claimed.
- No GitHub Actions run is claimed.
- No pull request is claimed as opened.
- No independent review is claimed.
- No merge commit is claimed.
- No Owner acceptance is claimed.

The coordinator must record exact command output and the exact commit SHA
against which each result was obtained before updating this evidence record.
