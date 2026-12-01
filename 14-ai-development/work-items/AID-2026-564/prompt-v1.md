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
      last_verification_note: "Task snapshot records the authorized scope and coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-564 — Preserve GOV-DOC-002 diagnostics on malformed metadata

Repository: `oahcom/AiMemoryBrainArchitecture`  
Pull request: #1927  
Branch: `fix/gov-doc-002-drift-fbf3b50`  
Assigned baseline: `main` at `42a488f63657c8ca0bb4317ae722e20fe3826394`  
Date: 2026-12-01

## Assignment

Correct the GOV-DOC-002 prose-only status advisory census so malformed YAML front matter does not cause an uncaught `ParseError` or traceback.

The authoritative document scan must continue to report malformed front matter as DM-01. The advisory census must tolerate that malformed metadata and continue processing unrelated prose-only documents.

Add regression coverage for this behavior without changing the authoritative DM decision, claim semantics, or workflow configuration.

## Implementation requirements

1. In `scripts/check_document_management.py`, handle `ParseError` locally in `prose_only_status()` when `read_metadata()` encounters malformed front matter.
2. Preserve the authoritative document scan's DM-01 diagnostic for malformed front matter.
3. Do not convert malformed metadata into a passing authoritative result or suppress the DM-01 failure.
4. Ensure the advisory census continues processing unrelated documents after encountering malformed front matter.
5. In `scripts/test_check_document_management.py`, add T130, `test_prose_only_survives_malformed_front_matter()`.
6. The regression fixture must contain duplicate `steward` YAML keys and an independent prose-only work-item status document.
7. T130 must assert:
   - The authoritative gate exits with code 1 for the DM-01 failure.
   - `FAIL: ` and `DM-01 frontmatter unparseable` are reported on stderr.
   - The combined stdout/stderr contains no `Traceback (most recent call last)`.
   - The advisory census still reports exactly `1 governed document(s)` for the independent prose-only document.
8. Register T130 in the prose-status census runner and update `EXPECTED_AGGREGATE` to 393.

## Scope

### In scope

Exactly these repository paths:

- `scripts/check_document_management.py`
- `scripts/test_check_document_management.py`
- `14-ai-development/work-items/AID-2026-564/`
- `14-ai-development/work-items/INDEX.md`

The work-item directory records the task snapshot, session evidence, manifest, and prompt provenance state. The INDEX row records the work-item registration data and prompt digest placeholders for coordinator completion.

### Out of scope

- Changing authoritative DM-01 or other document-management validation rules.
- Changing the behavior or semantics of work-item claim creation, claim validation, claim immutability, or claim-ledger projection.
- Changing GitHub Actions workflows, branch protection, required contexts, or unrelated CI configuration.
- Expanding the implementation beyond the two already changed Python files.
- Claiming independent review, Owner acceptance, or post-merge verification without separate evidence.

## Acceptance criteria

1. `prose_only_status()` handles malformed front matter without an uncaught `ParseError`.
2. The authoritative scan continues to report the malformed document as a DM-01 failure.
3. T130 passes and verifies both the authoritative diagnostic and the independent advisory count.
4. `python scripts/test_check_document_management.py` completes with the measured result `392/392;1 skipped`, exit code 0.
5. PR #1927 reports `GOV-DOC-002 metadata checks` as SUCCESS.
6. The work-item manifest and INDEX row accurately distinguish measured local results from CI, independent review, and Owner acceptance that have not been recorded.
7. Prompt SHA-256, byte count, and Git blob SHA are calculated and inserted by the coordinator; they are not guessed or asserted by this task snapshot.
