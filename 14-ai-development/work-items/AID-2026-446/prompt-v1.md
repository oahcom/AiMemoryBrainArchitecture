---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Reconstructed implementation-task snapshot. The original platform-transmitted prompt bytes and provenance are not independently verified. Implementation and test measurements are operator-reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# SESSION-EVIDENCE-BLOCKER — task brief (executed prompt)

Subagent assignment, 2026-11-30. Repository `oahcom/AiMemoryBrainArchitecture`.

## Assignment

`Session Evidence` is the single largest blocker across the open pull requests.
At the moment of assignment 14 pull requests were open and seven carried a red
`Session Evidence` context:

```
#1724  MISSING: .../AID-2026-431/session-evidence.md: missing required section AI-visible output
#1723  MISSING: PR description: missing Related issue(s)
#1722  MISSING: PR description: missing per-Issue mapping table
#1721  MISSING: PR description: missing Related issue(s)
#1710  MISSING: .../AID-2026-356/manifest.yaml: duplicate field issue_refs
#1699  MISSING: .../AID-2026-429/session-evidence.md: missing Session role / use case
#1685  MISSING: PR description: missing per-Issue mapping table
```

Required work:

1. Fetch each failing job log and extract the raw `MISSING:` / `VIOLATION:` /
   `INCOMPLETE:` lines. Do not report counts only.
2. Classify each failure and decide whether it is a per-PR data problem or a
   validator/template defect. Give the criterion.
3. Send the classification to the ChatGPT adjudication session and execute its
   ruling verbatim. Rules must not be relaxed: a PR number is never an Issue
   number, `MISSING` is never downgraded to a warning, `effective_at` is never
   extended.
4. Fix only the defects inside this package's own scope. Other pull requests'
   data problems become a checklist for the coordinator; do not push to their
   branches.
5. Open a pull request and report only the head SHA.

## Constraints

- Windows PowerShell; WSL is forbidden.
- Read GitHub data through GraphQL first.
- Never poll check runs.
- Append findings to the round report after every step; never batch them.
- Do not relax a gate to turn a check green. Do not fabricate evidence.
