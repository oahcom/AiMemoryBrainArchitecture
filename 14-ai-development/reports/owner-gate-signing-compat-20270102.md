---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/owner-gate-signing-compat-20270102.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/owner-gate-signing-compat-20270102.md"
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
        - "14-ai-development/reports/owner-gate-signing-compat-20270102.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-02"
      last_verification_note: "Forward-compatible Owner Gate carrier for #4447 (25f113fd6b8f) and #4527 (a45a0dbbd553) against origin/main b2e974c7bb44 and release/2027-01-02 10fd7b1a6fea: native release implementations delegate unchanged, while the legacy main gate gains signed-receipt verification and OIDC trigger behavior through the __main__ tail and a new compatibility module. The 345-line main script was simulated with signed and unsigned receipts; 7 compatibility tests, 34 native tests, and 6 markdown tests pass. Original release-ejected PRs remain untouched; signing-variable workflow plumbing and the dedicated OIDC trigger workflow remain release-only."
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
    canonical_scope: "Owner Gate signing compatibility carrier verification for #4447 and #4527: native delegation on release, signed legacy path on main, and remaining workflow-only scope."
    canonical_scope_id: "ai-development/owner-gate-signing-compat-20270102"
    canonical_scope_keywords:
      - "owner-gate"
      - "signed-receipts"
      - "compat-carrier"
      - "pr-4447"
      - "pr-4527"
      - "release-2027-01-02"
    canonical_conflict_status: None
    normative_status: Informative
---

# Owner Gate Signing Compatibility Carrier Verification (2027-01-02)

## Scope

- **Behavior sources**: PR `#4447` (`25f113fd6b8f84fe84883825547181844dbe0a16`) and PR `#4527` (`a45a0dbbd5535442d5f367834587e82bdcfc383e`).
- **Release carrier base**: `origin/release/2027-01-02` @ `10fd7b1a6fea4365e136ba12ecd38dfff993b2f7`.
- **Target main baseline**: `origin/main` @ `b2e974c7bb44bef2ff025d997fdeb96044b388d1`.
- **Carrier mode**: standalone forward-compatible carrier using `Related issue(s): NONE` and `no-issue-required`; no commit-combining or supersedes marker is carried.
- **Outcome scope**: this carrier delivers the signing/trigger compatibility shim to the release branch for promotion. It does **not** claim that historical PRs `#4447` or `#4527` are merged, nor that every release-only workflow wiring file has landed on `main`.

## Root Cause

- Main's Owner Gate script is 345 lines and predates Ed25519 receipt verification and OIDC review triggering; the release implementation is 684 lines. `pr-gate.yml` also diverged structurally (794 lines on main versus 953 on release), so direct cherry-picks of `#4447`/`#4527` conflict.
- A whole-workflow reset/restore carrier would temporarily withdraw release protections. In contrast, the script's `if __name__ == "__main__": sys.exit(main())` tail is identical on both branches and is the minimal replay-safe hook.

## Delivered Change

- `scripts/ci/check_release_pr_owner_gate.py`: only the `__main__` tail imports `entry` from the compatibility module and calls it with `main`. Native release implementations delegate to themselves, preserving current release behavior.
- `scripts/ci/owner_gate_signature_enforce.py`:
  - On the legacy main script, parses the same `fp`/`sig` receipt grammar, enforces Ed25519 signatures when policy is active, and discards unsigned or invalid receipts.
  - Mirrors fail-closed `REQUIRE_SIG` policy handling and the `--trigger-only` OIDC flow, including suppression for explicit rejection states.
  - The legacy main workflow does not pass signing variables. When neither environment variable is present, the wrapper uses the reviewed public key pinned in the module (matching `AIMBA_OWNER_GATE_SIGNING_PUBKEY` on 2027-01-02) and enforces signatures. Explicit environment configuration takes precedence.
- `scripts/ci/test_owner_gate_signature_enforce.py`: 7 unit tests covering policy fallback, fail-closed configuration, tamper rejection, trusted-comment filtering, trigger suppression, and dispatch.
- This report and its `docs/en` and `docs/zh-CN` mirrors.

## Verification

- `python3 scripts/ci/test_owner_gate_signature_enforce.py`: 7 tests, PASS.
- `python3 scripts/ci/test_check_release_pr_owner_gate.py`: 34 native tests, PASS (release behavior intact).
- `python3 scripts/ci/test_markdown_strip.py`: 6 tests, PASS.
- Legacy main simulation with the 345-line pre-carrier gate: signed receipt -> PASS (exit 0); unsigned receipt -> BLOCKED (exit 1).
- Real `git merge-tree` replay of the carrier commit onto the target main baseline: clean, zero conflicts.
- Local documentation checks: `check_document_management.py --require-changed` and `check_bilingual_docs.py` PASS with zero net-new errors; `check_line_endings.py` reports zero violations.

## Residual Scope

- The signing-variable plumbing in `.github/workflows/pr-gate.yml` and the dedicated `.github/workflows/owner-gate-oidc-trigger.yml` remain release-only workflow content and are not delivered by this carrier. On legacy main, the pinned trust anchor keeps signature enforcement active; the OIDC trigger code path is delivered, but automatic trigger-only execution still needs an OIDC workflow.
- Historical PRs `#4447` and `#4527` remain outside this carrier; no retroactive attestation or supersedes declaration is made here.
