---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1013/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Worker-session provenance record for PR #3949 (Closes #3958); not Owner approval or remote CI verdict."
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
    canonical_scope: "Informative worker-session provenance for PR #3949 (Closes #3958) and AID-2027-1013."
    canonical_scope_id: "ai-development/AID-2027-1013-session-evidence"
    canonical_scope_keywords:
      - session-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-1013 — PR #3949 (Closes `#3958`) for fast-track CI security and verdict binding: enforce `repo`/`pr_number`/`base_branch` verdict binding, emit `base_branch` in `owner_ack_validator.py`, load governed `session-ratchet.yaml` from trusted `base_sha`, eliminate `workflow_dispatch` command injection via `env:` inputs, and enforce `--fail-on-strict`.

## Session role / use case

AI-assisted Session Evidence provenance registration for PR `#3949` (`Closes #3958`), pinning all 6 changed CI/workflow/test files and blob SHAs, running local validators, and binding `AID-2027-1013` in Issue `#3958` and PR `#3949` metadata.

## Session identity

implementing_ai_session: c7b83e41-29a4-4f16-9d5e-8a3b4c5d3949

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1013/prompt-v1.md` (SHA-256 `15a27e85c2dc2d845fe5f330ec2d541de4195cb9f71fab25bd1900af49a10de9`, 798 bytes, blob `31570ebf0f7be5c182fbc34da618ace4dfbda39a`).

## AI-visible output

- Base: `release/2026-12-12` @ `base_commit_sha` `f94672bc821368861de3e97bbacef293c9b67efd` (initial origin `c72d25639571977d978ce85e9683b10e2ee5b4bd`).
- Claim: `AID-2027-1013` claimed via `scripts/ci/claim_work_item.py` (A ref + B ledger projection) and bound to PR `#3949` (Closes `#3958`).
- Pinned changed CI/workflow/test files (13 files):
- `.github/workflows/fast-track-automerge.yml` (blob `5b16a72896b072c308420ca2563fb955359cba20`)
- `.github/workflows/fast-track-owner-ack.yml` (blob `8ca01d1e3c83e1c3deb77de8d9c0c64138c11bf5`)
- `.github/workflows/fast-track-train-verify.yml` (blob `3a9118ea0fdcb3a6c1e1b1faac75c159f0a83eb8`)
- `scripts/ci/fast_track/owner_ack_models.py` (blob `dbaa1e6c04be6ea6d082a611eb3dbf321c156dc9`)
- `scripts/ci/fast_track/owner_ack_validator.py` (blob `9657a6ffbf9ea89964a2af5ddfc618fbbc0ed501`)
- `scripts/ci/fast_track/serial_automerge_engine.py` (blob `22a19ec5deb77898673a688308aad76fb3be4ca5`)
- `scripts/ci/fast_track/train_commit_verifier.py` (blob `7bf84acb47366b11c66caee8e8f480810fbd5b55`)
- `scripts/ci/fast_track/train_exempt_gate.py` (blob `97d242d7c11592881ca3e0738dd7c5abbea436c3`)
- `tests/ci/fast_track/test_owner_ack_validator.py` (blob `1b1a57427bbea84e0b54863a5e0063572a897c5d`)
- `tests/ci/fast_track/test_owner_ack_validator_p1.py` (blob `a3d2a9497f0116f6684b3d9a5ab0f5b13f796a5c`)
- `tests/ci/fast_track/test_serial_automerge_engine.py` (blob `7fcd35a4bfdef99d024de9fcabafe51d45e27008`)
- `tests/ci/fast_track/test_train_commit_verifier.py` (blob `f6e95f56fd1abb3701c13f7359594a0abc075326`)
- `tests/ci/fast_track/test_train_exempt_gate.py` (blob `06e9849e94ad17fc5fcf17375f9b5d83cbf431bc`)
- Work Item bundle: `14-ai-development/work-items/AID-2027-1013/{manifest.yaml,prompt-v1.md,session-evidence.md}` (zero `04-memory-compiler/`, zero `crates/**`, zero `INDEX.md` edits).

## Verification boundary

This Work Item covers the 13 PR path(s) and the 3 `AID-2027-1013` Work Item files (16 files total). It does not modify `04-memory-compiler/`, `crates/**`, or `14-ai-development/work-items/INDEX.md`.

## Acceptance and authority

Informative provenance record only. Does not constitute Product Owner or Architecture Governance approval, independent review, or merge authorization.

## Final disposition

- Effective timestamp: 2026-12-11T16:37:30Z
- Related issue(s): `#3958` (`Closes #3958`)
- Disposition: IMPLEMENTED for PR `#3949` (`Closes #3958`) and `AID-2027-1013` registration.
- Reviewer identity: `NOT_ASSIGNED`.
- Owner approval: `NOT_RECORDED`.

### R1 P1-1 Remediation Note (2026-12-12)

- Unified fail-closed rejection of whitespace-only `FAST_TRACK_HMAC_SECRET` across producer (`owner_ack_models.py`, `owner_ack_validator.py`) and consumer (`serial_automerge_engine.py`), added negative whitespace-only secret tests on both paths plus a fixed HMAC-SHA256 test vector assertion, and merged latest `origin/release/2026-12-12` (`f94672bc8213`).

### R1-01 Remediation Note (2026-12-12)

- Unified fail-closed HMAC secret validation via `normalize_hmac_secret_bytes` in `scripts/ci/fast_track/owner_ack_models.py`, reused across `compute_verdict_hmac`, `train_commit_verifier.py` (`compute_receipt_hmac_from_payload_sha256`, `TrainCommitVerifier.__init__`, `TrainCommitVerifier.verify_commit`), and `train_exempt_gate.py:main`, rejecting empty as well as ASCII (`"   "`, `"\t\r\n"`) and Unicode (`"\u00a0"`, `"\u3000"`) whitespace-only `str`/`bytes` secrets.
- Added negative unit tests in `tests/ci/fast_track/test_train_commit_verifier.py` and `tests/ci/fast_track/test_train_exempt_gate.py`; full `tests/ci/fast_track` suite passes (117/117).
