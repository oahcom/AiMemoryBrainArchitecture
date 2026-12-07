---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-043 Session Evidence — docs/07-agent-integration bilingual convergence

## Session identity

implementing_ai_session: 6b15113e-e2c8-83e8-b481-867149e019a4
session_reference_status: RECORDED

## Session role / use case

Normative content production for the pure-architecture M11 track: converge the
`docs/en/07-agent-integration` / `docs/zh-CN/07-agent-integration` mirror set and
put three candidate contract pairs under document management.

- Producing session: ChatGPT `6b15113e-e2c8-83e8-b481-867149e019a4` (account
  `acct1`), reached through `chatgpt-send`. Every normative sentence, status
  value, family table row and front-matter value in the delivered files was
  produced there.
- Executing session: OpenCode / 9Router Hermes local coordinator. It created the
  worktree, dispatched ten prompt turns, verified each `SEARCH`/`REPLACE` block
  against the frozen tree, applied it, ran the repository gates and recorded the
  results. It wrote no normative text of its own; where the two roles diverged
  the coordinator stopped and asked.
- Baseline: `40afc35eb83761aa0f64dac893198bb064542a49`.

## Actual AI input

Ten turns were dispatched. Each began with the mandatory tool-self-check line
`P0 Mandatory Reminder …` and then one bounded task. Turn 1 is the snapshot in
`prompt-v1.md`. The remaining nine are recorded here by their verbatim task
lines, because they are what actually drove the deliverable:

1. `# 任务：AIMB 纯架构 M11 赛道（docs/07-agent-integration 双语镜像收敛）` —
   establish the frozen baseline, the eighteen writable paths, the prohibited
   paths, and the four content themes (inference boundary, applied evidence
   contract, causal order, telemetry model).
2. `# 批次 1（只做这一对文件）` — accept the split, fix
   `agent-integration-architecture-completion.md`, withdraw the unattested
   `Approved` claim, translate the missing 4.3 in full.
3. `# 批次 1 / 第 2 轮：做完整逐节审计并交付两份完整文件` — define what
   "equivalent" means (same normative statement set, same values, same strength)
   and require a per-section verdict.
4. `# 批次 1 / 第 3 轮：只输出 SEARCH/REPLACE 块，不要再评审计表` — replace the
   unachievable whole-file format with anchored blocks, after two turns had
   returned audit tables instead of files.
5. `# 已落地 + 批次 2：三个无元数据文件对，只做 front matter` — report the
   batch-1 gate readings, then add `document_metadata` to the six files that
   carried none, under a schema-bounded field set.
6. `# 批次 2 续：基线澄清 + 已改好的锚点` — correct the producing session's
   belief that a remote VM checkout was the baseline, and supply the exact first
   lines of all six files.
7. `# 批次 2 收口：六个块全部命中，但触发 DM-12，需要改成 source-less 组` — feed
   back the DM-12 error and the fact that the root-level contracts do not exist,
   and require `source: NO_AUTHORITATIVE_SOURCE` with a shared
   `source_absence_reason`.
8. `# 批次 3A：telemetry-model 与 inference-boundary-model 两对` — per-section
   equivalence verdicts.
9. `# 批次 3B：guide / overview / applied-evidence 三对` — per-section
   equivalence verdicts.
10. `# 批次 3C：guide 的单侧改动被双语门禁拒了，需要成对修改` — feed back
    `requires all counterparts changed in this PR` and let the producing session
    choose between widening the English sentence or reverting the Chinese one.
11. `# 追加授权：把 AID-2027-043 的证据记录与登记行纳入本 PR` — the coordinating
    Owner directive of 2026-12-06 scoped this PR to the M11 files **plus** the
    `14-ai-development/work-items/AID-2027-043/` evidence package and this work
    item's single row in `14-ai-development/work-items/INDEX.md`, because Session
    Evidence, the work-item claim check and index membership are required gate
    inputs. That is additional authorization granted after the executed prompt was
    issued; it is not a rewrite of `prompt-v1.md`.
12. `# 恢复 prompt-v1.md 的原始快照` — the Owner directive of 2026-12-06 held that
    an executed prompt must not be edited in place, required restoration of its
    originally registered bytes, and required later corrections to live outside the
    prompt snapshot.
13. `# 基线数量复核：三对无元数据文件，不是四个` — measured on the frozen baseline
    `40afc35e`, `docs/en/07-agent-integration` and `docs/zh-CN/07-agent-integration`
    each hold three `.md` files without `document_metadata`: three pairs, six files.
    The original prompt's count of four does not match the measurement; the measured
    result is recorded here and the prompt snapshot is not rewritten.

## Scope authorization

The writable scope actually used in the original M11 documentation work is the two
documentation directories the executed prompt authorized, plus the work item's
evidence package and its single INDEX registration row under the earlier Owner
authorization recorded in turns 11-13. This evidence repair is additionally governed
by the Owner's formal 2026-12-06 Wave 22 narrow exemption, preserved verbatim in
`owner-authorization-2026-12-06.md`. The exact paths permitted for this repair are:

- `14-ai-development/work-items/AID-2027-043/**`
- `14-ai-development/work-items/INDEX.md`, limited to the AID-2027-043 row

Every other `14-ai-development/**` path remains prohibited. `00-governance/**`,
`scripts/**`, `.github/**`, and all Rust code remain prohibited. The later Owner grant
supersedes only the contradictory prohibition in the immutable `prompt-v1.md`; it
does not amend or rewrite that historical prompt snapshot.

`prompt-v1.md` has not been rewritten: its bytes remain those of the first registered
snapshot, blob `c306a2cce35d06782d9efaa83b0f9a029a4022ba`, 4391 bytes. Facts that
surfaced after the prompt was issued are recorded in this session evidence, never
written back into the prompt snapshot.

## Owner authorization — controlling narrow exemption (2026-12-06 Wave 22)

The Owner's formal written authorization is preserved verbatim in
`owner-authorization-2026-12-06.md` and is the controlling authorization for
this evidence repair. The exact permitted paths are:

- `14-ai-development/work-items/AID-2027-043/**`
- `14-ai-development/work-items/INDEX.md`, limited to the AID-2027-043 row

No other `14-ai-development/**` path is authorized. `00-governance/**`,
`scripts/**`, `.github/**`, and all Rust code remain prohibited. This later
Owner grant supersedes only the contradictory prohibition in the immutable
original `prompt-v1.md`; the original prompt is not rewritten or represented as
having contained the waiver. The exact current task and Owner authorization
prompt snapshot is `owner-authorization-2026-12-06.md` (SHA-256
`95c8a2c5a1310e7f89c725344a201a14923c23ef470bb8ebcf4acc99584d4956`, 1979 bytes,
Git blob `16d11d2710aca771ca50a759fce382e01e3db741`).

## AI-visible output

The producing session returned anchored `SEARCH`/`REPLACE` blocks, one
equivalence verdict per pair, and the reason for each change. Verbatim samples:

- Missing section, turn 3: *"英文源文件确实包含独立的 4.3「Logical BMCP families
  and delivery truth」，中文镜像缺少该节；因此中文原 4.3 必须顺延为 4.4。"*
- Refusal to fabricate, turn 3: *"我不能把目前这份答复标记为已完成的两份完整覆盖
  文件 … 因此这里不伪造「完整文件」代码块。"*
- Wrong baseline, turn 5: *"GitHub 默认分支中的文件内容与远程 VM
  `/home/ubuntu/AiMemoryBrainArchitecture` 的检出内容一致，但 VM HEAD 是
  `112b3aaf…`，不是你报告的本地提交 `b09cf8fed2`"* — the coordinator had to state
  that the VM working tree is not a source of truth.
- Correct catch, turn 5: *"其中两份英文文件的实际开头是两行 HTML 注释、空行，然后
  才是 `#` 标题"* — verified true, and it changed the anchor for two pairs.
- Equivalence verdicts, turns 8 and 9: `telemetry-model`, `inference-boundary-model`,
  `agent-integration-overview`, `applied-evidence-contract` each returned
  `EQUIVALENT` with the sections walked; `agent-integration-guide` returned one
  narrowing (below).
- The narrowest finding, turn 9: *"英文 §10 要求 `Stale/unknown authority fails
  closed`，涵盖权威过期或未知；中文写成「权限过期或状态未知」，把 `authority`
  收窄为「权限」"*.

## Measured local results

| Command | Result |
|---|---|
| `check_document_management.py --root .` | `INCOMPLETE: no rule violations in 1531 classified documents, but 124 governed documents are still unclassified` (exit 2; pre-existing backlog, zero errors in this PR's paths) |
| `check_bilingual_docs.py` (BASE_SHA `40afc35e`, head = branch) | `PASS (10 changed paths inspected)` |
| `check_bilingual_docs_full.py` | 74 violations, identical to the 74-entry frozen baseline; none in this PR |
| `check_approved_status_provenance.py --root .` | four edited files `RETIRED` (allowed); the `NEW`/`CHANGED` rows are the pre-existing `TYPE_OWNERSHIP` / `architecture-freeze-v3` debt |
| heading parity per pair | 31/31, 14/14, 43/43, 7/7, 17/17, 26/26 and the three phase pairs unchanged |
| §12 source inventory parity | 29 entries on each side, no duplicates |

## Identifier history

The claim was first created as `AID-2027-020`, bound to this pull request. A
cross-batch check then showed that identifier colliding with an in-flight
allocation in another track, and an Owner ruling reassigned this work item to
`AID-2027-043`. The `AID-2027-020` claim ref cannot be deleted (the ruleset
forbids ref deletion and update), so it remains an occupied identifier with no
manifest; this record states the fact rather than hiding it. Everything in this
directory, the INDEX row and the pull-request declaration use `AID-2027-043`.

## Boundary

The original M11 deliverable covers documentation and front-matter changes only.
This later evidence repair is separately authorized by the Owner Wave 22 narrow
exemption and is limited to AID-2027-043/** plus its single INDEX row. Neither
workstream changes runtime behaviour or claims BMCP conformance, Owner approval,
or production activation. The `Approved` / `approver: "Architecture Governance"`
values withdrawn on four files were applied by the #1993 labelling script; no
signature existed for them and none is claimed here.
