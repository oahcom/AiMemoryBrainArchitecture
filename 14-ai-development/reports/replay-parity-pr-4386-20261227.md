---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/replay-parity-pr-4386-20261227.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/replay-parity-pr-4386-20261227.md"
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
        - "14-ai-development/reports/replay-parity-pr-4386-20261227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "Root-cause record for PR #4386 GOV-DOC-001 failure: main lacked the declaration_applicable() push guard; fix delivered in main PR #4924."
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
    canonical_scope: "GOV-DOC-001 root-cause and replay-parity record for PR #4386 against origin/main."
    canonical_scope_id: "ai-development/replay-parity-pr-4386-20261227"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-pr"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# GOV-DOC-001 Root-Cause Record - PR #4386 (2026-12-27)

- **Source Commit**: PR `#4386` (`6c8107309877159554d9603da61aa033482e3441`, parent `94951218fc3e4d5bd213f6e1a1fcdf35ff823921`)
- **Target Main Baseline**: `origin/main` (`c44baccb30642f1b17e3bf8bd81142e51f2e2375`)
- **Release Baseline**: `release/2026-12-27` (`23f8733e924451ce7f54b2dfbc985272b63ca115`)

## Verified Facts

- `git merge-tree --write-tree --merge-base=6c8107309877159554d9603da61aa033482e3441^ origin/main 6c8107309877159554d9603da61aa033482e3441` exits `0` with tree `36803dc6eda9b4ab488638a79d3421a4937f2715`; the commit itself replays cleanly.
- The staging-chunk GOV-DOC-001 failure (run `52116807070`, job `161152206414`) came from `test_root_departures_push_skips_while_pull_request_rejects_d7_d8`: on main, `scripts/check_bilingual_docs.py::check_normative_root_departures` only had `if exception: return []` and did not call `declaration_applicable()`, so push events reported departures instead of `[]`.
- Release's `scripts/bilingual_pairing.py` already has `if exception or not declaration_applicable(): return []`; main's monolith lacked the guard.
- Root-cause fix: main PR `https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4924` adds the `declaration_applicable()` guard to main's `check_normative_root_departures`. Verification with #4386's test file overlaid on main: 40 tests OK for `push`, `pull_request`, and unset `GITHUB_EVENT_NAME`; main's own suite 68 tests OK.
