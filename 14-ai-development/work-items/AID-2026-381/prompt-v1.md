---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-381/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Prompt snapshot is an authoring reference. Exact transmission provenance has not been independently verified."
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
    canonical_scope: "Repair instructions for AID-2026-381: correct 15 root-relative Markdown references without changing prose meaning."
    canonical_scope_id: "ai-development/aid-2026-381-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "prompt"
      - "markdown"
      - "relative links"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务：修复 20 条悬空 Markdown 相对链接（逐字编辑块）

## 角色

你是 `oahcom/AiMemoryBrainArchitecture` 的修复作者。你没有仓库读写权限，不能浏览、不能执行命令。你唯一的输出是**逐字编辑块**：把给出的“原始整行”整行替换为“新整行”。

## 背景

仓库刚落地一个收缩型 ratchet（`scripts/ci/check_markdown_link_integrity.py`）。它把每个 `引用方路径<TAB>原始目标字符串` 作为**集合元素**去重——同一个文件里同一目标出现多次也只算一条，因此**要让基线收缩，必须替换该文件里该目标的每一次出现**。

基线共 20 条，位于 `scripts/ci/baselines/dangling-markdown-refs.txt`。下面是逐字证据（来自 `origin/main` 的 git blob，行号为该 blob 内的 1-based 行号）。

## 逐字证据

### E01 — `01-system-architecture/forget-fence-and-completion-contract.md` → `forget-fence-operation-and-publication-gate.md`

行 203（逐字，含缩进）：

```text
[forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md) is normative for D semantics of CR-P1-01 / D-REV-P1-003. It refines, and does not weaken, §§3–9 above.
```

行 225（逐字，含缩进）：

```text
D-owned operation-level Phase 3.6 linearization, Producer Work state machine, Fence/Permission dual-validation rules, implementation-neutral Storage semantic requirements, 12-case Fault/Race Proof Matrix and D/E/Storage OPEN Decision Register are specified in [forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md), Phase 3.6 — Forget Fence Linearization & Atomicity Semantics.
```

同名文件存在于全树：`03-memory-brain/forget-fence-operation-and-publication-gate.md`（另有 `docs/en/03-memory-brain/...` 与 `docs/zh-CN/03-memory-brain/...`）。该目标出现 **2 次**（行 203、225），两行都必须改。


### E02 — `01-system-architecture/system-architecture-specification.md` → `../../docs/en/01-system-architecture/system-architecture-specification.md`

行 40（逐字，含缩进）：

```text
- English counterpart: [System Architecture Specification](../../docs/en/01-system-architecture/system-architecture-specification.md)
```

同名文件存在于全树：`docs/en/01-system-architecture/system-architecture-specification.md`（另有根 `01-system-architecture/system-architecture-specification.md`）。


### E03 — `01-system-architecture/system-architecture-specification.md` → `../../docs/zh-CN/01-system-architecture/system-architecture-specification.md`

行 41（逐字，含缩进）：

```text
- Chinese counterpart: [系统架构规范](../../docs/zh-CN/01-system-architecture/system-architecture-specification.md)
```

同名文件存在于全树：`docs/zh-CN/01-system-architecture/system-architecture-specification.md`。


### E04 — `03-memory-brain/memory-brain-guide.md` → `../../docs/en/03-memory-brain/memory-brain-guide.md`

行 41（逐字，含缩进）：

```text
- English counterpart: [Canonical Memory Brain Architecture Guide](../../docs/en/03-memory-brain/memory-brain-guide.md)
```

同名文件存在于全树：`docs/en/03-memory-brain/memory-brain-guide.md`。


### E05 — `03-memory-brain/memory-brain-guide.md` → `../../docs/zh-CN/03-memory-brain/memory-brain-guide.md`

行 42（逐字，含缩进）：

```text
- Chinese counterpart: [权威记忆大脑架构指南](../../docs/zh-CN/03-memory-brain/memory-brain-guide.md)
```

同名文件存在于全树：`docs/zh-CN/03-memory-brain/memory-brain-guide.md`。


### E06 — `03-memory-brain/memory-brain-overview.md` → `forget-fence-and-completion-contract.md`

行 207（逐字，含缩进）：

```text
D is authoritative for the durable ForgetOperation identity, target references, suppression fence/generation, canonical dependency inventory, producer registration barrier, target-progress evidence and canonical-domain suppression proof. D does not authorize the operation, decide retention/backup/external-recipient policy, attest remote physical erasure, or declare global system Forget complete. I supplies the governing authorization and completion policy. E/F/G/H own their local execution and acknowledgement mechanics. The detailed contract is [forget-fence-and-completion-contract.md](forget-fence-and-completion-contract.md).
```

同名文件存在于全树：`01-system-architecture/forget-fence-and-completion-contract.md`（另有 `docs/en/01-system-architecture/...`、`docs/zh-CN/01-system-architecture/...`）。


### E07 — `03-memory-brain/memory-lifecycle-manager.md` → `forget-fence-and-completion-contract.md`

行 216（逐字，含缩进）：

```text
Fence installation is monotonic and idempotent by ForgetOperation ID. A worker crash cannot lower the fence or regress a confirmed target. Unknown inventory, expired producer lease without recovery evidence, unreachable required target, cursor gap or missing acknowledgement leaves the operation in progress/blocked. A retry resumes from durable registrations and target checkpoints; it does not restart with a weaker inventory snapshot. See [forget-fence-and-completion-contract.md](forget-fence-and-completion-contract.md).
```

同名文件存在于全树：`01-system-architecture/forget-fence-and-completion-contract.md`。


### E08 — `05-memory-runtime/retrieval-engine.md` → `phase-3.5-forget-suppression-and-cursor-consumption.md`

全树**无**同名文件（`git ls-tree -r --name-only origin/main` 中不存在该 basename）。

该目标字符串在 `origin/main` 的该文件里**已不存在**：`origin/main` 已由提交 `f732d3a4c`（`docs(runtime): disclose that the Phase 3.5 forget-suppression contract is unsubmitted and not restored`）改成披露写法。`origin/main` 现有相关行（逐字，行 150）：

```text
The detailed owner/consumer contract is in [Phase 3.5 Runtime Forget Suppression and Typed Cursor Consumer Contract](../docs/governance/documentation-gaps.md) (unsubmitted and not restored; see [documentation gaps](../docs/governance/documentation-gaps.md)). This supplement supersedes any earlier provisional wording in this file where the two differ.
```

基线仍记录它，是因为本分支基于 `87c4ae9d0`（落后 main 两个提交），本分支工作树里的对应行（逐字，行 149）：

```text

```

**结论方向**：这条在 `origin/main` 已被同一模式修复；本 PR rebase 到 main 后基线自动收缩。若你要给块，必须与 main 的既有写法**逐字一致**，否则 rebase 会冲突。请明确选择 SKIP 并说明“origin/main 已修复，rebase 后自动消失”。

### E09 — `05-memory-runtime/working-set-and-cache.md` → `phase-3.5-forget-suppression-and-cursor-consumption.md`

全树**无**同名文件。`origin/main` 已由 `f732d3a4c` 改成披露写法，现有相关行（逐字，行 145）：

```text
The detailed contract and conformance cases are in [Phase 3.5 Runtime Forget Suppression and Typed Cursor Consumer Contract](../docs/governance/documentation-gaps.md) (unsubmitted and not restored; see [documentation gaps](../docs/governance/documentation-gaps.md)). This addendum supersedes earlier provisional wording where inconsistent.
```

本分支工作树里的对应行（逐字，行 144）：

```text

```

**结论方向**：同 E08。

### E10 — `14-ai-development/work-items/AID-2026-040/prompt-v1.md` → `AID-2026-040/manifest.yaml`

行 147（逐字，含缩进）：

```text
| [AID-2026-040](AID-2026-040/manifest.yaml) | E1–E8 engineering entry gate measurement and CI custody evidence | USER-PRINCIPAL-DELEGATED | DOC/R1 | REGISTERED | [prompt-v1](AID-2026-040/prompt-v1.md) | `14-ai-development/work-items/AID-2026-040/E1-E8-entry-gate-measurement-2026-11-21.md`; dev repo CI run `44880135760` | NOT_ASSIGNED | NOT_ASSIGNED |
```

同名 basename 在全树大量存在（每个 work item 各有一份）；真实文件 `14-ai-development/work-items/AID-2026-040/manifest.yaml` 存在。但本文件位于 `14-ai-development/work-items/*/prompt-*.md`（记录类），见硬约束 C3。


### E11 — `14-ai-development/work-items/AID-2026-040/prompt-v1.md` → `AID-2026-040/prompt-v1.md`

行 89（逐字，含缩进）：

```text
- Prompt carrier `14-ai-development/work-items/AID-2026-040/prompt-v1.md`.
```

行 98（逐字，含缩进）：

```text
### Deliverable 2 — `14-ai-development/work-items/AID-2026-040/prompt-v1.md`
```

行 147（逐字，含缩进）：

```text
| [AID-2026-040](AID-2026-040/manifest.yaml) | E1–E8 engineering entry gate measurement and CI custody evidence | USER-PRINCIPAL-DELEGATED | DOC/R1 | REGISTERED | [prompt-v1](AID-2026-040/prompt-v1.md) | `14-ai-development/work-items/AID-2026-040/E1-E8-entry-gate-measurement-2026-11-21.md`; dev repo CI run `44880135760` | NOT_ASSIGNED | NOT_ASSIGNED |
```

同名 basename 在全树大量存在；真实文件 `14-ai-development/work-items/AID-2026-040/prompt-v1.md` 存在（就是本文件）。该目标出现 3 次（行 89、98、147）。记录类，见 C3。


### E12 — `14-ai-development/work-items/AID-2026-330/prompt-v1.md` → `AID-2026-287/manifest.yaml`

行 167（逐字，含缩进）：

```text
| [AID-2026-287](AID-2026-287/manifest.yaml) | Record the Capacity Alignment Ruling on the Allocation of Governance Capacity Between Records and Product Implementation | USER-PRINCIPAL-DELEGATED | DOC/GOVERNANCE / R1 | DISPATCHED — PROPOSED decision record; four rulings A1–A4 with falsifiers; no code, gate, workflow or branch-protection change; nothing merged | `AID-2026-287-PROMPT` v1 → `prompt-v1.md`; SHA-256 `9044c0fb487e91babdf100678b9ed859aee3111c63692c8317cefd73763df19c`, `11534` bytes; structured snapshot, provenance `NOT_VERIFIED` | Two ruling files (zh source + en counterpart) and the four work-item records; INDEX row; no upstream normative text edited | NOT_ASSIGNED — no independent exact-Head review recorded | PENDING — no Owner acceptance asserted; #1341 and #1349 remain OPEN |
```

同名 basename 在全树大量存在；真实文件 `14-ai-development/work-items/AID-2026-287/manifest.yaml` 存在。记录类，见 C3。


### E13 — `docs/en/01-system-architecture/forget-fence-and-completion-contract.md` → `forget-fence-operation-and-publication-gate.md`

行 203（逐字，含缩进）：

```text
[forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md) is normative for D semantics of CR-P1-01 / D-REV-P1-003. It refines, and does not weaken, §§3–9 above.
```

行 225（逐字，含缩进）：

```text
D-owned operation-level Phase 3.6 linearization, Producer Work state machine, Fence/Permission dual-validation rules, implementation-neutral Storage semantic requirements, 12-case Fault/Race Proof Matrix and D/E/Storage OPEN Decision Register are specified in [forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md), Phase 3.6 — Forget Fence Linearization & Atomicity Semantics.
```

同名文件存在于全树：`docs/en/03-memory-brain/forget-fence-operation-and-publication-gate.md`。该目标出现 **2 次**（行 203、225），两行都必须改。这是 E01 的英文镜像，改动必须与 E01 语义一致。


### E14 — `docs/en/03-memory-brain/README.md` → `forget-fence-and-completion-contract.md`

行 61（逐字，含缩进）：

```text
7. [Forget Fence and Completion Contract](forget-fence-and-completion-contract.md) — D-owned suppression and proof boundary.
```

同名文件存在于全树：`docs/en/01-system-architecture/forget-fence-and-completion-contract.md`。


### E15 — `docs/en/03-memory-brain/memory-brain-overview.md` → `forget-fence-and-completion-contract.md`

行 208（逐字，含缩进）：

```text
D is authoritative for the durable ForgetOperation identity, target references, suppression fence/generation, canonical dependency inventory, producer registration barrier, target-progress evidence and canonical-domain suppression proof. D does not authorize the operation, decide retention/backup/external-recipient policy, attest remote physical erasure, or declare global system Forget complete. I supplies the governing authorization and completion policy. E/F/G/H own their local execution and acknowledgement mechanics. The detailed contract is [forget-fence-and-completion-contract.md](forget-fence-and-completion-contract.md).
```

同名文件存在于全树：`docs/en/01-system-architecture/forget-fence-and-completion-contract.md`。这是 E06 的英文镜像。


### E16 — `docs/en/09-security-governance/security-and-identity-overview.md` → `../../14-ai-development/work-items/AID-2026-107/evidence.md`

行 179（逐字，含缩进）：

```text
The authoritative Phase 3.5 I-owned mapping and its decision approval status have not been restored as submitted normative documents. Their historical references are `phase-3.5-global-identity-forget-governance.md` and `governance-decision-register.md`; both are unsubmitted and not restored. See [documentation gaps](../../governance/documentation-gaps.md) and [AID-2026-107 evidence](../../14-ai-development/work-items/AID-2026-107/evidence.md).
```

目标解析：`docs/en/09-security-governance/` + `../../14-ai-development/...` = `docs/14-ai-development/work-items/AID-2026-107/evidence.md`，**不存在**。真实文件存在两处：`14-ai-development/work-items/AID-2026-107/evidence.md`（根）与 `docs/en/14-ai-development/work-items/AID-2026-107/evidence.md`。

仓库既有约定（`docs/en/**` 内指向根 `14-ai-development/` 的写法，逐字抽样）：`../../../14-ai-development/work-items/AID-2026-003/manifest.yaml`、`../../../14-ai-development/work-items/INDEX.md`。同行的 `[documentation gaps](../../governance/documentation-gaps.md)` 解析到 `docs/governance/documentation-gaps.md`，是**存在**的，不要动它。


### E17 — `docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md` → `forget-fence-operation-and-publication-gate.md`

行 203（逐字，含缩进）：

```text
[forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md) 对 CR-P1-01 / D-REV-P1-003 的 D 语义具有规范效力。它细化但不削弱上文 §§3–9。
```

行 225（逐字，含缩进）：

```text
D 拥有的 Phase 3.6 操作级线性化、Producer Work 状态机、Fence/Permission 双重校验规则、与实现无关的 Storage 语义要求、12 项 Fault/Race Proof Matrix 和 D/E/Storage OPEN Decision Register，均在 [forget-fence-operation-and-publication-gate.md](forget-fence-operation-and-publication-gate.md) 的 “Phase 3.6 — Forget Fence Linearization & Atomicity Semantics” 中规范性定义。
```

同名文件存在于全树：`docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate.md`。该目标出现 **2 次**（行 203、225）。这是 E01 的中文镜像。


### E18 — `docs/zh-CN/03-memory-brain/README.md` → `forget-fence-and-completion-contract.md`

行 61（逐字，含缩进）：

```text
7. [Forget Fence 与完成契约](forget-fence-and-completion-contract.md) — D 拥有的抑制和证明边界。
```

同名文件存在于全树：`docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md`。


### E19 — `docs/zh-CN/03-memory-brain/memory-brain-overview.md` → `forget-fence-and-completion-contract.md`

行 210（逐字，含缩进）：

```text
D 对持久化 ForgetOperation 身份、目标引用、抑制 Fence/Generation、Canonical 依赖清单、Producer Registration Barrier、目标进度证据和 Canonical Domain 抑制证明拥有权威。D 不授权操作、不决定 Retention/Backup/外部接收方策略、不证明远端物理擦除，也不宣布全系统 Forget 完成。I 提供治理授权和完成策略。E/F/G/H 拥有各自本地执行与确认机制。详细契约见 [forget-fence-and-completion-contract.md](forget-fence-and-completion-contract.md)。
```

同名文件存在于全树：`docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md`。这是 E06 的中文镜像。


### E20 — `docs/zh-CN/09-security-governance/security-and-identity-overview.md` → `../../14-ai-development/work-items/AID-2026-107/evidence.md`

行 191（逐字，含缩进）：

```text
The authoritative Phase 3.5 I-owned mapping and its decision approval status have not been restored as submitted normative documents. Their historical references are `phase-3.5-global-identity-forget-governance.md` and `governance-decision-register.md`; both are unsubmitted and not restored. See [documentation gaps](../../governance/documentation-gaps.md) and [AID-2026-107 evidence](../../14-ai-development/work-items/AID-2026-107/evidence.md).
```

同 E16：解析到 `docs/14-ai-development/...`，不存在；真实文件 `14-ai-development/work-items/AID-2026-107/evidence.md` 与 `docs/zh-CN/14-ai-development/work-items/AID-2026-107/evidence.md` 都存在。注意：本 zh-CN 文件这一行是**英文原文**（与 en 镜像逐字相同），不要顺手翻译。


## 披露写法的仓库先例（逐字，供改写引用句时照抄语气）

`05-memory-runtime/runtime-overview.md` 行 60：

```text
**Phase 3.5 dependency review:** D/E/I/G/H/C/B owner-branch contracts are present and were re-read at the exact heads historically recorded in `phase-3.5-forget-suppression-and-cursor-consumption.md` (unsubmitted and not restored; see [GAP-01](../docs/governance/documentation-gaps.md)). F's consumer semantics are DECIDED; callable cross-module schemas, Storage realization and runtime conformance remain OPEN. No wire schema is frozen by this document.
```

`05-memory-runtime/runtime-overview.md` 行 149：

```text
The normative F consumer matrix, retrieval-stage suppression matrix, cache/Working Set invalidation contract, index rebuild contract and ten conformance specifications are historically associated with `phase-3.5-forget-suppression-and-cursor-consumption.md` (unsubmitted and not restored; see [documentation gaps](../docs/governance/documentation-gaps.md)).
```

即：`X 见 ` + 反引号包裹的 `<historical-file-name>` + `（unsubmitted and not restored；见 [documentation gaps](../docs/governance/documentation-gaps.md)）`。

## 硬约束

- **C1 不新建任何文件。** 不许为了消除悬空而造空文件、占位文件、`.gitkeep`、目录 README。目标的正确修法只有两种：改到真实路径，或改写为披露句。
- **C2 不改变任何句子的规范含义。** 只允许改链接目标（`](...)` 里的路径），或把“指向不存在文件”的引用改写成“历史引用 / 未提交、未恢复”的披露句（照抄上面先例的语气）。不许增删规范性论断，不许改链接文字，不许改标点体系。
- **C3 记录快照不改。** 若某条落在 `14-ai-development/work-items/*/prompt-*.md`、`session-evidence*.md` 这类记录/快照文件里，**不要改**，输出 `|SKIP===` 加一行理由（记录快照，改动破坏逐字性，应保留在基线）。E10/E11/E12 属于这一类。
- **C4 双语镜像。** `01-system-architecture/`、`03-memory-brain/`、`05-memory-runtime/` 下的 Canonical 文档改动，必须在同一 PR 带上 `docs/en/` 与 `docs/zh-CN/` 镜像的对应句子。本次基线里 E01/E06 的镜像（E13/E17、E15/E19）都在，**必须同时给块**；若某个镜像不存在对应句子，明确说明并给出判断。不要引入只改一侧的块。
- **C5 不要碰同行其他链接。** 例如 E16/E20 那行的 `../../governance/documentation-gaps.md` 是有效的，保持逐字不变。
- **C6 行内只给“整行”替换。** `---OLD---` 必须是给出的那一行**逐字全文**（含行首缩进、列表符号 `- ` / `7. `、行尾标点），不能截取片段，不能重排空格，不能把 `—`（U+2014）换成 `-`，不能把 `§§3–9` 里的 `–`（U+2013）换成 `-`，中文标点保持全角。
- **C7 同一文件同一目标出现多次时，每处给一个独立块**（E01/E11/E13/E17 各 2–3 处），否则基线不会收缩。

## 输出契约

先给“分类表”：每条一行 `E01 … E20`，格式 `E01 path:line → 类别（根目录写错 / 指向不存在文件 / 记录快照不改 / 已在 origin/main 修复）`。不要写计划、不要写实施步骤、不要写总结段落。

然后按 E01…E20 顺序给块，块格式**严格**如下（`===FILE:` 行里的路径是仓库根相对路径，用正斜杠）：

```
===FILE: <仓库根相对路径>|REPLACE===
---OLD---
<逐字原文整行>
---NEW---
<逐字新文整行>
===END===
```

不改的条目输出：

```
===FILE: <仓库根相对路径>|SKIP===
<一行理由>
===END===
```

- 不要用 ```yaml / ```markdown / ```text 之类的围栏包住 `---OLD---` / `---NEW---` 的内容。
- 不要在任何块里加解释性注释。
- 中文段落逐字照抄证据里的字符，不要“顺手修正”原文里看起来别扭的地方。

