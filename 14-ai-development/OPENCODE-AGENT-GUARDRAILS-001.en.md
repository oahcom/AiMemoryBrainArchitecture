---
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Repository Owner (@oahcom) — Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "56b265ac38e8c22d70f2df6d19510bf6e508477fb899d7010b64ffd3f85bb927"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3107 Owner Ratification — https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3107#issuecomment-7533570737"
        - "PR #2791 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2791"
        - "PR #2933 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2933"
        - "PR #3033 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3033"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Historical owner ratification in Issue #3107#issuecomment-7533570737 is preserved per GOV-DOC-002 Rule L1 for the prior approved_version hash only. The body was subsequently modified (PR #3157; aligned to the verified three-job gate and governance-state contract in PR #4177): approval_applicability is Not-Applicable-To-Current-Version and modification_status is Pending-Reapproval, while usage_status remains Active for operational loading by opencode.json per GOV-DOC-002 §4.3.1."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "OpenCode Agent Guardrails 001 — English canonical normative contract"
    canonical_scope_id: "ai-development/opencode-agent-guardrails-001"
    canonical_scope_keywords:
      - "opencode-agent-guardrails-001"
      - "opencode"
      - "agent guardrails"
      - "english"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# OpenCode Agent Guardrails 001

- Document ID: OPENCODE-AGENT-GUARDRAILS-001
- Version: 1.1
- Operational Usage Status: ACTIVE (loaded by repository-root `opencode.json`; `usage_status: Active` per GOV-DOC-002 §4.3.1)
- Approval Status: Pending Reapproval (`modification_status: Pending-Reapproval`, `approval_applicability: Not-Applicable-To-Current-Version`; the historical 2026-12-09 Owner ratification in Issue #3107 applies only to the recorded `approved_version` hash, not to this revised body)

**Chinese counterpart / 中文对应文档:** [OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

**Activation:** The repository-root `opencode.json` loads this document and its Chinese counterpart as OpenCode instructions. Keep both language files semantically aligned.

## 1. Five Hard Red Lines

1. **Locked main:** `lock_branch: true` on `main` is a GitHub repository-level server-side protection; local documents or configuration cannot rewrite it. The agent's enforceable hard boundary is never to attempt a push to `main` or merge a PR. After all three required checks are green and both independent reviewers have each emitted the exact plain-text line `Final Verdict: APPROVE` in the required two consecutive zero-defect rounds, post the complete 11-field `AIMBA_REVIEW_EVIDENCE` comment in the PR conversation and stop for human/release-gate handling. Never unlock, bypass, push, or merge.
2. **Independent evidence:** Never self-review, simulate an independent reviewer in the authoring session, forge or alter evidence, fabricate test results, or reuse stale SHA-bound approvals.
3. **Bilingual governance:** Never add or modify an unpaired `.md` under governed `00-*` through `14-*` roots. Follow `GOV-DOC-001`; paired normative changes require `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
4. **Architecture integrity:** Preserve all 24 invariants in `00-governance/architecture-invariants.md`. Before debugging, designing, editing code, or reviewing, first inspect and understand the original code's design intent, boundary contracts, and invariants; never patch symptoms blindly or silently erode existing contracts. Treat the 14-crate ↔ 14-document mapping as non-normative navigation only (`01-system-architecture/system-boundaries.md` §3.5); it is not an architecture requirement and `crates/**` has zero architecture authority. Never create phantom crates; the three ghost modules belong to `memory-runtime`.
5. **Issue scope and tests:** Implement only the explicitly claimed Issue scope. Never expand scope, weaken/delete/bypass tests, reduce assertions, or change expected behavior merely to make tests pass.

## 2. Three-Step Safe Loop

1. **Start with an Issue and audit:** Create/identify the GitHub Issue before implementation; atomically claim it with `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>`. Before coding, answer all six mandatory engineering-audit questions in the Issue:
   - What exact problem is solved?
   - What is the measured/estimated resolution rate, and what remains unsolved?
   - What real-world tests and verification were performed, with evidence?
   - How much complexity is introduced (files, branches, dependencies, states, and maintenance burden)?
   - How is complexity governed, and what hidden bugs or failure modes remain?
   - Does every change address the verified root cause 100%, with no unrelated scope?
   Read `.aimba/baseline_digest.md`, record the exact active `origin/release/YYYY-MM-DD` SHA, and create a clean task branch from that active release branch (`main` is reserved for release-train promotion only).
2. **Build and preflight:** Keep the diff within Issue scope and inspect every changed path. **Windows PowerShell Guardrail (F-01):** Any command containing `$`, `$_`, pipes (`|`), or nested quotes MUST first be written as UTF-8 to `C:\Users\Administrator\AppData\Local\Temp\opencode\*.ps1` or `*.py` and executed via `powershell -File` or `python -X utf8`; inline `powershell -Command` nested escaping is forbidden to prevent outer-shell variable/quote swallowing. Run relevant local tests; verify bilingual pairing and `GOV-DOC-001`; confirm the 24 invariants remain intact and the module/doc-map gate still passes. Before boarding/batching, compare the complete changed-path set against every candidate/open PR in the same release batch; any path overlap blocks boarding until explicitly resolved and rechecked. Never claim tests not run.
3. **Handoff and stop:** Open a PR targeting today's active `release/YYYY-MM-DD` branch (never target `main` directly; `main` is reserved for release-train promotion only). When governed bilingual documents apply, include `BILINGUAL-MANIFEST: COMPLETE`. Wait for all three required checks of the verified three-job gate (`.github/workflows/pr-gate.yml`) on the exact HEAD: `GOV-DOC-001 structural checks`, `BMCP conformance suite (hard gate)`, and `Test reachability`. Then conduct the three-party, six-dimension review: author/worker plus **two strictly independent cold-start review sessions** (distinct sessions, no shared authoring context or role simulation). Both reviewers must each complete the full six dimensions in **two consecutive rounds** with zero defects/findings, and **both (2/2) must emit the exact plain-text line `Final Verdict: APPROVE` in each round**. Any finding, ambiguity, HEAD/scope change, or missing dimension resets the consecutive-round count to zero. Only after all three required checks are green and this 2/2 two-round condition is met may the complete 11-field `AIMBA_REVIEW_EVIDENCE` be posted as a PR comment; then stop and leave handling to the human/release gate. Never self-approve, push `main`, merge a PR, or perform release actions.

## 3. Required Reading

- [Local OpenCode Launch Guide (EN)](LOCAL-OPENCODE-LAUNCH-001.en.md) and [Chinese counterpart](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)
- [PR Governance](PR-GOVERNANCE-001.md)
- [Global ChatGPT Session Contract v2 (EN)](prompts/global/chatgpt-session-contract-v2.en.md) and [ZH](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 Orchestrator Contract v2 (EN)](prompts/global/gemini-l0-orchestrator-contract-v2.en.md) and [ZH](prompts/global/gemini-l0-orchestrator-contract-v2.zh-CN.md) (operational active contract; `v1` is retained solely as an immutable historical `prompt-snapshot.baseline`)

## 4. Release Owner Authority

Release-level approvals come from impacted Module Owners B–I, with Security/Governance Owner I co-triggered whenever its bilateral triggers apply, plus Chief Release Owner A. Do not describe this as Module Owners A–I plus Chief A.

## 5. Manual Startup Fallback

If OpenCode does not recognize the repository-root `opencode.json` or its `instructions` array, start from the repository root and explicitly inject the bilingual guardrails and launch guide as the initial prompt:

```bash
opencode run "$(cat 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.en.md 14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)"
```

Do not proceed with implementation unless the three instruction documents have been loaded/read; if the command is unavailable, open `opencode` and paste the same concatenated contents as the first instruction message.


## AIMBA_REVIEW_EVIDENCE Schema (11 Fields)

The parser in `scripts/ci/release_train.py` on `main` defines five machine-required fields: `head_sha`, `worker_session`, `reviewer_1`, `reviewer_2`, and `verdict`. The first four must be non-empty; `head_sha` must be at least 12 hexadecimal characters and match the PR HEAD; `verdict` must equal `APPROVE_2X`; and the three session IDs must be distinct. In production, the session verifier additionally validates the worker/reviewer provenance, durable receipts, and archived reviewer approvals.

The following six fields are governance/audit enhancements, not mandatory for the basic parser: `reviewer_1_reply_sha256`, `reviewer_2_reply_sha256`, `reviewer_1_prompt_sha256`, `reviewer_2_prompt_sha256`, `reviewer_1_reply`, and `reviewer_2_reply`. When supplied, hashes and raw replies must be the exact values from the durable provenance records; never invent or reuse them. The full evidence object therefore has exactly these 11 field names (no additional `pr_number` or `repo` JSON keys; those are verifier context).

Complete JSON shape example (illustrative placeholders only; replace every ID, SHA, and reply with the real evidence before posting):

```html
<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"0123456789abcdef0123456789abcdef01234567","worker_session":"11111111-1111-4111-8111-111111111111","reviewer_1":"22222222-2222-4222-8222-222222222222","reviewer_2":"33333333-3333-4333-8333-333333333333","verdict":"APPROVE_2X","reviewer_1_reply_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_2_reply_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_1_prompt_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_2_prompt_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_1_reply":"Final Verdict: APPROVE","reviewer_2_reply":"Final Verdict: APPROVE"} -->
```

**Review Evidence CLI (`oahcom/aimba-release-train`):**
- Pre-review prompt check: `python3 scripts/ci/publish_review_evidence.py prompt-check --help`
- Verify, record, and publish evidence: `python3 scripts/ci/publish_review_evidence.py submit --help` (manual: `oahcom/aimba-release-train` `docs/RELEASE_TRAIN_MANUAL.en.md` / `docs/RELEASE_TRAIN_MANUAL.zh-CN.md`)
