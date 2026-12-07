# Session Evidence — AID-2027-050

## Session role / use case

Documentation-contract review and session-evidence registration for PR #2847
(Memory Brain canonical store + Storage physical consistency convergence).

This session reviewed the repository facts, the failing CI jobs, the metadata
constraints and the permitted change boundary. It does not claim authorship of
the architecture addenda and does not assert owner acceptance of them.

implementing_ai_session: 6b1527c4-9148-83ee-b0a9-adbf63d008cb

## Session evidence reference(s)

- conversation:6b1527c4-9148-83ee-b0a9-adbf63d008cb
- commit:120f144b475a5e3da11fdd7dc43d04321a1951b1
- ci-run:47625244767

The conversation identifier is the live ChatGPT session that produced the
review verdict. The commit reference is the PR head that was reviewed. The CI
reference is the Session Evidence workflow run that failed at that head; it is
an observed run, not a successful verdict.

## Actual AI input

The executed prompt is retained verbatim as
`14-ai-development/work-items/AID-2027-050/prompt-v1.md`.

- sha256: `14ce86f948ff6e1220d67eb8ad454b0affde23f2665dbcba5df5d4597d8980a7`
- bytes: 8319

It contains the frozen PR facts (base and head SHAs, the six-file diff), the
verbatim failing-check output for the four red jobs, the base-revision noise
evidence, the permitted change boundary, the AID facts and the exact questions
put to the session.

## AI-visible output

The session returned a convergence verdict with: (a) `decision_status`
correction from `Approved` to `Under-Review` for the six changed copies, with
the four base-revision GOV-DOC-002 findings left untouched; (b) a session
evidence registration proposal; (c) a replacement PR body that removes the
nonexistent path claim and adds the required fields; (d) an execution order
with per-step verdicts.

The full reply is retained in the operator archive outside the repository
(sha256 `a133a189901ac8842d1bf8f40bb9248a7a4cc6c9f264925ec556d9ffb2a60c78`,
31774 bytes). It is not copied into the tree because it contains operator
scratch paths, not repository content.

## Verification boundary

This record establishes the prompt snapshot and the reply digest above.

It does not establish:

- that the original architecture addenda were authored in this session;
- implementation conformance, production durability, crash recovery or
  restore safety;
- D, I, Storage or Architecture Governance acceptance;
- that any failing check passes after the change; every verdict must come from
  fresh CI observations at the final head.

## Revisions after independent cold-start review

Round 1 independent review returned REJECT with one P1 and one P2 finding.
Both were corrected in this work item and re-verified locally:

- F-01 (P1, PR-introduced): the manifest declared no document outside
  `work-items/`, failing `C3_DOC_EXTERNAL_TO_WORK_ITEMS` at the exact head.
  The six changed document copies are now declared with `relationship:
  normative`; `check_work_item_documentation_links.py --baseline
  40afc35eb83761aa0f64dac893198bb064542a49` reports `enforced=1
  grandfathered=411 violations=0`.
- F-02 (P2, contract gap): the SC-13 pre/post-activation suppression gate now
  explicitly prohibits canonical mutations (revision writes, aggregate-head
  changes, lifecycle transitions, deletion, ProducerWork/outbox emission,
  administrative writes) on an activated but unreconciled restore target, in
  all three language copies; the bilingual gate still passes.

## Review status

Independent cold-start review of PR #2847: round 1 = REJECT (0 P0 / 1 P1 /
1 P2). Round 1 findings were corrected and reviewed again at the new head;
the verdict for this head must come from fresh exact-head reviews.
