# AID-2026-1873 Session Evidence

## Identity declaration

implementing_ai_session: 6b150e45-84f8-83e8-adcd-8fdf1a5a06ab

## Session role

The manifest records `6b150e45-84f8-83e8-adcd-8fdf1a5a06ab` with the declared role `implementation_authoring` and `session_reference_status: RECORDED`. This role-to-session association is RECORDED / NOT INDEPENDENTLY VERIFIED. The PR description also lists `conversation:6b151378-4bd4-83ea-8ba7-0b66bb0e81b8`; its role is NOT ASSERTED and its output provenance is NOT INDEPENDENTLY VERIFIED. Neither session reference is evidence of independent review or approval.

## Actual AI input

The executed prompt is committed byte-for-byte at
`14-ai-development/work-items/AID-2026-1873/prompt-v1.md`
(SHA-256 `354fbf3d5a1583861bd7f7a43a5107ccba28a8c039b75127bfd7e0d5e3267cc1`, 8427 bytes).
It opens with the mandatory tool reminder, then assigns the authoring role, the frozen base
commit, the original writable scope (`08-bmcp-protocol/**` only), the six required CI checks,
and four protocol task groups, followed by the hunk-only output shape. The prompt itself does
not contain the six-question self-check or the complexity-reduction gate; those were added and
executed by the subsequent convergence workflow.

## AI-visible output

The protocol text committed by PR #2852 is the repository artifact under review. The claim that the recorded authoring session generated or returned the exact committed hunks is NOT INDEPENDENTLY VERIFIED. The immutable prompt snapshot and its SHA-256, byte-count, and Git-blob pins verify the identity and bytes of the prompt artifact only; they do not verify session identity, prompt delivery or execution, or authorship of the committed output. The local document-management, bilingual, line-ending, and protocol-index check results are recorded in `manifest.yaml` as verification records; they do not establish model-output provenance. Independent six-dimension review of the exact, validly bound merge candidate is required before any merge claim.


## Scope and governance clarification

The original `prompt-v1.md` (lines 9–16) restricts authoring changes to `08-bmcp-protocol/**` and expressly excludes `14-ai-development/**`; that historical prompt remains unchanged as the executed input. The three files under `14-ai-development/work-items/AID-2026-1873/` — `manifest.yaml`, `prompt-v1.md`, and this `session-evidence.md` — are procedural evidence carriers required by `.github/workflows/session-evidence.yml`. The workflow invokes the Session Evidence validator, which resolves declared evidence paths in the PR head tree, validates manifest session-evidence entries, and verifies the executed prompt snapshot and its blob pins. These artifacts are distinct from business-scope changes: all business-scope edits in this PR remain confined to `08-bmcp-protocol/**`. AID-2026-1873 is registered through its manifest under the manifest-backed registration rules adopted by PR #2940; no shared `14-ai-development/work-items/INDEX.md` edit is required. This registration is not an authorization, waiver, or scope exception. No separate Owner approval or delegated authorization is asserted by these artifacts. The three base references have distinct meanings and MUST NOT be conflated. The historical prompt-authoring baseline is `40afc35eb83761aa0f64dac893198bb064542a49`, recorded in the immutable `prompt-v1.md` and represented by `prompt_authoring_base_commit_sha`; it is not the PR target base. The historical PR contribution merge-base is `188a528b7c7b588f0a33707adfb7574ff40ed487`, represented by `base_commit_sha` with `base_commit_role: historical_pr_merge_base`; it is a historical contribution boundary, not a declaration of the current target branch tip. The PR target branch is `release/2026-12-07`, represented by `base_branch`. Its live tip and the GitHub PR `base.sha` are mutable repository state and are not pinned by this work-item manifest. Any coordination or review process requiring a current base must independently inspect the live branch and PR metadata at the relevant time. A branch advance does not invalidate this work item or its historical contribution merge-base. No approval or CI result may be transferred to a different base, head, or merge-candidate tree.

## V2 review finding and notification-scope remediation

The V2 independent review identified a normative scope defect in the modern Streamable HTTP request-metadata rules: the previous wording applied mandatory standard-header validation and the `-32020 HeaderMismatch` requirement to every client HTTP POST, including Notification Objects. The MCP 2026-07-28 specification does not define those standard metadata-header requirements for notification POSTs. The contract was corrected in both `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` and `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md`.

The correction scopes standard request-metadata validation and mandatory `-32020 HeaderMismatch` handling to client-originated Request Objects. It separately records notification POST acceptance as HTTP 202 with an empty body, and rejection as an HTTP error status with an optional JSON-RPC error object without an `id` in the HTTP error body. Such an optional no-`id` payload is not a JSON-RPC response to the notification. The bilingual contracts also align the related notification and response-ID clauses in Sections 2.3, 3.1, 3.2, 3.4, and 3.5.

Static verification performed after the correction:
- `git diff --check` completed without whitespace errors.
- The diff from the pre-remediation head `846616fab3da14ed77a7830ff9537e39e7418434` contains exactly the two transport-contract files.
- The diff from comparison base `188a528b7c7b588f0a33707adfb7574ff40ed487` remains within the nine previously authorized PR paths.
- `python -X utf8 scripts/ci/check_line_endings.py` passed: 3661 files inspected, 0 violations.
- `python -X utf8 08-bmcp-protocol/scripts/check_protocol_index.py` passed: missing=0, extra=0, duplicate=0, invalid=0.
- `python -X utf8 scripts/check_bilingual_docs.py`, when run with the required `BASE_SHA`, `HEAD_SHA`, and `PR_BODY` values, is the bilingual structural/pairing gate. It checks document pairing and structural declarations; it does not prove semantic equivalence or notification transport behavior.
- The separate notification-scope text assertion recorded with this remediation checks that the two contract files contain the Request Object metadata scope and the Notification Object exception clauses. This is a static text assertion only, not a runtime test.

Notification-path runtime behavior is NOT VERIFIED. This repository contains no Streamable HTTP transport implementation, HTTP endpoint, or notification POST execution path. The existing BMCP conformance suite does not exercise this transport behavior. Adding an executable transport implementation or test harness would require changes to paths outside this PR's authorized scope. No runtime pass, transport interoperability result, or notification POST execution is claimed by this evidence.

The immutable authoring input remains `14-ai-development/work-items/AID-2026-1873/prompt-v1.md`. This remediation and its verification record are subsequent work; they do not amend or replace that original prompt snapshot or its SHA-256, byte-count, and Git-blob pins.
