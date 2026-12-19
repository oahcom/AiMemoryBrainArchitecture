---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3401"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3401 PG3-06 pure-architecture release train, review evidence schema, and BASELINE_PROMPT de-Rustification checklist; pending ratification."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/pure-arch-release-train-and-review-evidence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/pure-arch-release-train-and-review-evidence-contract.md"
---
# Pure-Architecture Release Train, Cold-Start Review Evidence, and Baseline Prompt Alignment Contract

- Source: [Normative source specification](../../../00-governance/pure-arch-release-train-and-review-evidence-contract.md)
- Source revision: 6d711195cecff130a6d52a0f348cd0c3e6312746
- Chinese counterpart: [纯架构三层发布列车、双轮冷启动审查证据与基线提示词对齐契约](../../zh-CN/00-governance/pure-arch-release-train-and-review-evidence-contract.md)

**Authority & Scope:** Governance contract under `00-governance/` tracking Issue #3401 (related: #1865). **Owner A (Architecture Authority)** and **`META_GOV` (Release Governance)** hold primary ownership; high-risk **Forget / Fence / Auth** changes MUST carry independent **Owner D + Owner I** dual approval. This contract strictly preserves the 24 architecture invariants (`I-01`–`I-24`).

## 1. Authoritative Standards

1. **SLSA v1.0–v1.2 Source Track & in-toto Statement v1:** Two-party reviewed provenance (`SLSA_SOURCE_TWO_PARTY_REVIEWED`) bound to exact commit digests.
2. **NIST SP 800-218 (SSDF v1.1) & SP 800-218A:** `PS.1.1`, `PS.2.1`, `PW.7.1`, and `PW.7.2` independent peer review and release gate verification.
3. **Release Engineering & GitHub Rulesets:** Three-tier release train (`Topic PR -> release/YYYY-MM-DD -> main`), branch protections, and artifact attestations.

## 2. Three-Repository Physical Isolation Boundary

| Repository | Normative Role | Allowlist | Denylist |
|---|---|---|---|
| `oahcom/AiMemoryBrainArchitecture` | Pure-architecture spec & `I-01`–`I-24` | `00-governance/`–`14-ai-development/`, `docs/{en,zh-CN}/`, governance validators | `crates/**`, `.rs` files, business `.py`, any 25th invariant |
| `oahcom/AiMemoryBrain` | Rust/Python runtime implementation | `crates/**`, runtime tests, pinned upstream spec SHA | Unpinned spec drift, modifying upstream invariants |
| `oahcom/aimba-release-train` | Read-only orchestration & gate runner | Release train scripts, evidence verifiers | Mutating spec files or bypassing `Owner A` sign-off |

Implementations in `oahcom/AiMemoryBrainArchitecture` MUST NOT add `crates/**`, `.rs` source files, or a 25th architecture invariant.

## 3. `.ai/BASELINE_PROMPT.md` De-Rustification Revision Checklist

To eliminate stale code-repo clauses in `.ai/BASELINE_PROMPT.md` without colliding with active PRs, the following exact line-level revisions MUST be applied in the post-merge alignment pass:
1. **Remove Required CI Rust checks:** Replace `rust-workspace-test` and `crate-layering` with pure-architecture bilingual, metadata (`GOV-DOC-001/002`), and `pure_arch_policy` gates.
2. **Remove `14 Rust crates` scope:** Replace `14 Rust crates map 1:1 to 14 spec layers` with the three-repository boundary defined in §2 (cross-referencing `oahcom/AiMemoryBrain` by immutable SHA).
3. **Remove `<1000`-line prod files rule:** Replace `<1000`-line production file checks with pure-architecture schema, bilingual parity, and zero-placeholder gates.

## 4. Three-Tier Release Train & 1-CST-Day Rollover Predicate

1. **Unidirectional Promotion:** Changes MUST promote strictly along `Topic PR -> release/YYYY-MM-DD -> main`. Ordinary topic PRs MUST NOT target `main` directly.
2. **1-CST-Day Rollover Window:** Using authoritative server date $D_{\text{today}}$ in `Asia/Shanghai (UTC+08:00)`, a release train branch `release/YYYY-MM-DD` ($D_{\text{branch}}$) is valid if and only if:
   $$\text{ValidTrainBranch}(D_{\text{branch}}, D_{\text{today}}) \iff (D_{\text{branch}} \le D_{\text{today}}) \land (D_{\text{today}} - D_{\text{branch}} \le 1\text{d})$$
   Future-dated branches ($D_{\text{branch}} > D_{\text{today}}$), expired branches ($D_{\text{today}} - D_{\text{branch}} > 1\text{d}$), or unreachable authoritative clocks MUST fail-closed.

## 5. `AIMBA_REVIEW_EVIDENCE` & `AIMBA_RELEASE_APPROVAL` Contracts

1. **`AIMBA_REVIEW_EVIDENCE` (JSON Schema Draft 2020-12 / in-toto Statement v1):** Machine-readable schema is defined at `00-governance/schemas/aimba-review-evidence.schema.json` (11 required fields: `pr_number`, `head_sha`, `merge_base_sha`, `ci_conclusion`, `session_evidence_conclusion`, `review_verdicts`, `finding_counts`, `session_identities`, `six_dimension_coverage`, `bilingual_manifest`, `ready_for_release`). When `ready_for_release == true`, the schema enforces `ci_conclusion == "SUCCESS"`, `session_evidence_conclusion` in `["PASS", "NOT_APPLICABLE"]`, `review_verdicts` cardinality `minItems == 2` and `maxItems == 2` with every round carrying `cold_start_verified == true`, `verdict == "CLEAN_PASS"`, `p0_count == 0`, and `p1_count == 0`, plus `parity_verified == true`. Because JSON Schema Draft 2020-12 cannot enforce cross-field equality or inequality, the companion semantic validator MUST additionally enforce: (a) both `review_verdicts[*].reviewed_head_sha` MUST equal top-level `head_sha` (and live `PR.head.sha` / `PR.merge_base`), (b) both reviewer sessions ($u_1, u_2$) MUST be pairwise distinct from `author_session_uuid` (`worker_session`, $u_0$) and from each other ($|\{u_0, u_1, u_2\}| = 3$), matching `session_identities.reviewer_session_uuids`, and (c) adversarial negative-case validation MUST reject stale `reviewed_head_sha != head_sha`, self-review (`u_1 == u_0` or `u_2 == u_0`), duplicate reviewer sessions (`u_1 == u_2`) or spoofed `distinct_session_count`, and `ready_for_release == true` with `session_evidence_conclusion == "FAIL"`, non-`CLEAN_PASS` verdicts, or nonzero `p0_count`/`p1_count`. Any new push or merge-base drift MUST invalidate prior evidence.
2. **`AIMBA_RELEASE_APPROVAL` (JSON Schema Draft 2020-12):** Machine-readable per-owner schema is defined at `00-governance/schemas/aimba-release-approval.schema.json` (6 required fields: `owner`, `release_sha`, `session_id`, `verdict`, `rejected_prs`, `summary`; `unevaluatedProperties: false`). Every affected `Owner B–I` domain plus Chief Release Owner `Owner A / META_GOV` MUST submit an `AIMBA_RELEASE_APPROVAL` record validating against this schema with `owner` in `["A".."I"]`, `release_sha == train_head_sha` (normalized lowercase 40-char hex `^[0-9a-f]{40}$`), non-empty `session_id`, `verdict == "APPROVE"`, `rejected_prs == []` (and on `verdict == "REJECT"`, `rejected_prs` MUST contain at least one positive PR integer), and a concrete non-empty `summary`. Any diff touching **Forget / Fence / Auth** MUST require bilateral coverage by both `Owner D` and `Owner I`. Because JSON Schema validates a single per-owner record and cannot enforce cross-record distinctness or external diff coverage, the companion semantic validator (`scripts/ci/release_approval.py`: `resolve_impacted_owners`, `parse_owner_approval`, `verify_all_owner_approvals`) MUST additionally enforce: (a) 100% coverage of independently determined diff-affected `Owner B–I` domains (including bilateral `Owner D` + `Owner I` on Forget/Fence/Auth diffs) plus `Owner A`, each bound to live `train_head_sha` via `release_sha`, (b) pairwise distinct cold-start `session_id` across all approving owners (including `Owner D` vs. `Owner I`) and distinct from any PR worker session, (c) non-boilerplate `summary` free of conflicting rejection phrases on `APPROVE`, and (d) adversarial negative-case validation MUST reject unknown/duplicate/missing fields, `release_sha` mismatch, reused or worker-colliding `session_id`, conflicting verdicts across blocks/comments, `APPROVE` with non-empty `rejected_prs` or `REJECT` with empty `rejected_prs`, or omitted diff-affected owners (including missing `Owner D` or `Owner I` on Forget/Fence/Auth diffs).

## 6. Falsifiable Governance Gates (`GATE-GOV-RT-01..06`)

| Gate ID | Verification Target | Pass Condition |
|---|---|---|
| `GATE-GOV-RT-01` | Pure-arch repo hygiene | Zero `crates/**`, zero `.rs`, zero 25th invariant, `.ai/BASELINE_PROMPT.md` checklist complete |
| `GATE-GOV-RT-02` | Three-tier train routing | Zero direct topic PRs targeting `main` |
| `GATE-GOV-RT-03` | 1-CST-day rollover guard | Future or expired `release/*` branches fail-closed |
| `GATE-GOV-RT-04` | Cold-start dual-review schema & semantic validator | Exactly 2 `CLEAN_PASS` rounds (`p0=p1=0`), `session_evidence_conclusion in {PASS,NOT_APPLICABLE}`, `|{u_0, u_1, u_2}| == 3` pairwise distinct; adversarial negative cases rejected |
| `GATE-GOV-RT-05` | Exact SHA & merge-base binding | Both `reviewed_head_sha == head_sha == PR.head.sha` and `merge_base_sha == PR.merge_base`; stale SHA or drift fails closed |
| `GATE-GOV-RT-06` | `AIMBA_RELEASE_APPROVAL` & D/I dual sign | Independently verified full `Owner B–I` + `Owner A` coverage via 6-field `AIMBA_RELEASE_APPROVAL` (`owner`, `release_sha`, `session_id`, `verdict`, `rejected_prs`, `summary`) with `verdict == "APPROVE"`, `release_sha == train_head_sha`, `rejected_prs == []`, pairwise-distinct cold-start `session_id`, bilateral `Owner D` + `Owner I` on Forget/Fence/Auth diffs, and negative-case rejection |
