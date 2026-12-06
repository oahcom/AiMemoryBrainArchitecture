# Session role / use case

Implementation authoring for AID-2026-1017, covering GitHub Issues
#2819 and #2820.

The work corrected release approval prompt construction for the
daytime integration branch model, introduced explicit integrated
and candidate PR classification, injected the authoritative main
required-status-check inventory, and enforced single-turn automated
Owner review output.

The implementation also added bilingual Owner I instructions,
dedicated regression tests and test-reachability workflow integration.

Builder ChatGPT Session ID:
6b14dff3-6c84-83ec-944c-092ad94f26dd

## Actual AI input

The recovered Builder session is:

6b14dff3-6c84-83ec-944c-092ad94f26dd

The PR description independently records the same Builder Session ID.

The earliest available harvested user message is truncated. Its
available beginning is:

"已在本地 worktree 落盘并实测，发现以下 3 个问题需要你修复："

The harvested record reports 1,109 original characters but exposes
only the first 295 characters. Consequently, the complete initiating
instruction cannot be certified as a verbatim prompt.

The following subsequent user instructions were recovered in full.

### Recovered input — message 1796530908.368274

The user identified a regression in
_load_required_status_checks and three incorrect regression-test
string assertions.

The required inventory-selection correction was:

- Do not require effective_from for a single active inventory.
- If len(active) == 1, select active[0].
- If multiple active entries all have non-empty string effective_from
  values, select the entry with the greatest effective_from.
- Otherwise select active[-1], consistent with release_train.py.
- Continue failing closed for malformed JSON, empty contexts and
  missing active inventory.

The user also required corrections to three mismatched assertions
in test_release_approval_prompts.py:

- Replace the incorrect "already MERGED" expectation with the
  actual explicit-classification wording.
- Match "must NOT independently justify rejecting".
- Check the actual prohibition phrase for INPUTS REQUIRED.

The user requested the complete corrected regression test file,
including a test proving that an active inventory without
effective_from can still be loaded.

### Recovered input — message 1796531067.262952

The user reported:

- 65/65 local unit tests passing.
- release_approval.py: 983 lines.
- test_release_approval_prompts.py: 329 lines.
- owner-session-v2.md: 52 lines.

The user then reported that
scripts/ci/test_release_approval_prompts.py was not reachable
through any workflow.

The requested correction was to add the following workflow step:

- Self-test A-I release approval prompt regressions
- python3 -m unittest scripts/ci/test_release_approval_prompts.py -v

### Original initiating prompt limitation

The original complete instruction that initiated the implementation
of #2819 and #2820 was not available in the recovered transcript.

The reconstructed prompt-v1.md therefore records the operative
requirements but is not certified as a verbatim historical snapshot.

executed_prompt_provenance remains NOT_VERIFIED.

## AI-visible output

The actual PR #2824 diff was retrieved from GitHub.

The following four files were changed.

### 1. scripts/ci/release_approval.py

The diff adds:

- DEFAULT_REQUIRED_CONTEXTS_PATH.
- REQUIRED_CONTEXTS_REPO_PATH.
- _normalize_pr_numbers().
- _load_required_status_checks().
- _validate_required_status_checks().
- Optional keyword-only integrated_prs.
- Optional keyword-only candidate_prs.
- Optional keyword-only required_status_checks.
- Integrated/candidate PR classification.
- Exact main required-status-check injection.
- Single-Turn Automated Release Train Mode Override.
- Mandatory AIMBA_RELEASE_APPROVAL output instructions.

The required-check inventory loader handles trusted refs,
repository inventory loading and missing-file fallback.

Malformed inventory data and invalid contexts fail closed.

The default classification path explicitly avoids guessing
individual PR states.

### 2. 14-ai-development/prompts/owners/I/owner-session-v2.md

The actual diff adds the English and Chinese
Single-Turn Automated Release Train Mode Override.

The original interactive clarification requirements remain.

The override requires a structured approval block regardless
of APPROVE or REJECT.

### 3. scripts/ci/test_release_approval_prompts.py

A dedicated regression test module was added.

The tests cover:

- Issue #2819 classification behavior.
- Required status-check inventory.
- Invalid PR classifications.
- Invalid required-check inputs.
- Issue #2820 single-turn override.
- Mandatory structured approval output.
- Bilingual Owner I instructions.
- Required-check fallback and fail-closed behavior.
- Backward compatibility.

### 4. .github/workflows/test-reachability.yml

The actual diff adds the dedicated regression test invocation
to the workflow.

## Coordinator verification

GitHub PR metadata confirms:

Repository:
oahcom/AiMemoryBrainArchitecture

PR:
#2824

Base:
40afc35eb83761aa0f64dac893198bb064542a49

Head:
f487629ab6a6d82ad5ec55fb38162bfa8fbdeaaa

The retrieved changed-file list contains exactly:

- .github/workflows/test-reachability.yml
- 14-ai-development/prompts/owners/I/owner-session-v2.md
- scripts/ci/release_approval.py
- scripts/ci/test_release_approval_prompts.py

Verified CI observations:

- Session Evidence self-test (head): SUCCESS.
- Test reachability: SUCCESS.
- Session Evidence: FAILURE.
- Repository hygiene (hard gate): FAILURE.

The Session Evidence failure contains:

INCOMPLETE: Issue #2819: Issue body was edited at or after
this PR's first cross-reference; declaration at reference time
cannot be established.

The retrieved timestamps are:

- PR creation: 2026-12-06T04:25:46Z
- Issue #2819 last update: 2026-12-06T08:41:41Z
- Issue #2820 last update: 2026-12-06T08:41:42Z

The CI failure is therefore not explained solely by the missing
Work Item ID. The Issue temporal-provenance requirement is an
independent outstanding blocker.

The PR description reports 65/65 local tests passing and
150/150 test files reachable. These local results have not
been independently reproduced in this evidence review.

## Not verified

1. The complete original initiating prompt.
2. Verbatim equivalence between prompt-v1.md and the originally
   executed prompt.
3. The final SHA-256 of prompt-v1.md.
4. The final byte count of prompt-v1.md.
5. Successful final Session Evidence validation.
6. Resolution of the Issue #2819 temporal-history blocker.
7. Independent review and Owner acceptance.

The prompt snapshot provenance must remain NOT_VERIFIED unless
the original executed bytes can be recovered.

The real Builder session UUID is recorded above. Do not replace
it with an invented session identifier.

The prompt hash and byte count must be calculated from the
final committed prompt snapshot bytes.
