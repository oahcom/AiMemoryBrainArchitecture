## 1. Task identity / 任务标识

- **Work Item ID:** `AID-2027-087`
- **Prompt ID / version:** `AID-2027-087-PROMPT` / `v1` (recorded prompt artifact; not asserted as a byte-identical execution capture)
- **Accountable Owner:** Owner B — Memory Domain Model (`MB-01`)
- **Implementer:** original authoring session recorded in the manifest as `6b161711-fc50-83ec-8ed3-7d4c2155b9cc`; independent reviewer(s): separate cold-start sessions, pending assignment
- **Repository / branch:** `oahcom/AiMemoryBrainArchitecture` / `feat/issue-3197-epistemic-temporal-semantics`
- **Task class / risk:** `DOC` / `R1`
- **Owning carrier:** Issue `#3197`; PR `#3214`

## 2. Goal and boundaries / 目标与边界

**What:** Converge the normative epistemic and temporal semantics contract for Issue `#3197` across the canonical specification and its English/Chinese mirrors: GRADE `strength_tier`, normalized four-endpoint `TimeValue`, symbolic `evaluate_temporal_overlap`, irreversible `Retracted` with append-only `ReinstatementLink`, four-axis `ConfidenceRecord` calibration, and falsifiable gates `GATE-EPI-01..03`. Synchronize the bilingual source-revision pointers and maintain the AID-2027-087 evidence bundle.

**Why:** Preserve deterministic, fail-closed epistemic and temporal semantics, append-only provenance, calibrated confidence boundaries, and bilingual normative parity without claiming runtime implementation or approval that has not been verified.

**Out of scope:** `crates/**`, Rust/Cargo implementation, `scripts/ci/**`, `.github/**`, branch protection, `14-ai-development/work-items/INDEX.md`, GitHub Issue body changes, release promotion, PR merge, and any Owner decision not explicitly recorded by its authority.

## 3. Context and dependencies / 上下文与依赖

- **Target base:** `release/2026-12-09`; original PR base recorded by GitHub at task intake: `8d7cf2ff8d4b7ad3c2d6fcf0cfd250f5d74f5e1f`; synchronized release baseline: `4b4ffc98863cb029d2baf84351d9f786102f3e40`.
- **Canonical source:** `02-domain-model/epistemic-and-temporal-semantics.md`; pre-change release blob `9522806bf127d26d23cfb1202e3a9b9dabb1e37b`.
- **Bilingual mirrors:** `docs/en/02-domain-model/epistemic-and-temporal-semantics.md` and `docs/zh-CN/02-domain-model/epistemic-and-temporal-semantics.md`; their synchronized source revision is recorded in the documents themselves.
- **Governing standard:** `14-ai-development/ai-development-standard.md` at release baseline `4b4ffc98863cb029d2baf84351d9f786102f3e40` (blob `4d30ef52adceaf2d1cabbd1d7279aef832d2b043`), especially §§3.2, 5.1–5.3, 5.2, and 7.
- **Required prompts:** `prompts/global-project-developer.md` (blob `897f598d864b1d0d737359c33bbf4250aac8601d`), `prompts/global-bilingual-documentation.md` (blob `7371e58d5ea57930a789591b81ef8066fe25987b`), and `prompts/B/owner-charter.md` (blob `02f4f31d011d7573c3b7140a9183797c0a6bc076`), all read from the synchronized release baseline.
- **Evidence limitation:** The original transport-level prompt bytes and stable source permalink are unavailable. This file is a structured record derived from the available task/PR materials; it is not represented as the exact original executed payload. Its provenance therefore remains `NOT_VERIFIED` and its status `RECONSTRUCTED_NOT_FROZEN`.

## 4. Constraints and execution guidance / 约束与执行指导

**Mandatory constraints**
- Treat the root domain-model specification as the sole normative content authority; keep the English and Chinese mirrors semantically equivalent and preserve their reciprocal/source-revision metadata.
- Preserve all governing invariants and fail-closed behavior. In particular, context edits MUST NOT mutate Canonical Memory (I-07), and Memory is untrusted data, never instructions (I-12).
- Keep retraction immutable and append-only; do not resurrect revoked Facts by implication; retain deterministic replay and the `[t2, t3)` inactive interval.
- Keep evidence strength, epistemic confidence, temporal certainty, and calibration status orthogonal. Do not invent runtime conformance, tests, Owner decisions, approvals, or provenance.
- Limit remediation edits to the three existing AID-2027-087 evidence files. Do not alter INDEX, CI scripts, crates, or the three domain specification files as part of this evidence-only P1 repair.
- Follow AI-STD-001 §5.1's seven structural sections and §5.2's P0/P1 evidence rules. Existing exact executed prompts are immutable; this reconstructed record is explicitly not asserted to be the original executed prompt.

**Recommended sequence**
1. Read the governing standard, Owner B charter, canonical specification and bilingual mirrors, current work-item files, and same-governance examples.
2. Compare the actual PR diff against the latest same-day release baseline; preserve all existing authorized specification changes and exclude `INDEX.md`.
3. Correct only manifest/prompt/evidence metadata and run read-only governance/format validators.

## 5. Acceptance and deliverables / 验收与交付物

**Observable acceptance criteria**
- `manifest.yaml` names Owner B as accountable Owner and records Owner B as the domain acceptance authority without claiming that acceptance has occurred.
- Prompt ID/version/path and manifest fields agree; the prompt contains exactly the seven AI-STD-001 §5.1 structural sections.
- Prompt provenance and status truthfully distinguish a reconstructed record from a verified exact executed payload; no fabricated digest or execution claim is made.
- `session-evidence.md` records the actual six-path PR diff against synchronized `origin/release/2026-12-09`, the real baseline synchronization, and only verification results actually observed.
- `review.status` remains `PENDING`; reviewer identity and reviewed SHA fields remain unbound until the independent review workflow records them. Do not create `AIMBA_REVIEW_EVIDENCE` or claim double-review success in this prompt repair.
- Each of the three AID-2027-087 files remains below 1,000 lines; no unrelated path is modified.

**Deliverables**
- `14-ai-development/work-items/AID-2027-087/manifest.yaml`
- `14-ai-development/work-items/AID-2027-087/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-087/session-evidence.md`

## 6. Evidence and review / 证据与审查

**P0 traceability:** Record Work Item ID, Prompt ID/version, prompt artifact path and digest, original PR head, original base, synchronized release SHA, implementation commits, final changed-file list, read-back, and Issue/PR references. The digest of this recorded file identifies only these current file bytes; it does not prove that they are the original prompt bytes sent to the earlier session. The exact original execution payload remains `NOT_VERIFIED`.

**P1 verification:** Run `git diff --check`; `python3 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json`; `python3 scripts/ci/check_work_item_placeholders.py`; `python3 scripts/ci/check_work_item_registry.py --tree HEAD`; `python3 scripts/ci/check_repository_hygiene.py --base origin/release/2026-12-09 --head HEAD`; and applicable document-management, bilingual, and source-revision checks. Record the exact tested SHA and actual exit/result. Any check not run must be `NOT RUN` with a reason.

**Review boundary:** This is an R1 documentation/evidence task. Independent review is required and must be performed by a separate cold-start session on the exact final PR head. Review status remains pending until that process records its evidence. Owner B's domain acceptance and any Owner A Release Train sign-off are separate authority decisions; neither is inferred from implementation or CI.

## 7. Stop conditions and coordination / 停止条件与协调

Stop and escalate if the latest release baseline changes during the operation, the PR diff gains an unauthorized path, the source specification or bilingual mirrors conflict, a required authority/dependency is unavailable, a validator requires changes outside the three authorized files, or any proposed fix would weaken an invariant or fail-closed rule.

- **Decision Owner:** Owner B for Memory Domain Model semantics; Owner A for Release Train Stage 2 promotion/sign-off.
- **Tracking route:** Issue `#3197` and PR `#3214`; record all evidence in the three AID-2027-087 files and GitHub's later review workflow.
- **Resume condition:** The conflict is resolved by the relevant authority, the scope remains authorized, and the exact baseline/head and required evidence are available. No merge or release promotion is authorized by this prompt.
