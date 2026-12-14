# Executed Prompt Snapshot — AID-2027-1131

## 1. Task identity / 任务标识

- **Work Item ID:** `AID-2027-1131`
- **Prompt ID / version:** `AID-2027-1131-PROMPT` / `v1`
- **Accountable Owner:** Architecture Governance
- **Sponsor / Attribution:** `USER-PRINCIPAL-DELEGATED`
- **Implementer:** Implementing AI session `779aa16a-d172-426a-8000-202612120330`; independent reviewer(s): separate cold-start session, pending assignment
- **Repository / branch:** `oahcom/AiMemoryBrainArchitecture` / `docs/legacy-c3-docs-metadata-batch-20261212`
- **Task class / risk:** `DOC/GOVERNANCE` / `LOW` (`R1`)
- **Owning carrier:** Issues `#991`, `#1804`, `#1842` (Refs `#1875`); PR `#3985`

## 2. Goal and boundaries / 目标与边界

**Objective:** Land a single legacy documentation, metadata, and CI gate remediation batch targeting `release/2026-12-12` to resolve Issues `#991`, `#1804`, and `#1842` (Refs `#1875`), close Wave-51 R1 findings on `C5_INDEX_PROMPT_PLACEHOLDER` and `check_prompt_commit_trace.py` initial-registration eligibility, and maintain complete `AID-2027-1131` governance evidence.

**In scope:**
- `#991`: Align `docs/en/14-ai-development/AI-EXEC-001.md:157` with the F-006 anchor in L18 and `14-ai-development/AI-EXEC-001.md:152` (with DM-01 `document_metadata` frontmatter on the bilingual pair).
- `#1804`: Resolve legacy unresolved `__PROMPT_BYTES__` / `__PROMPT_BLOB_SHA__` placeholders in `14-ai-development/work-items/INDEX.md` (`AID-2026-385`, `AID-2026-444`), enforce fail-closed `C5_INDEX_PROMPT_PLACEHOLDER` without silent baseline grandfathering in `scripts/ci/check_work_item_documentation_links.py`, and add regression tests in `scripts/test_check_work_item_documentation_links.py`.
- `#1842`: Record the 2026-11-30 `main` branch `strict=true` transition observation and verbatim external adjudication in `14-ai-development/governance/protection-change-records/records/README.{en.,}md` without mutating immutable `PCR-2026-001..004` ledger entries.
- Prompt-commit-trace guard: Enforce `implementation.status` check in `scripts/ci/check_prompt_commit_trace.py` so `IMPLEMENTED` work items cannot bypass commit traceability via `prompt_commit_trace_initial_registration: true`, with unit test coverage in `scripts/ci/test_prompt_commit_trace_initial_registration.py` wired in `.github/workflows/gates.yml`.
- Work Item bundle: `14-ai-development/work-items/AID-2027-1131/{manifest.yaml,prompt-v1.md,session-evidence.md}`.

**Out of scope / Non-goals:**
- Zero `crates/**` modifications; no touches to `main`, branch protection settings, or immutable `PCR-2026-001..004` YAML entries.
- No net line increase on any existing Python file `>= 1000` lines (including `scripts/ci/test_check_prompt_commit_trace.py`).
- No unilateral PR merge, release promotion, or Owner ratification claim.

## 3. Context and dependencies / 上下文与依赖

- **Target base branch & pinned SHA:** `release/2026-12-12` (`f94672bc821368861de3e97bbacef293c9b67efd`).
- **Governing contracts:** `14-ai-development/AI-EXEC-001.md`, `14-ai-development/AI-EXEC-002.md` (§§2–4, 7), `00-governance/bilingual-documentation-policy.md` (`GOV-DOC-001`), and `GOV-DOC-002` (`document_metadata`).
- **State of knowledge:**
  - `DECIDED`: `AI-EXEC-002.md` mandates the seven structural sections mapped to the 12/15 content obligations and the eight-state lifecycle vocabulary (`PROPOSED / IMPLEMENTED / VERIFIED / REVIEWED / ACCEPTED / MERGED / BLOCKED / NOT RUN`).
  - `DECIDED`: `INDEX.md` lines 52 (`AID-2026-385`, `5525` bytes) and 436 (`AID-2026-444`, blob `a393ad6b225afb464bd75eb8b65b5c397fb4449d`) hold actual verifiable prompt files whose digests and byte counts are computable directly from Git.
  - `OPEN`: Independent cold-start review on final exact HEAD and Owner acceptance remain pending until CI and review complete.
  - `TO_VALIDATE`: All local unit tests, test reachability, bilingual, source-revision pointer, document-management, hygiene, WICU, and session-evidence gates on the final commit SHA.

## 4. Constraints and execution guidance / 约束与执行指导

**Authority & hard constraints:**
- Implementing session may edit only in-scope files on branch `docs/legacy-c3-docs-metadata-batch-20261212`; approval authority remains with Architecture Governance / Product Owner.
- Do not silently grandfather unresolved `__PROMPT_*__` placeholders in `INDEX.md`.
- Do not allow `IMPLEMENTED` (or `VERIFIED`/`REVIEWED`/`ACCEPTED`/`MERGED`) work items to pass `initial_registration_eligible` without commit traceability.
- Keep all new/modified `.py` files `< 1000` lines and maintain zero net line increase on existing `>= 1000L` `.py` files.
- Never fabricate test results, commit SHAs, approvals, or independent review verdicts (`NOT RUN` must never be reported as `PASS`).

**Required execution steps:**
1. Inspect baseline files, `INDEX.md` placeholders, `check_work_item_documentation_links.py`, `check_prompt_commit_trace.py`, and `AID-2027-1131` bundle.
2. Plan bounded fixes for `#991`, `#1804`, `#1842`, and Wave-51 R1 P1-01/P1-02/P1-03 without exceeding scope or file-size limits.
3. Apply code, doc, test, workflow, and work-item metadata updates, synchronizing exact `prompt-v1.md` SHA-256, byte count, and Git blob SHA.
4. Execute all unit tests and mandatory governance gates locally against the committed HEAD.
5. Push with `--force-with-lease` and report exact HEAD SHA and exit codes.

## 5. Acceptance and deliverables / 验收与交付物

**Observable acceptance criteria:**
1. `check_work_item_documentation_links.py` blocks all unresolved `__PROMPT_*__` placeholders in `INDEX.md` with zero silent grandfathering, and `INDEX.md` contains zero `__PROMPT_*__` placeholders.
2. `check_prompt_commit_trace.py` rejects `IMPLEMENTED` (and post-implementation) work items from `initial_registration_eligible`, verified by unit tests wired in `.github/workflows/gates.yml`.
3. `AID-2027-1131/manifest.yaml` keeps pre-merge `implementation.status: IN_PROGRESS` consistent with `prompt_commit_trace_initial_registration: true` and `prompt_file_commit_sha: null`, with synchronized `prompt_sha256`, `prompt_bytes`, and `prompt_file_blob_sha`.
4. `AID-2027-1131/prompt-v1.md` implements all 7 `AI-STD-001 §5.1` structural sections per `AI-EXEC-002.md`.
5. All unit tests, `check_test_reachability.py`, bilingual, source-revision pointer, document-management, repository hygiene, WICU, pure-architecture redlines, and `session_evidence.validate` exit `0`.

**Deliverables:**
- `14-ai-development/AI-EXEC-001.md` & `docs/en/14-ai-development/AI-EXEC-001.md`
- `14-ai-development/governance/protection-change-records/records/README.{en.,}md`
- `14-ai-development/work-items/INDEX.md`
- `scripts/ci/check_work_item_documentation_links.py` & `scripts/test_check_work_item_documentation_links.py`
- `scripts/ci/check_prompt_commit_trace.py` & `scripts/ci/test_prompt_commit_trace_initial_registration.py`
- `.github/workflows/gates.yml`
- `14-ai-development/work-items/AID-2027-1131/{manifest.yaml,prompt-v1.md,session-evidence.md}`

## 6. Evidence and review / 证据与审查

**Verification commands:**
- `python3 -m unittest scripts/test_check_work_item_documentation_links.py scripts/ci/test_check_prompt_commit_trace.py scripts/ci/test_prompt_commit_trace_initial_registration.py tests/test_check_protection_change_records.py`
- `python3 scripts/ci/check_test_reachability.py`
- `python3 scripts/check_bilingual_docs.py`
- `python3 scripts/check_source_revision_pointers.py`
- `python3 scripts/check_document_management.py --require-changed <BASE_SHA>`
- `python3 scripts/ci/check_repository_hygiene.py --base <BASE_SHA> --head <HEAD_SHA>`
- `python3 scripts/ci/check_work_item_uniqueness.py --base <BASE_SHA> --head <HEAD_SHA>`
- `python3 scripts/ci/check_work_item_documentation_links.py --baseline <BASE_SHA> --tree <HEAD_SHA>`
- `python3 scripts/ci/check_prompt_commit_trace.py --base <BASE_SHA> --head <HEAD_SHA>`
- `python3 scripts/ci/pure_arch_policy.py`
- `python3 -m scripts.governance.session_evidence.validate`

**Git workflow & review boundary:**
- Commit on `docs/legacy-c3-docs-metadata-batch-20261212`, target PR `#3985` -> `release/2026-12-12`, push via `git push --force-with-lease`.
- Independent review must be conducted in a separate cold-start session against the final exact HEAD SHA; `review.status` remains `PENDING` until recorded independently.

## 7. Stop conditions and coordination / 停止条件与协调

**Stop & escalate immediately if:**
- Target PR `#3985` is not `OPEN`, target base is not `release/2026-12-12`, or PR age `< 30m`.
- Any edit would touch forbidden paths or add net lines to any `>= 1000L` Python file.
- Any mandatory local test or governance gate fails and cannot be resolved cleanly within scope.

**Escalation & final report schema:**
- Escalate to Architecture Governance / Product Owner via PR `#3985` and tracking Issues `#991`, `#1804`, `#1842`.
- Final report must include PR disposition status, exact 40-character `head_sha`, unit test counts/exit codes, and all 6 gate exit codes.
