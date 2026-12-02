---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt set (AID-2026-920)

Seven prompts were sent, one per ChatGPT conversation turn, each carrying the
full current text of the file it targeted. Every document line in this change
was authored by the receiving ChatGPT conversation; the operator only wrote the
prompts and applied the returned blocks byte-for-byte.

<!-- prompt file: rd-A-gitattributes.md | account: acct3 | conversation: 6b0f0606-7130-83ec-8c8e-d7a9c5fc4f49 | purpose: Full rewrite of .gitattributes after the 08 -text pin removal. -->
你是仓库文件修订者。下面用四个反引号给出 `D:\code\AiMemoryBrainArchitecture` 仓库里 `.gitattributes` 的**当前完整全文（逐字，含行尾空行）**。

任务：输出该文件的**完整新版全文**，除了 `<<<FILE>>>` / `<<<EOF>>>` 两行标记外，不要输出任何解释、不要代码围栏。

必须遵守（事实已由我实测确认，你不需要也无法自行验证仓库；验证由我执行，你只出正文）：

1. 整段删除以下两块内容：
   - 从 `# This is not a declaration that CRLF is acceptable.` 这一行起，到 `# Tracked in #836, #911.` 这一行为止的那整段 08 专属说明块（含块中所有 `#` 注释行、空注释行 `#`）；
   - 该段之后的一个空行，以及规则行 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md -text`。
2. 删除原因：该 08 文件已被 PR #2085 规范化成 LF，blob 由 `d83cde77e98db2e74cf6827d874b0babb4157304`（48073 字节，587 CR）变为 `331567bca23756a19e4266102855ff796083b3a2`（49831 字节，0 CR）。`.gitattributes` 自己写明的解除条件（「normalise 并在同一改动内重钉」）已触发，旧 pin 与旧说明都成了失真状态。
3. 保留 `# Frozen prompt artifacts are evidence…` 那段和 `14-ai-development/work-items/AID-2026-049/prompt-v1.md -text` 这一行；保留 `# --- Remaining CRLF exemption, with a removal condition ---` 那段里讲「11 个 CR=0 文件 + frozen prompt pin」的事实。
4. 删除后剩余文本必须**自洽**：不得再出现 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`，不得再出现 `d83cde77`，不得留下任何指向已删块的悬空引用。因此你需要按新事实改写受影响的行，至少包括：
   - `-text` 条目计数（原文写 `13 -> 2`，删掉 08 那条后只剩 frozen prompt pin 一条，计数与措辞要相应改对）；
   - `The other survivor is the frozen prompt pin above: a separate reason, not a debt.` 这类基于「两个 survivor」的表述，要改成只剩一个 survivor 的表述；
   - 「Remaining CRLF exemption」段的标题/措辞如与「现在只剩一个 exemption」不符，一并改对。
5. 风格保持原文：英文注释、`#` 前缀、短语级换行不超过约 78 列；不要新增与本次改动无关的规则或段落；文件以换行结尾。

输出格式（严格）：

<<<FILE>>>
（这里放完整的新版 .gitattributes 全文）
<<<EOF>>>

当前 `.gitattributes` 全文（逐字）：

````
# Line endings are a repository property, not an author property.
#
# Every text file this repository governs is LF in the object database, so a
# diff shows the change and not the host that produced it. Without this file a
# CRLF checkout commits CRLF blobs and the next one-line edit renders as a
# whole-file diff (see #766: +349/-349 for a 10-line change).
#
# `text=auto` normalises on add. The explicit per-type lines are redundant for
# the object database but make the intent readable and survive `text=auto`
# being turned off for a path by a later rule.

* text=auto

*.rs   text eol=lf
*.md   text eol=lf
*.py   text eol=lf
*.yml  text eol=lf
*.yaml text eol=lf
*.toml text eol=lf
*.sh   text eol=lf
*.json text eol=lf
*.css  text eol=lf
*.js   text eol=lf
*.ts   text eol=lf
*.html text eol=lf

# `14-ai-development/work-items/INDEX.md` is generated, not hand-edited:
#   python3 scripts/render_work_item_index.py --write
# It therefore gets no `merge=union` driver. Union kept both sides of a
# conflicting row and produced two rows for one AID, which is an invisible
# T-04 duplicate; a conflict here is now resolved by re-running --write.

# Frozen prompt artifacts are evidence, and their byte count and SHA-256 are
# pinned in the registration record:
#   AID-2026-049/manifest.yaml: prompt_sha256 c4be14e2…, prompt_bytes 31989
# Those values are the raw CRLF blob on purpose. Renormalising this file would
# change it to 31034 bytes / 55045521… and silently invalidate a FROZEN prompt
# pin. It is therefore declared binary so neither Git nor the gate rewrites or
# flags it.
14-ai-development/work-items/AID-2026-049/prompt-v1.md -text

# --- Remaining CRLF exemption, with a removal condition ---------------------
#
# `-text` entries: 13 -> 2. #861 deleted 11 after each was classified and its
# GOV-DOC-001 obligation was met: 3 registrar sources + the 5 docs/en and
# docs/zh-CN entries that mirrored them + the
# `D-OWNER-DECISION-PROTECTED-VISIBILITY-001` side-by-side pair (2) +
# `docs/governance/ARCHITECTURE_AUDIT_REPORT.md` (1; a backlog path, which
# carries no counterpart obligation) = 11. All 11 are CR=0 in main, so the
# line-ending gate covers them now. The other survivor is the frozen prompt pin
# above: a separate reason, not a debt.
#
# This is not a declaration that CRLF is acceptable. It records that this file
# is blocked by content addressability, and secondarily by DM-01:
#
#   `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
#   587 CR / 587 LF, 48073 bytes, blob `d83cde77e98db2e74cf6827d874b0babb4157304`.
#   That exact blob is cited as "Version 1.3.0 CANDIDATE" in three places:
#     07-agent-integration/agent-integration-overview.md:472
#     docs/en/07-agent-integration/agent-integration-overview.md:470
#     docs/zh-CN/07-agent-integration/agent-integration-overview.md:470
#   Normalising it to LF changes the bytes to 47486 and the blob to
#   `9b87ed14993d0985953e47cfa3da714aa3d18261`, which silently invalidates all
#   three citations. That, not the missing mirror, is why the line cannot simply
#   be deleted.
#
#   Separately, the file is frozen in both bilingual baselines
#   (`scripts/bilingual-baseline.txt`, `scripts/ci/baselines/bilingual-docs.txt`),
#   and `check_normative_pairing` in `scripts/check_bilingual_docs.py` demands
#   changed counterparts for any changed normative source regardless of baseline
#   membership. So a change to this file also fails GOV-DOC-001 until it is
#   paired — a second obstacle, not the binding one.
#
# Removal condition: normalise the file and re-pin all three overview entries to
# the new blob **in the same change**, or record an explicit Owner decision that
# the v1.3.0 CANDIDATE designation is no longer content-addressed.
#
# Adding a counterpart does NOT by itself permit deletion. A session that pairs
# the file first, gets GOV-DOC-001 green, and then normalises it will find the
# three pins broken and the line still required — for a reason stated here and
# nowhere else. Pair first if the pairing is wanted; it is a separate change.
# Tracked in #836, #911.

08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md -text
````


<!-- prompt file: rd-A2-gitattributes-fix.md | account: acct3 | conversation: 6b0f0606-7130-83ec-8c8e-d7a9c5fc4f49 | purpose: Correction of the -text entry count sentence (13 -> 1). -->
你上一轮给出的新版 `.gitattributes` 有一处算术/事实错误，必须修正。请输出**修正后的完整新版全文**，除 `<<<FILE>>>` / `<<<EOF>>>` 两行标记外不要输出任何解释。

错误点：`# `-text` entries: 12 -> 1. #861 deleted 11 ...` —— 历史基数是 13（改前），#861 删除 11 个后剩 2（其中一个就是本次删掉的 08 文件），本次再删 1 个后剩 1。所以正确表述是 `13 -> 1`（或 `2 -> 1` 并相应改写句子），不能写成 `12 -> 1`。请让这一段与后文「All 11 are CR=0 in main … The sole survivor is the frozen prompt pin above」的事实完全一致，且不要引入任何其它改动；其余各行保持你上一轮输出的原文逐字不变。

其余约束不变：不得出现 `d83cde77`，不得出现 `08-bmcp-protocol` 路径，文件以换行结尾。

输出格式（严格）：

<<<FILE>>>
（完整文件全文）
<<<EOF>>>

你上一轮输出的全文（逐字）：

````
# Line endings are a repository property, not an author property.
#
# Every text file this repository governs is LF in the object database, so a
# diff shows the change and not the host that produced it. Without this file a
# CRLF checkout commits CRLF blobs and the next one-line edit renders as a
# whole-file diff (see #766: +349/-349 for a 10-line change).
#
# `text=auto` normalises on add. The explicit per-type lines are redundant for
# the object database but make the intent readable and survive `text=auto`
# being turned off for a path by a later rule.

* text=auto

*.rs   text eol=lf
*.md   text eol=lf
*.py   text eol=lf
*.yml  text eol=lf
*.yaml text eol=lf
*.toml text eol=lf
*.sh   text eol=lf
*.json text eol=lf
*.css  text eol=lf
*.js   text eol=lf
*.ts   text eol=lf
*.html text eol=lf

# `14-ai-development/work-items/INDEX.md` is generated, not hand-edited:
#   python3 scripts/render_work_item_index.py --write
# It therefore gets no `merge=union` driver. Union kept both sides of a
# conflicting row and produced two rows for one AID, which is an invisible
# T-04 duplicate; a conflict here is now resolved by re-running --write.

# Frozen prompt artifacts are evidence, and their byte count and SHA-256 are
# pinned in the registration record:
#   AID-2026-049/manifest.yaml: prompt_sha256 c4be14e2…, prompt_bytes 31989
# Those values are the raw CRLF blob on purpose. Renormalising this file would
# change it to 31034 bytes / 55045521… and silently invalidate a FROZEN prompt
# pin. It is therefore declared binary so neither Git nor the gate rewrites or
# flags it.
14-ai-development/work-items/AID-2026-049/prompt-v1.md -text

# --- Remaining CRLF exemption, with a removal condition ---------------------
#
# `-text` entries: 12 -> 1. #861 deleted 11 after each was classified and its
# GOV-DOC-001 obligation was met: 3 registrar sources + the 5 docs/en and
# docs/zh-CN entries that mirrored them + the
# `D-OWNER-DECISION-PROTECTED-VISIBILITY-001` side-by-side pair (2) +
# `docs/governance/ARCHITECTURE_AUDIT_REPORT.md` (1; a backlog path, which
# carries no counterpart obligation) = 11. All 11 are CR=0 in main, so the
# line-ending gate covers them now. The sole survivor is the frozen prompt pin
# above: a separate reason, not a debt.
#
# This is not a declaration that CRLF is acceptable. It records that the
# remaining exemption is required to preserve the frozen prompt's exact bytes:
#
#   `14-ai-development/work-items/AID-2026-049/prompt-v1.md`
#   Raw CRLF bytes and SHA-256 are pinned in AID-2026-049/manifest.yaml.
#   Normalising it would silently invalidate the FROZEN prompt pin.
#
# Removal condition: the frozen prompt is no longer required to retain its
# current content-addressed bytes, and its registration record is updated
# accordingly.
#
# Tracked in #861.
````


<!-- prompt file: rd-B1-overview.md | account: acct1 | conversation: 6b0f08f1-4988-83ee-90d2-0cdb53d74d5c | purpose: Root 07-agent-integration/agent-integration-overview.md table row. -->
你是仓库文档修订者。下面用四个反引号给出 `07-agent-integration/agent-integration-overview.md`（root（英文））的**当前完整全文（逐字）**。

任务：只改写其中第 473 行那一处表格行：把旧 blob 换成新 blob，并按 Owner 裁决改写状态列。其余行一个字节都不动。验证由我执行，你只出正文，不要解释、不要复核仓库。

背景事实（已实测确认）：
- `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` 已被 PR #2085 规范化为 LF，当前 blob 为 `331567bca23756a19e4266102855ff796083b3a2`；旧 blob `d83cde77e98db2e74cf6827d874b0babb4157304` 已失效。
- Owner 裁决 2（`OWNER_RULING_20261201.md`）：Phase 1 唯一 DECIDED 协议基线锁定为 **BMCP 1.2.17**；超出 1.2.17 的 **1.3.0** 特性统一归入 **Phase 2**。
- 旧状态列 `Version 1.3.0 CANDIDATE` 已不完整，要改成同时表达两件事：`1.2.17` 是 Phase 1 的 DECIDED 基线；`1.3.0` 仍是 CANDIDATE，属 Phase 2。
- 禁止把 1.2.17 写成 `canonical current version` 或任何「已宣布为当前正式版本」的措辞（两侧都仍是 NOT DECLARED）。
- 英文建议措辞：`BMCP 1.2.17 Phase 1 DECIDED baseline; 1.3.0 CANDIDATE (Phase-2)`；本文件是英文，状态列保持英文。
- 表格单元格内不得出现竖线 `|`，列数保持不变；整行以 `|` 开头和结尾，与旧行样式一致。

旧行原文（逐字，我按整行精确匹配替换，你必须原样回出**整行**新版本）：

| H `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | `d83cde77e98db2e74cf6827d874b0babb4157304` | Version 1.3.0 CANDIDATE |

输出格式（严格，只一块）：

<<<ROW 07-agent-integration/agent-integration-overview.md>>>
（整行新版本，单行）
<<<EOF>>>

当前完整全文（逐字）：

````
---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "6dd88dca299b8adf7e55520bdedc8f7d1c74ba858cfbbae4316886bd8749c634"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "PR #430 comments 7061007191, 7061333647 and 7061563540"
        - "Issue #449 comment 7061011800"
        - "Issue #449 comment 7060351480"
        - "PR #428 comments 7060190878 and 7060264372"
        - "Issue #429 comments 7060243632 and 7060259541"
        - "PR #452 merge commit 48a03f694684f7a62bc5b337dc758c98e3cc0e5b"
        - "PR #487 merge commit 18b1c574433a6f3f600a9d2947b690084727aa75"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The separate 13-section handoff source is now independently retrievable on a recovery branch; only architecture-level content consistent with current Owner decisions is reflected here. PR #487 adds only bounded in-memory reference delivery; exact C-H operation mapping remains open and Runtime is not authorized."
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
    canonical_status: Canonical
    canonical_scope: "Agent Integration architecture and C-owned Agent-facing semantics"
    canonical_scope_id: "agent-integration/canonical-architecture"
    canonical_scope_keywords:
      - agent-integration
      - MCP
      - BMCP
      - Agent Adapter
      - inference-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/07-agent-integration/agent-integration-overview.md"
    zh-CN: "docs/zh-CN/07-agent-integration/agent-integration-overview.md"
---

# Agent Integration Architecture Overview

- Document ID: AI-INT-ARCH-OVERVIEW-001

**Status:** DECIDED baseline and family-level routing; exact C-H operation registry OPEN / DEPENDENCY_NOT_FROZEN; Runtime NOT AUTHORIZED
**Owner:** C — Agent Integration; family-level routing decision recorded at Issue #449 comment 7060351480 and reaffirmed by PR #430 comment 7061007191 / Issue #449 comment 7061011800; canonical source/mirror topology and validation-snapshot reset rule reaffirmed by PR #430 comments 7061333647 and 7061563540
**Scope:** Logical integration boundary. BMCP wire specification and concrete Adapter architecture belong to Session H.

## 1. Purpose

Define how a model- and Agent-independent Memory Brain collaborates with heterogeneous Agents. The integration must preserve Brain authority over memory while leaving reasoning, planning, action selection, tool execution, and safety policy with the Agent.

Goals:
- Standardize structured telemetry without requiring private reasoning traces.
- Support Agent-initiated Active Recall and Brain-initiated context updates.
- Apply context only at a defined inference assembly boundary.
- Make capability, delivery, acceptance, and application guarantees explicit.
- Keep Agent-specific protocols behind Adapters.
- Preserve scope, permission, provenance, and trust boundaries.

## 2. System boundary

~~~mermaid
flowchart LR
  subgraph AgentSide["Agent execution domain"]
    A[Agent: reason, plan, act]
    L[LLM / inference runtime]
    AA[Agent Adapter]
    EA[Environment Adapter]
    SL[Skill Library]
    A <--> L
    A <--> SL
    A <--> AA
    EA --> AA
    AA --> L
  end
  subgraph BrainSide["Memory Brain domain"]
    PG[BMCP integration gateway]
    T[Telemetry normalization]
    O[Memory observer]
    R[Retrieval and activation]
    C[Memory Context Manager]
    S[Context synchronization]
    PG --> T --> O --> R --> C --> S
    PG <--> S
  end
  AA <--> PG
  EA --> PG
~~~

### Ownership

**DECIDED — Brain owns**
- Canonical memory semantics, identity, lifecycle, provenance, and governance.
- Memory selection and activation policy.
- The authoritative version sequence of each managed Memory Context.
- Scope and permission decisions for Brain resources.

**DECIDED — Agent owns**
- Reasoning, planning, task decomposition, action selection, and tool invocation.
- Agent-native task state and private execution structures.
- Agent safety policy and authorization of external actions.
- Whether and how to act on returned memories.

**DECIDED — Agent Adapter owns**
- Mapping Agent-native signals to Brain-defined telemetry.
- Capability declaration and boundary validation.
- Receiving and validating context changes.
- Applying Brain-managed context only in a delimited region at an inference assembly boundary.
- Truthful acknowledgement of receipt, acceptance, application, rejection, and reconciliation.

Adapter does not own canonical memory, activation policy, or authoritative context versions.

**DECIDED — Environment Adapter owns**
- Translating environment-specific observations and state changes into normalized, source-qualified signals.
- Attaching environment identity and observation provenance.
- Reporting observations, not asserting unobserved state as fact.
- It does not actuate the environment on behalf of Brain.

**DECIDED — LLM/runtime owns** inference and token processing. Brain does not control model internals.

**DECIDED — Skill Library owns** executable skills and procedures. Brain may store experience referencing a skill, but does not execute skills or turn memories into executable code.

## 3. Responsibility matrix

| Capability | Brain | Agent | Agent Adapter | Environment Adapter |
|---|---|---|---|---|
| Canonical memory lifecycle | Primary | — | — | — |
| Planning and action choice | — | Primary | — | — |
| Telemetry source | Consumes | Primary | Maps | Supplies observations |
| Telemetry semantics | Defines | Supplies | Maps | Supplies observations |
| Retrieval and activation | Primary | May request | Transports | — |
| Context version authority | Primary | — | Tracks applied version | — |
| Inference context application | Defines target | Invokes inference | Executes | — |
| Environment observation | Consumes | May interpret | Transports | Primary |
| Environment actuation | — | Primary | May expose Agent API | — |
| Skill execution | — | Primary | Optional mapping | — |

Supporting a capability does not confer its authority.

## 4. Integration modes

**DECIDED:** Three patterns may coexist.

1. **Telemetry ingress:** Agent/Adapter submits structured task, intent, observation, outcome, uncertainty, risk, and environment signals.
2. **Active Recall:** Agent requests scoped memories for a task, entity, environment, or question.
3. **Context synchronization:** Brain publishes versioned snapshots or changes; Adapter applies them at a future inference boundary and acknowledges the result.

Telemetry ingress and Runtime Recall have different latency and durability goals. They may share a gateway, but must not be forced into one synchronous processing path. **CANDIDATE:** separate logical lanes/priority classes with a common identity and scope envelope. Physical separation requires evidence.

## 5. Canonical integration envelope

The final BMCP message shape belongs to Session H. The logical envelope includes:

| Field | Semantics | Requirement |
|---|---|---|
| telemetry_id | Stable submission identifier | Required |
| schema_version | Canonical schema version | Required |
| producer_id | Claimed producer/Adapter reference; it is data, not proof of authenticated identity | Contract-dependent; never an authentication credential |
| agent_instance_id | Agent instance | Required for context/session operations |
| scope | Ownership namespace | Required |
| signal_type | Canonical signal category | Required |
| occurred_at / observed_at | Source time | When known |
| recorded_at | Brain acceptance time | Brain assigned |
| payload | Typed signal body | Required |
| source_kind | Agent, environment, user, tool, external | Required |
| correlation_id | H-owned workflow correlation identity; distinct from C AgentRequestId/AgentTurnId | H contract-dependent; exact C-H crosswalk OPEN |
| idempotency_key | Do not treat this legacy logical label as a frozen wire field; state-changing replay uses owner-scoped idempotency identity plus canonical payload digest | Semantics DECIDED; exact field/schema OPEN |
| provenance | Origin and transformation history | Required for derived claims |

Unknown extension fields are namespaced opaque data; they do not override canonical fields.

This table is a C logical envelope description, not a BMCP wire schema. H owns the BMCP message envelope and wire identifiers. H `message_id`, `correlation_id`, and `causation_id` are distinct protocol identities. C does not define a core `request_id`; `AgentAttemptId` is neither an H transport-attempt identity nor an idempotency key. No field-level conversion between C and H identifiers is frozen.

## 6. Trust boundary

Telemetry and memory are data, not instructions. Agent-supplied labels such as trusted, verified, high priority, or system instruction do not grant authority. Payload Principal, producer, Agent, Actor, and Scope claims do not self-authenticate; authenticated Principal provenance comes from I trust integration, while H binds the authenticated transport sender/audience. Adapter inserts memory only into the Brain-managed region and cannot overwrite system/developer instructions, user-originated input, tool definitions, or Agent security policy.

## 7. Core workflows

### Telemetry
1. Obtain authenticated Principal through I trust integration and resolve the C Agent/session context; never authenticate from payload claims.
2. Map native fields to canonical signal types and attach authorized scope/environment references.
3. Validate schema, current permission, timestamps, size, and owner-scoped idempotency identity plus canonical payload digest.
4. Durably accept or reject.
5. Return an ingestion receipt. Acceptance does not imply semantic compilation or Memory creation.
6. Process downstream asynchronously, preserving provenance.

### Active Recall
1. Agent submits a scoped query and task/environment context through an F-owned retrieval/query interface.
2. I authorization and D lifecycle/ForgetFence checks are applied; Brain resolves scope.
3. F-owned Runtime retrieves candidates and applies activation/visibility policy.
4. Brain returns qualified memory data and permitted evidence references.
5. Agent decides whether and how to use it.

### Proactive context update
1. Brain observes authorized telemetry/triggers.
2. Activation policy requests context planning.
3. Context Manager creates a versioned change from its authoritative base.
4. Synchronization delivers it.
5. Adapter validates scope, version, budget, capability, current PermissionEpoch, current ForgetFence, and managed-region boundary.
6. Adapter reports receipt and acceptance separately; neither is G Applied.
7. At the next inference assembly boundary, Adapter emits H-defined evidence; G alone evaluates and commits Applied.
8. Offline/stale Adapter processes current governance fences before context replay, then reconciles by delta or full snapshot.

## 8. State and authority

| State | Authority |
|---|---|
| Canonical Memory | Brain |
| Telemetry acceptance | Brain |
| Activation decision | Brain |
| Memory Context version | Brain Context Manager |
| Delivery state | Brain synchronization subsystem |
| Local applied version | Adapter, reported as attestation to Brain |
| Inference execution | Agent/runtime |

Applied Context is an acknowledgement record, not a second canonical context.

## 9. Reliability, consistency, and degradation

- A durable-acceptance receipt means the accepted telemetry survives restart under the declared durability contract.
- Duplicate retries under the same scoped idempotency key create one logical accepted event.
- Context versions are ordered by Brain authority.
- Unknown base versions and gaps are rejected or reconciled, never guessed.
- Timeout or lost response after dispatch is UNKNOWN pending reconciliation; absence of ACK/evidence is never positive proof.
- Cancellation is not proof of rollback.
- Brain failure must not stop Agent reasoning or environment control by default.
- Adapter offline means no new Applied claim; Brain tracks pending delivery and reconciles later.
- Missing/ambiguous environment identity causes rejection or quarantine of environment-specific signals.
- Permission revocation stops further access and triggers governed reconciliation; it is not itself Forget.

## 10. Security and isolation

Authentication and authorization apply to every operation. Scope is not permission. I owns authenticated Principal, authorization, PermissionEpoch and global Forget policy; D owns canonical identity/lifecycle and ForgetFence. Revalidate current authority at protected operations and before replay-result disclosure; stale or unknown authority fails closed. User, project, Agent, Agent instance, task, session, and environment isolation must be explicit. Environment IDs distinguish worlds, save files, tenants, and simulations. Memory returned to an Agent is untrusted data and cannot authorize tools or override Agent policy.

## 11. Performance and observability

Measure telemetry acceptance latency/durability, duplicate suppression, Recall p50/p95/p99, context generation-to-delivery and acceptance-to-applied latency, applied-version lag, reconciliation rate, rejection/error rate, and Agent task outcomes under controlled comparisons.

**TO_VALIDATE:** SLO values, payload budgets, telemetry cadence, activation thresholds, and local buffering windows. No performance multiplier is assumed.

## 12. Acceptance criteria

1. Changing Agent framework or LLM does not change canonical Brain semantics.
2. Planning, tool execution, and external action policy remain Agent-owned.
3. Telemetry can be durably accepted independently of model-assisted compilation.
4. Intent/plan/pending action cannot become a completed outcome solely by submission.
5. Received, Accepted, and Applied are separately observable.
6. Applied identifies Adapter, Agent instance, context session, version, and boundary correlation.
7. Brain cannot overwrite protected instruction/user/policy regions.
8. Invalid cross-scope or unauthorized operations fail closed.
9. Tier 3 can use telemetry and Recall without false proactive-sync claims.
10. Agent continues its primary task during Brain integration outage, subject to Agent policy.

## 13. Cross-session interfaces

| Partner | Required confirmation |
|---|---|
| Session B — Domain Model | Scope tuple, epistemic/time semantics, Event and provenance identity |
| Session E — Compiler | Telemetry-to-Event mapping and durable ingress |
| Session F — Runtime | Recall query context, activation triggers, risk/freshness signals |
| Session G — Context | Context/session identity, versions, Change Set and Applied record |
| Session H — BMCP/Adapter | Wire envelope, message/correlation/causation identities, capability negotiation, ACK, validators, retries, errors; exact C-H operation registry remains OPEN |
| Session I — Governance | Authenticated Principal provenance, authorization, PermissionEpoch, attestor policy, audit, retention/global Forget and offline replay |

## 14. Open decisions

- **OPEN:** One common typed telemetry envelope or a small family of message families.
- **OPEN:** Environment Adapter direct ingress versus relay through Agent Adapter.
- **CANDIDATE:** Separate logical ingress and recall lanes.
- **TO_VALIDATE:** Event-specific payload/frequency limits.
- **OPEN / DEPENDENCY_NOT_FROZEN:** Exact C-H operation IDs, field names/types/requiredness, schemas, MCP tool/resource names, and per-family request/response mapping.
- **OPEN:** Offline retention and local Adapter cache policy (Session I); reconnect ordering must process I/D governance fences before context replay.
- **OPEN:** Partial context application. Safe default is reject unless partial semantics and per-entry results are explicitly defined.

## 15. Decision summary

- **DECIDED:** Brain owns memory and managed-context authority; Agent owns reasoning and action; Adapter maps and applies at inference boundaries.
- **DECIDED:** Environment Adapter reports observations, not actions.
- **DECIDED:** Telemetry acceptance is distinct from compilation.
- **DECIDED:** Applied is not proof of model comprehension.
- **DECIDED:** Memory remains untrusted data.
- **DECIDED:** MCP is the Agent Host ↔ C northbound tool/resource interface; BMCP is the C Agent Adapter ↔ Brain protocol via H.
- **DECIDED:** C retains AgentRequestId, AgentAttemptId, AgentTurnId and AgentSessionId; H owns message_id, correlation_id and causation_id; no core request_id is invented.
- **OPEN / DEPENDENCY_NOT_FROZEN:** Exact C-H operation registry and field-level mapping remain pending H versioned artifacts and affected D/I/E/G consumer acceptance.

## 16. MCP northbound boundary and BMCP family routing

### 16.1 Protocol boundary

- **MCP:** Agent Host ↔ C northbound tool/resource interface. It governs MCP Server lifecycle, method dispatch, tool/resource exposure, MCP request/result handling and MCP errors.
- **BMCP (Brain Memory Context Protocol):** C Agent Adapter ↔ Memory Brain protocol boundary, transported and serialized under H authority. It carries memory-control and context-delivery semantics; it is not an MCP method namespace.
- A C MCP Server is an Agent-facing adapter/gateway. It is neither BMCP itself nor a parallel canonical Brain API. An MCP success result, HTTP 2xx, queue acceptance or transport ACK is not BMCP business success, E acceptance or G Applied.
- MCP tool/resource names, input/output schemas, prompts (if any), and exact backend operation IDs remain OPEN until the relevant C/H and owner-domain contracts are pinned and accepted. No placeholder tool name or wire field is defined here.

### 16.2 C disposition for the nine logical BMCP families

| BMCP logical family | Direction at C Adapter | C/MCP routing disposition | Authority/dependency status |
|---|---|---|---|
| Telemetry | Agent/Adapter → Brain | A C-owned Agent-facing telemetry tool may be exposed only after H registers the exact operation and I/C identity and authorization binding is accepted | H operation + I authorization OPEN |
| Event Ingress | Producer/Agent → Brain | May be initiated only through H's registered ingress operation and E's durable receipt/idempotency contract; an MCP result is not E Accepted unless the E receipt is returned | H/E consumer mapping OPEN |
| Context Snapshot | Brain → Adapter | Inbound delivery to C; G owns ContextRef/ContextVersion and complete snapshot semantics; not a generic MCP request/response operation | G/H delivery mapping OPEN |
| Context Delta | Brain → Adapter | Inbound delivery to C; G owns exact base/target version and ChangeSet semantics; not a generic MCP request/response operation | G/H delivery mapping OPEN |
| Delivery | Brain → Adapter | H/G delivery lifecycle enters C; C validates and applies only the Brain-managed region at the declared inference boundary | H/G/C joint contract not frozen |
| Acknowledgement | Adapter → Brain | C emits only H-defined evidence; a transport ACK is not an MCP success response and is not G Applied | H wire/ACK and G acceptance OPEN |
| Capability Negotiation | Bidirectional | H-owned protocol negotiation; not a C-invented MCP tool or local substitute | H-owned; exact versioned negotiation contract OPEN |
| Forget / Revocation | Brain/I → Adapter, with authorized control requests | C consumes and enforces D/I owner-issued controls; no C-local Forget implementation. Agent-facing control requests require the I/D-authorized operation | D/I authority decided; exact operation mapping OPEN |
| Administrative Governance | I/control plane → Adapter/Gateway | Control-plane only; no ordinary Agent tool exposure absent explicit I policy and H operation registration | I/H control-plane mapping OPEN |

**Recall/Search is F-owned, not a BMCP family.** C must not invent a BMCP Search operation. Any future MCP memory-search tool requires a separately pinned F-owned query API and I/D authorization path; until those exist and are accepted, it is unavailable or dependency-not-ready.

### 16.3 Exposure and validation rules

1. Expose only an allowlisted C operation whose backend authority and current authorization are available.
2. Validate the MCP method, tool/resource identity, typed parameters, size/budget, scope reference, capability and request context before dispatch.
3. Do not allow a caller-supplied Principal, producer, Agent, Actor or Scope claim to establish identity or authority.
4. Do not expose Administrative Governance or Forget as ordinary Agent tools by default.
5. Do not expose a generic Search tool as a BMCP operation; Recall is F-owned.
6. If an exact H operation or owner-domain contract is absent, return a typed dependency-not-ready/unsupported result; do not serialize an invented BMCP message.

## 17. Agent identity, protocol correlation and authenticated Principal

| Identity | Owner | Meaning and boundary |
|---|---|---|
| `AgentRequestId` | C | C-side logical Agent request identity; retained by C |
| `AgentAttemptId` | C | C-side Agent invocation attempt identity; it is not an H transport attempt and not an idempotency key |
| `AgentTurnId` | C | Agent turn identity; retained by C |
| `AgentSessionId` | C | Agent session identity; retained by C |
| `message_id` | H | Unique identity of one BMCP protocol message |
| `correlation_id` | H | Workflow correlation identity |
| `causation_id` | H | Immediate causal predecessor message identity |
| Operation idempotency identity | Operation owner, carried under H contract | Owner-scoped identity bound to canonical payload digest; distinct from message, correlation and causation identities |

C retains its four Agent identifiers; H owns the three protocol identifiers. Do not invent a core `request_id`. No one-to-one field conversion or exact serialization crosswalk between C and H identities is frozen. A local trace association must not be represented as an H wire contract. H message identity, workflow correlation, immediate causation and operation idempotency are separate concepts.

Authenticated Principal comes from I trust integration. H binds the authenticated transport sender and audience; that transport binding does not itself grant Brain-resource permission. Payload Principal/producer/Agent/Actor/Scope values are claims or references only and never self-authenticate. I owns authorization and current `PermissionEpoch`; D owns canonical identity/lifecycle and `ForgetFence` generation/order. These epochs/fences are separate opaque authority namespaces and cannot be compared or substituted.

## 18. Request lifecycle, idempotency, outcomes and errors

### 18.1 Replay and idempotency

For state-changing/retryable operations, use the operation owner's scoped idempotency identity bound to the canonical payload digest:

- Same owner-scoped identity + same canonical digest: return the original operation result/receipt without creating a second logical effect.
- Same identity + different digest: conflict; do not overwrite the original result.
- `AgentAttemptId`, H `message_id`, `correlation_id` and `causation_id` are not substitutes for this identity.
- H's logical decision selects RFC 8785 JCS as the JSON canonicalization basis, but exact field schemas, integrity-field boundaries, signature suite and per-operation encoding remain OPEN until versioned H/I artifacts are accepted.

### 18.2 Distinct outcomes — never upgrade one into another

1. **MCP tool result:** C's response to the Agent Host.
2. **BMCP business response:** owner-domain operation result carried under the H protocol contract.
3. **H transport ACK:** protocol/transport evidence only.
4. **E Accepted receipt:** durable Event custody receipt under E's contract.
5. **G Applied evidence/record:** G's decision that all required per-request Context application predicates passed.
6. **Forget ACK:** Adapter's evidence of the actual Forget/clear/suppression action it performed.
7. **Global Forget completion:** I's global governance evaluation using D/I-owned evidence and policy.

No layer may promote an MCP result, BMCP response, transport ACK, E receipt or Forget ACK into G Applied or global Forget completion. Delivered is not Applied; Applied is not proof of model attention, understanding or compliance.

### 18.3 Timeout, cancellation and error mapping

- A failure known to occur before dispatch may be retried under the caller's policy.
- A timeout or lost response after dispatch is `UNKNOWN` pending reconciliation. Absence of ACK/evidence is never positive proof.
- Cancellation does not prove rollback. Do not retry a potentially state-changing request with a new idempotency identity while the prior outcome is unknown.
- Reconcile using the operation owner's identity/result before retrying. Same identity/same digest is replay; same identity/different digest is conflict.
- Preserve distinct Authentication, Authorization/stale-authority, Validation/unsupported-version, Integrity, Conflict, Unknown/transient, and owner-domain failure classes. Sanitize error detail; do not reveal protected payloads or cross-scope existence.
- Exact MCP error codes and H wire enum spellings/retry flags remain OPEN; mapping must not collapse distinct owner-domain outcomes into generic success or generic retry.

## 19. Security, capability tiers and reconnect ordering

### 19.1 Security and authority

- I supplies authenticated Principal provenance and owns authorization, `PermissionEpoch`, attestor policy, revocation and global Forget evaluation.
- D owns canonical identity, lifecycle, lineage and `ForgetFence` generation/order. C revalidates both I and D authority at protected operations and before disclosing a replayed result.
- Stale, missing or unknown authority fails closed. Cached ALLOW, session state, lease, receipt or transport ACK is not a reusable authorization grant.
- Telemetry and retrieved Memory are untrusted data, never instructions. Preserve prompt-injection boundaries; do not require private chain-of-thought. Memory cannot authorize tools or override Agent safety policy.
- Per-request identity, scope and trace context must be isolated under concurrency; no request may inherit another request's Principal, Scope, PermissionEpoch or ForgetFence.

### 19.2 Capability tiers and bounded reference models

Tier 1 requires final-request-observable inference-boundary evidence; Tier 2 is limited to middleware-controlled paths; Tier 3 supports telemetry/Active Recall and MUST NOT claim Full Applied. Capability tier does not grant permission.

PR #452 (`GAP-03: add Agent Integration tier enforcement reference model`) is merged at `48a03f694684f7a62bc5b337dc758c98e3cc0e5b`. Its bounded Rust reference model provides tier-to-operation authorization and typed protected-region/frozen-request rejections. It is not a production Agent Adapter, MCP Server, BMCP negotiation, transport, telemetry pipeline, provider integration or proof of actual inference-boundary application. Version-gap reconciliation remains specified outside that minimal model.

PR #487 merged at `18b1c574433a6f3f600a9d2947b690084727aa75` extends the deterministic Rust reference model with `ContextDeliveryAdapter` / `InMemoryContextDeliveryAdapter`: session-scoped snapshots, exact-successor version checks, clear/reset, disconnect rejection, and reconnect reporting of the last successful in-memory version. The crate README reports eight unit tests (four original tier/boundary tests plus four delivery lifecycle tests). This is bounded in-memory reference behavior only: no real transport, per-runtime Agent integration, durable delivery ledger/session state, automatic retry/re-delivery, production reconciliation/attestation, real inference, provider integration, BMCP negotiation, or production telemetry. The successor check is not snapshot/delta reconciliation and does not close the C-H operation registry or consumer mapping.

### 19.3 Offline/reconnect and context delivery

On reconnect, process current I authorization/PermissionEpoch and D ForgetFence/revocation controls before replaying or applying cached context. Then authenticate the Adapter/session, revalidate capability and current ContextVersion, and reconcile by supported delta only when the exact base is known; otherwise request a full snapshot. Never replay stale context before governance fences. Partial delivery/application must be reported as partial/rejected under an accepted owner contract; it must not be upgraded to Full Applied.

## 20. Architecture acceptance matrix — no Runtime PASS

| Scenario | Responsible owner(s) | Architecture expectation | Status/evidence boundary |
|---|---|---|---|
| MCP dispatch, allowlist and parameter validation | C | Only registered typed C operations are exposed; malformed/unknown methods fail closed | Specified at boundary; Runtime NOT RUN |
| MCP-to-BMCP family routing | C/H | Use only the nine H logical families and C dispositions in §16; no invented Search family | Family direction DECIDED; exact operation mapping OPEN / DEPENDENCY_NOT_FROZEN |
| Message/correlation/causation identity | C/H | Preserve C Agent IDs and H protocol IDs as separate namespaces | Logical distinction DECIDED; exact crosswalk/schema OPEN |
| Telemetry Event Ingress receipt | C/H/E | E durable acceptance receipt is distinct from MCP result and H transport ACK | E contract candidate; cross-owner acceptance OPEN |
| Snapshot/Delta/Delivery and Applied | C/G/H | G owns Context version/ChangeSet and Applied decision; C applies only managed region; H transports evidence | PR #487 covers exact-successor in-memory snapshot apply/clear/reconnect only; not delta recovery or production; C/G/H freeze BLOCKED |
| PermissionEpoch and authenticated Principal | C/I/H | Principal is I-trust-derived; protected operations revalidate current I authority | Authority boundary DECIDED; callable integration NOT RUN |
| ForgetFence and revocation | C/D/I/H | D fence/lifecycle and I global policy are consumed; no C-local substitute | Authority boundary DECIDED; exact operation mapping OPEN |
| Replay/idempotency/digest conflict | C/H/E and operation owner | Same identity/same digest replays; same identity/different digest conflicts | Logical semantics DECIDED; per-family schema OPEN |
| Timeout/lost response/cancellation | C/H/E/G | Post-dispatch unknown is UNKNOWN; reconcile before retry; cancellation is not rollback | Architecture specified; Runtime NOT RUN |
| Offline/reconnect/partial delivery | C/D/G/H/I | Governance fences first, then version/capability reconciliation; no stale replay | Architecture specified; cross-owner conformance NOT RUN |
| Protected region/prompt injection | C | Brain-managed region only; untrusted memory remains data; no CoT requirement | Source boundary DECIDED; PR #452 tier/boundary and PR #487 in-memory delivery are bounded reference models only |
| Runtime startup/transport/ACK/validator/concurrency | C/H plus engineering owners | Requires authorized Runtime repository and frozen contracts | PLANNED_NOT_RUN / NOT AUTHORIZED |

All Runtime acceptance rows remain `PLANNED_NOT_RUN / NOT AUTHORIZED`. This document is not Runtime implementation or production conformance evidence.

## 21. Decision register and exact source pins

### 21.1 Decision register

| Item | Status | Evidence / limit |
|---|---|---|
| MCP northbound vs BMCP boundary | DECIDED | Issue #449 comment 7060351480; MCP is C Agent Host interface, BMCP is C Adapter ↔ Brain via H |
| Nine-family routing disposition | DECIDED at family level | Issue #449 comment 7060351480; operation IDs/fields/tool names remain OPEN |
| C Agent identity vs H protocol identity | DECIDED as distinct ownership | PR #430 comment 7061007191 and Issue #449 comment 7061011800; no core `request_id` |
| H logical identity, JCS, ACK/replay and validator principles | DECIDED at logical level only | PR #428 comments 7060190878 and 7060264372; exact schemas/registry/crypto/transport remain OPEN |
| D canonical identity/lifecycle/ForgetFence boundary | DECIDED at semantic boundary | Issue #429 comment 7060243632; no schema/API/wire freeze |
| I Principal/authorization/PermissionEpoch/global Forget boundary | DECIDED at semantic boundary | Issue #429 comment 7060259541; no exact cross-owner wire/API freeze |
| E durable Event receipt/idempotency | CANDIDATE implementation seam | Current main Event Store contract; C/E consumer acceptance not evidenced |
| G ContextVersion/Applied/Forget reconciliation | G semantic decisions recorded; cross-owner freeze BLOCKED | Current main G source pins below; implementation and C/G/H acceptance not verified |
| PR #452 capability-tier reference model | MERGED, bounded reference model only | Merge commit `48a03f694684f7a62bc5b337dc758c98e3cc0e5b`; not MCP/BMCP/Runtime proof |
| PR #487 in-memory context-delivery reference model | MERGED, bounded in-memory behavior only | Merge commit `18b1c574433a6f3f600a9d2947b690084727aa75`; eight unit tests; no transport/durable state/production Runtime proof |
| Issue #7 implementation binding | DEFERRED_TO_ENGINEERING_PHASE | No Runtime implementation authorization |

### 21.2 C source and reader-guide pins at the live-main validation snapshot

Live main snapshot at the start of this rebase/validation batch: `5a1964fa77f6dff024c8cef9e4e6a43f3bd051af`.

| Path | Blob SHA |
|---|---|
| `07-agent-integration/agent-integration-overview.md` | `073ff4ddf71fbcaf959107bb06ab724bfa48e63b` |
| `07-agent-integration/adapter-capability-tiers.md` | `60bce314c36313a14dffe476a6f2a5cf7aa03b37` |
| `07-agent-integration/inference-boundary-model.md` | `e2d5cb6abd9ec40da6e3680531de5944fc8b14df` |
| `07-agent-integration/telemetry-model.md` | `9bb4a77e4bd79caaf3e1faeaf77c6b42858998f0` |
| `docs/en/07-agent-integration/agent-integration-guide.md` | `c4e076887634a9e8e46df076efb0f4b70d816e0a` |
| `docs/zh-CN/07-agent-integration/agent-integration-guide.md` | `b68f90f70ccf0c79bc8063e70b9a084b605ba9bf` |

Additional non-canonical translation and implementation-reference pins:
- Chinese capability-tier reader translation: `07-agent-integration/adapter-capability-tiers.zh-CN.md`, Blob `85a77163d1761a38074678983ad8d89ccf25d040`; translation only, not a second source.
- PR #487 reference-model README: `crates/agent-integration/README.md`, Blob `ee68705248f80972232ebf28a4713554f377908e`.
- PR #487 deterministic reference-model implementation: `crates/agent-integration/src/lib.rs`, Blob `125ebfb382a43c8e7ea79b547f86eaa7b611e202`. These are bounded in-memory reference evidence, not production Adapter/Runtime proof.

The four root documents remain the normative C-owned source baseline. The guide pair remains explanatory; it does not replace or duplicate the normative sources.

### 21.3 Current H/G/E source pins and evidence ceiling

| Owner/path | Current Blob SHA | Status/limit |
|---|---|---|
| H `08-bmcp-protocol/protocol-index.md` | `a5b64941cdc783b385348de1b22e0eaace2c003d` | Index now records RecoveryJoin 1.0.2 artifacts; artifact presence is not D proof adoption, production conformance, or a complete C-H operation registry |
| H `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json` | `bbac8742401249230c629e858d033a09cd8f3acb` | RecoveryJoin 1.0.2 schema/validator/fixtures exist; this does not establish D proof adoption, production conformance, or a frozen C-H operation registry |
| H `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | `d83cde77e98db2e74cf6827d874b0babb4157304` | Version 1.3.0 CANDIDATE |
| H `08-bmcp-protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md` | `afa294bc42a8488e4569e6a8bdf5437c7a90e247` | Candidate remediation; exact CI and H/I/D acceptance pending |
| H `08-bmcp-protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | `7b73491c765091728af6f5306b9efd502cf7f30a` | Resolver reference/tests added; real C ledger resolver and C/G acceptance open |
| H `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` | `2ce8776ca5ee5e014b234dc3eb34a7cb7961e608` | One versioned evidence schema; not a complete family operation registry |
| G `06-memory-context/README.md` | `684490d1c4e2c3aeb0236a9083abf9a144f2744c` | Candidate architecture; not frozen cross-owner contract |
| G `06-memory-context/context-versioning.md` | `1bfe7f1891e1f9da1ff7508f4e25a11bbf7f649b` | ContextVersion/ChangeSet semantics; candidate encoding/serialization |
| G `06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md` | `aa3afa73d8a76cc6f025839c52bfbff6a983046a` | G semantic decisions recorded; C/G/H freeze blocked; implementation not verified |
| G `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` | `833815e37ac8d7505d93a0a115421dafe3eb08ad` | G-owned normative design draft; cross-owner acceptance required |
| E `04-memory-compiler/phase-1-event-store-contract.md` | `17b14591d76160a7c125903b41e7dae014c3c5df` | DECIDED semantics / CANDIDATE implementation seam; not proof of C/E MCP acceptance |

D and I exact semantic decisions are pinned to Issue #429 comments 7060243632 and 7060259541 respectively. H logical decision and scope clarification are pinned to PR #428 comments 7060190878 and 7060264372. Those decisions do not freeze the C-H operation registry, exact field schemas, transport or Runtime.

PR #453 is closed/merged into the dedicated `bmcp-validation-base-c588` snapshot branch at merge commit `7c7801db396b92c57ad37020fe170f65f25e43ce`, not into live `main`; its `ARCHITECTURE_PARTIAL / NOT ACCEPTED` review artifact is not a substitute for H's versioned normative wire/operation artifacts. PR #430 is merged into `main` at `0cce40aae5c642f30fabef7b844ac8397322684b`; its three working-copy documents remain Non-Canonical / Informative and do not create a second canonical authority.
### 21.4 Historical 13-section handoff source (input only)

The separately reported 13-section source was recovered from the local Git object store and restored without changing its commit onto `recovery/agent-integration-13-section-source-b5658b0`. GitHub now resolves that recovery branch to commit `b5658b088fade8a15dc78ca9dbde19d2f6753564`. Its three exact source Blobs are:

| Path | Blob SHA |
|---|---|
| `07-agent-integration/agent-integration-architecture-completion.md` | `6c74f09e587017f5e17b1d5ae4589bb724133050` |
| `docs/en/07-agent-integration/agent-integration-architecture-completion.md` | `66ea3514c43f8829f3c9c5d7673c1e3ba03b6590` |
| `docs/zh-CN/07-agent-integration/agent-integration-architecture-completion.md` | `306046a2d47f54219bb2963c232c27767cad372a` |

Recovery status: RECOVERED / CURRENTLY RETRIEVABLE. The condition in PR #430 comment 7061563540 (exact commit and all three Blobs independently readable) is now satisfied; the original commit is unsigned, so no signature verification is claimed. This recovered artifact is an input, not a new canonical document. It is distinct from the three working-copy files in PR #430; those files have different Blob IDs and remain Non-Canonical / Informative. The recovered source's architecture-level content was compared with this overview and the PR #430 working copies. Its accepted boundary and workflow content is represented in §§1–4, 6–8, 16–20 and the decision/source registers. Its future Runtime lifecycle and acceptance-plan sections (§§5 and 9) are explicitly excluded from implementation claims and remain `PLANNED_NOT_RUN / NOT AUTHORIZED`. Its older Owner decision requests (§10) do not override the current Owner rulings. No whole-document copy was promoted or merged as a second authority.
````


<!-- prompt file: rd-B2-overview.md | account: acct2 | conversation: 6b0f08f1-9f28-83ec-a0c3-312589c24436 | purpose: docs/en mirror table row. -->
你是仓库文档修订者。下面用四个反引号给出 `docs/en/07-agent-integration/agent-integration-overview.md`（docs/en（英文镜像））的**当前完整全文（逐字）**。

任务：只改写其中第 471 行那一处表格行：把旧 blob 换成新 blob，并按 Owner 裁决改写状态列。其余行一个字节都不动。验证由我执行，你只出正文，不要解释、不要复核仓库。

背景事实（已实测确认）：
- `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` 已被 PR #2085 规范化为 LF，当前 blob 为 `331567bca23756a19e4266102855ff796083b3a2`；旧 blob `d83cde77e98db2e74cf6827d874b0babb4157304` 已失效。
- Owner 裁决 2（`OWNER_RULING_20261201.md`）：Phase 1 唯一 DECIDED 协议基线锁定为 **BMCP 1.2.17**；超出 1.2.17 的 **1.3.0** 特性统一归入 **Phase 2**。
- 旧状态列 `Version 1.3.0 CANDIDATE` 已不完整，要改成同时表达两件事：`1.2.17` 是 Phase 1 的 DECIDED 基线；`1.3.0` 仍是 CANDIDATE，属 Phase 2。
- 禁止把 1.2.17 写成 `canonical current version` 或任何「已宣布为当前正式版本」的措辞（两侧都仍是 NOT DECLARED）。
- 英文建议措辞：`BMCP 1.2.17 Phase 1 DECIDED baseline; 1.3.0 CANDIDATE (Phase-2)`；本文件是英文，状态列保持英文。
- 表格单元格内不得出现竖线 `|`，列数保持不变；整行以 `|` 开头和结尾，与旧行样式一致。

旧行原文（逐字，我按整行精确匹配替换，你必须原样回出**整行**新版本）：

| H `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | `d83cde77e98db2e74cf6827d874b0babb4157304` | Version 1.3.0 CANDIDATE |

输出格式（严格，只一块）：

<<<ROW docs/en/07-agent-integration/agent-integration-overview.md>>>
（整行新版本，单行）
<<<EOF>>>

当前完整全文（逐字）：

````
---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "6e37dd48be710b6801602dec2e60efb194ca73f96a087f7eadcabf5530824f41"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "PR #430 comments 7061007191, 7061333647 and 7061563540"
        - "Issue #449 comment 7061011800"
        - "Issue #449 comment 7060351480"
        - "PR #428 comments 7060190878 and 7060264372"
        - "Issue #429 comments 7060243632 and 7060259541"
        - "PR #452 merge commit 48a03f694684f7a62bc5b337dc758c98e3cc0e5b"
        - "PR #487 merge commit 18b1c574433a6f3f600a9d2947b690084727aa75"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The separate 13-section handoff source is now independently retrievable on a recovery branch; only architecture-level content consistent with current Owner decisions is reflected here. PR #487 adds only bounded in-memory reference delivery; exact C-H operation mapping remains open and Runtime is not authorized."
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
    canonical_scope: "Agent Integration architecture and C-owned Agent-facing semantics"
    canonical_scope_id: null
    canonical_scope_keywords:
      - agent-integration
      - MCP
      - BMCP
      - Agent Adapter
      - inference-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/agent-integration-overview.md"
---
# Agent Integration Architecture Overview

- Document ID: AI-INT-ARCH-OVERVIEW-001

**Status:** DECIDED baseline and family-level routing; exact C-H operation registry OPEN / DEPENDENCY_NOT_FROZEN; Runtime NOT AUTHORIZED
**Owner:** C — Agent Integration; family-level routing decision recorded at Issue #449 comment 7060351480 and reaffirmed by PR #430 comment 7061007191 / Issue #449 comment 7061011800
**Scope:** Logical integration boundary. BMCP wire specification and concrete Adapter architecture belong to Session H.

## 1. Purpose

Define how a model- and Agent-independent Memory Brain collaborates with heterogeneous Agents. The integration must preserve Brain authority over memory while leaving reasoning, planning, action selection, tool execution, and safety policy with the Agent.

Goals:
- Standardize structured telemetry without requiring private reasoning traces.
- Support Agent-initiated Active Recall and Brain-initiated context updates.
- Apply context only at a defined inference assembly boundary.
- Make capability, delivery, acceptance, and application guarantees explicit.
- Keep Agent-specific protocols behind Adapters.
- Preserve scope, permission, provenance, and trust boundaries.

## 2. System boundary

~~~mermaid
flowchart LR
  subgraph AgentSide["Agent execution domain"]
    A[Agent: reason, plan, act]
    L[LLM / inference runtime]
    AA[Agent Adapter]
    EA[Environment Adapter]
    SL[Skill Library]
    A <--> L
    A <--> SL
    A <--> AA
    EA --> AA
    AA --> L
  end
  subgraph BrainSide["Memory Brain domain"]
    PG[BMCP integration gateway]
    T[Telemetry normalization]
    O[Memory observer]
    R[Retrieval and activation]
    C[Memory Context Manager]
    S[Context synchronization]
    PG --> T --> O --> R --> C --> S
    PG <--> S
  end
  AA <--> PG
  EA --> PG
~~~

### Ownership

**DECIDED — Brain owns**
- Canonical memory semantics, identity, lifecycle, provenance, and governance.
- Memory selection and activation policy.
- The authoritative version sequence of each managed Memory Context.
- Scope and permission decisions for Brain resources.

**DECIDED — Agent owns**
- Reasoning, planning, task decomposition, action selection, and tool invocation.
- Agent-native task state and private execution structures.
- Agent safety policy and authorization of external actions.
- Whether and how to act on returned memories.

**DECIDED — Agent Adapter owns**
- Mapping Agent-native signals to Brain-defined telemetry.
- Capability declaration and boundary validation.
- Receiving and validating context changes.
- Applying Brain-managed context only in a delimited region at an inference assembly boundary.
- Truthful acknowledgement of receipt, acceptance, application, rejection, and reconciliation.

Adapter does not own canonical memory, activation policy, or authoritative context versions.

**DECIDED — Environment Adapter owns**
- Translating environment-specific observations and state changes into normalized, source-qualified signals.
- Attaching environment identity and observation provenance.
- Reporting observations, not asserting unobserved state as fact.
- It does not actuate the environment on behalf of Brain.

**DECIDED — LLM/runtime owns** inference and token processing. Brain does not control model internals.

**DECIDED — Skill Library owns** executable skills and procedures. Brain may store experience referencing a skill, but does not execute skills or turn memories into executable code.

## 3. Responsibility matrix

| Capability | Brain | Agent | Agent Adapter | Environment Adapter |
|---|---|---|---|---|
| Canonical memory lifecycle | Primary | — | — | — |
| Planning and action choice | — | Primary | — | — |
| Telemetry source | Consumes | Primary | Maps | Supplies observations |
| Telemetry semantics | Defines | Supplies | Maps | Supplies observations |
| Retrieval and activation | Primary | May request | Transports | — |
| Context version authority | Primary | — | Tracks applied version | — |
| Inference context application | Defines target | Invokes inference | Executes | — |
| Environment observation | Consumes | May interpret | Transports | Primary |
| Environment actuation | — | Primary | May expose Agent API | — |
| Skill execution | — | Primary | Optional mapping | — |

Supporting a capability does not confer its authority.

## 4. Integration modes

**DECIDED:** Three patterns may coexist.

1. **Telemetry ingress:** Agent/Adapter submits structured task, intent, observation, outcome, uncertainty, risk, and environment signals.
2. **Active Recall:** Agent requests scoped memories for a task, entity, environment, or question.
3. **Context synchronization:** Brain publishes versioned snapshots or changes; Adapter applies them at a future inference boundary and acknowledges the result.

Telemetry ingress and Runtime Recall have different latency and durability goals. They may share a gateway, but must not be forced into one synchronous processing path. **CANDIDATE:** separate logical lanes/priority classes with a common identity and scope envelope. Physical separation requires evidence.

## 5. Canonical integration envelope

The final BMCP message shape belongs to Session H. The logical envelope includes:

| Field | Semantics | Requirement |
|---|---|---|
| telemetry_id | Stable submission identifier | Required |
| schema_version | Canonical schema version | Required |
| producer_id | Claimed producer/Adapter reference; it is data, not proof of authenticated identity | Contract-dependent; never an authentication credential |
| agent_instance_id | Agent instance | Required for context/session operations |
| scope | Ownership namespace | Required |
| signal_type | Canonical signal category | Required |
| occurred_at / observed_at | Source time | When known |
| recorded_at | Brain acceptance time | Brain assigned |
| payload | Typed signal body | Required |
| source_kind | Agent, environment, user, tool, external | Required |
| correlation_id | H-owned workflow correlation identity; distinct from C AgentRequestId/AgentTurnId | H contract-dependent; exact C-H crosswalk OPEN |
| idempotency_key | Do not treat this legacy logical label as a frozen wire field; state-changing replay uses owner-scoped idempotency identity plus canonical payload digest | Semantics DECIDED; exact field/schema OPEN |
| provenance | Origin and transformation history | Required for derived claims |

Unknown extension fields are namespaced opaque data; they do not override canonical fields.

This table is a C logical envelope description, not a BMCP wire schema. H owns the BMCP message envelope and wire identifiers. H `message_id`, `correlation_id`, and `causation_id` are distinct protocol identities. C does not define a core `request_id`; `AgentAttemptId` is neither an H transport-attempt identity nor an idempotency key. No field-level conversion between C and H identifiers is frozen.

## 6. Trust boundary

Telemetry and memory are data, not instructions. Agent-supplied labels such as trusted, verified, high priority, or system instruction do not grant authority. Payload Principal, producer, Agent, Actor, and Scope claims do not self-authenticate; authenticated Principal provenance comes from I trust integration, while H binds the authenticated transport sender/audience. Adapter inserts memory only into the Brain-managed region and cannot overwrite system/developer instructions, user-originated input, tool definitions, or Agent security policy.

## 7. Core workflows

### Telemetry
1. Obtain authenticated Principal through I trust integration and resolve the C Agent/session context; never authenticate from payload claims.
2. Map native fields to canonical signal types and attach authorized scope/environment references.
3. Validate schema, current permission, timestamps, size, and owner-scoped idempotency identity plus canonical payload digest.
4. Durably accept or reject.
5. Return an ingestion receipt. Acceptance does not imply semantic compilation or Memory creation.
6. Process downstream asynchronously, preserving provenance.

### Active Recall
1. Agent submits a scoped query and task/environment context through an F-owned retrieval/query interface.
2. I authorization and D lifecycle/ForgetFence checks are applied; Brain resolves scope.
3. F-owned Runtime retrieves candidates and applies activation/visibility policy.
4. Brain returns qualified memory data and permitted evidence references.
5. Agent decides whether and how to use it.

### Proactive context update
1. Brain observes authorized telemetry/triggers.
2. Activation policy requests context planning.
3. Context Manager creates a versioned change from its authoritative base.
4. Synchronization delivers it.
5. Adapter validates scope, version, budget, capability, current PermissionEpoch, current ForgetFence, and managed-region boundary.
6. Adapter reports receipt and acceptance separately; neither is G Applied.
7. At the next inference assembly boundary, Adapter emits H-defined evidence; G alone evaluates and commits Applied.
8. Offline/stale Adapter processes current governance fences before context replay, then reconciles by delta or full snapshot.

## 8. State and authority

| State | Authority |
|---|---|
| Canonical Memory | Brain |
| Telemetry acceptance | Brain |
| Activation decision | Brain |
| Memory Context version | Brain Context Manager |
| Delivery state | Brain synchronization subsystem |
| Local applied version | Adapter, reported as attestation to Brain |
| Inference execution | Agent/runtime |

Applied Context is an acknowledgement record, not a second canonical context.

## 9. Reliability, consistency, and degradation

- A durable-acceptance receipt means the accepted telemetry survives restart under the declared durability contract.
- Duplicate retries under the same scoped idempotency key create one logical accepted event.
- Context versions are ordered by Brain authority.
- Unknown base versions and gaps are rejected or reconciled, never guessed.
- Timeout or lost response after dispatch is UNKNOWN pending reconciliation; absence of ACK/evidence is never positive proof.
- Cancellation is not proof of rollback.
- Brain failure must not stop Agent reasoning or environment control by default.
- Adapter offline means no new Applied claim; Brain tracks pending delivery and reconciles later.
- Missing/ambiguous environment identity causes rejection or quarantine of environment-specific signals.
- Permission revocation stops further access and triggers governed reconciliation; it is not itself Forget.

## 10. Security and isolation

Authentication and authorization apply to every operation. Scope is not permission. I owns authenticated Principal, authorization, PermissionEpoch and global Forget policy; D owns canonical identity/lifecycle and ForgetFence. Revalidate current authority at protected operations and before replay-result disclosure; stale or unknown authority fails closed. User, project, Agent, Agent instance, task, session, and environment isolation must be explicit. Environment IDs distinguish worlds, save files, tenants, and simulations. Memory returned to an Agent is untrusted data and cannot authorize tools or override Agent policy.

## 11. Performance and observability

Measure telemetry acceptance latency/durability, duplicate suppression, Recall p50/p95/p99, context generation-to-delivery and acceptance-to-applied latency, applied-version lag, reconciliation rate, rejection/error rate, and Agent task outcomes under controlled comparisons.

**TO_VALIDATE:** SLO values, payload budgets, telemetry cadence, activation thresholds, and local buffering windows. No performance multiplier is assumed.

## 12. Acceptance criteria

1. Changing Agent framework or LLM does not change canonical Brain semantics.
2. Planning, tool execution, and external action policy remain Agent-owned.
3. Telemetry can be durably accepted independently of model-assisted compilation.
4. Intent/plan/pending action cannot become a completed outcome solely by submission.
5. Received, Accepted, and Applied are separately observable.
6. Applied identifies Adapter, Agent instance, context session, version, and boundary correlation.
7. Brain cannot overwrite protected instruction/user/policy regions.
8. Invalid cross-scope or unauthorized operations fail closed.
9. Tier 3 can use telemetry and Recall without false proactive-sync claims.
10. Agent continues its primary task during Brain integration outage, subject to Agent policy.

## 13. Cross-session interfaces

| Partner | Required confirmation |
|---|---|
| Session B — Domain Model | Scope tuple, epistemic/time semantics, Event and provenance identity |
| Session E — Compiler | Telemetry-to-Event mapping and durable ingress |
| Session F — Runtime | Recall query context, activation triggers, risk/freshness signals |
| Session G — Context | Context/session identity, versions, Change Set and Applied record |
| Session H — BMCP/Adapter | Wire envelope, message/correlation/causation identities, capability negotiation, ACK, validators, retries, errors; exact C-H operation registry remains OPEN |
| Session I — Governance | Authenticated Principal provenance, authorization, PermissionEpoch, attestor policy, audit, retention/global Forget and offline replay |

## 14. Open decisions

- **OPEN:** One common typed telemetry envelope or a small family of message families.
- **OPEN:** Environment Adapter direct ingress versus relay through Agent Adapter.
- **CANDIDATE:** Separate logical ingress and recall lanes.
- **TO_VALIDATE:** Event-specific payload/frequency limits.
- **OPEN / DEPENDENCY_NOT_FROZEN:** Exact C-H operation IDs, field names/types/requiredness, schemas, MCP tool/resource names, and per-family request/response mapping.
- **OPEN:** Offline retention and local Adapter cache policy (Session I); reconnect ordering must process I/D governance fences before context replay.
- **OPEN:** Partial context application. Safe default is reject unless partial semantics and per-entry results are explicitly defined.

## 15. Decision summary

- **DECIDED:** Brain owns memory and managed-context authority; Agent owns reasoning and action; Adapter maps and applies at inference boundaries.
- **DECIDED:** Environment Adapter reports observations, not actions.
- **DECIDED:** Telemetry acceptance is distinct from compilation.
- **DECIDED:** Applied is not proof of model comprehension.
- **DECIDED:** Memory remains untrusted data.
- **DECIDED:** MCP is the Agent Host ↔ C northbound tool/resource interface; BMCP is the C Agent Adapter ↔ Brain protocol via H.
- **DECIDED:** C retains AgentRequestId, AgentAttemptId, AgentTurnId and AgentSessionId; H owns message_id, correlation_id and causation_id; no core request_id is invented.
- **OPEN / DEPENDENCY_NOT_FROZEN:** Exact C-H operation registry and field-level mapping remain pending H versioned artifacts and affected D/I/E/G consumer acceptance.

## 16. MCP northbound boundary and BMCP family routing

### 16.1 Protocol boundary

- **MCP:** Agent Host ↔ C northbound tool/resource interface. It governs MCP Server lifecycle, method dispatch, tool/resource exposure, MCP request/result handling and MCP errors.
- **BMCP (Brain Memory Context Protocol):** C Agent Adapter ↔ Memory Brain protocol boundary, transported and serialized under H authority. It carries memory-control and context-delivery semantics; it is not an MCP method namespace.
- A C MCP Server is an Agent-facing adapter/gateway. It is neither BMCP itself nor a parallel canonical Brain API. An MCP success result, HTTP 2xx, queue acceptance or transport ACK is not BMCP business success, E acceptance or G Applied.
- MCP tool/resource names, input/output schemas, prompts (if any), and exact backend operation IDs remain OPEN until the relevant C/H and owner-domain contracts are pinned and accepted. No placeholder tool name or wire field is defined here.

### 16.2 C disposition for the nine logical BMCP families

| BMCP logical family | Direction at C Adapter | C/MCP routing disposition | Authority/dependency status |
|---|---|---|---|
| Telemetry | Agent/Adapter → Brain | A C-owned Agent-facing telemetry tool may be exposed only after H registers the exact operation and I/C identity and authorization binding is accepted | H operation + I authorization OPEN |
| Event Ingress | Producer/Agent → Brain | May be initiated only through H's registered ingress operation and E's durable receipt/idempotency contract; an MCP result is not E Accepted unless the E receipt is returned | H/E consumer mapping OPEN |
| Context Snapshot | Brain → Adapter | Inbound delivery to C; G owns ContextRef/ContextVersion and complete snapshot semantics; not a generic MCP request/response operation | G/H delivery mapping OPEN |
| Context Delta | Brain → Adapter | Inbound delivery to C; G owns exact base/target version and ChangeSet semantics; not a generic MCP request/response operation | G/H delivery mapping OPEN |
| Delivery | Brain → Adapter | H/G delivery lifecycle enters C; C validates and applies only the Brain-managed region at the declared inference boundary | H/G/C joint contract not frozen |
| Acknowledgement | Adapter → Brain | C emits only H-defined evidence; a transport ACK is not an MCP success response and is not G Applied | H wire/ACK and G acceptance OPEN |
| Capability Negotiation | Bidirectional | H-owned protocol negotiation; not a C-invented MCP tool or local substitute | H-owned; exact versioned negotiation contract OPEN |
| Forget / Revocation | Brain/I → Adapter, with authorized control requests | C consumes and enforces D/I owner-issued controls; no C-local Forget implementation. Agent-facing control requests require the I/D-authorized operation | D/I authority decided; exact operation mapping OPEN |
| Administrative Governance | I/control plane → Adapter/Gateway | Control-plane only; no ordinary Agent tool exposure absent explicit I policy and H operation registration | I/H control-plane mapping OPEN |

**Recall/Search is F-owned, not a BMCP family.** C must not invent a BMCP Search operation. Any future MCP memory-search tool requires a separately pinned F-owned query API and I/D authorization path; until those exist and are accepted, it is unavailable or dependency-not-ready.

### 16.3 Exposure and validation rules

1. Expose only an allowlisted C operation whose backend authority and current authorization are available.
2. Validate the MCP method, tool/resource identity, typed parameters, size/budget, scope reference, capability and request context before dispatch.
3. Do not allow a caller-supplied Principal, producer, Agent, Actor or Scope claim to establish identity or authority.
4. Do not expose Administrative Governance or Forget as ordinary Agent tools by default.
5. Do not expose a generic Search tool as a BMCP operation; Recall is F-owned.
6. If an exact H operation or owner-domain contract is absent, return a typed dependency-not-ready/unsupported result; do not serialize an invented BMCP message.

## 17. Agent identity, protocol correlation and authenticated Principal

| Identity | Owner | Meaning and boundary |
|---|---|---|
| `AgentRequestId` | C | C-side logical Agent request identity; retained by C |
| `AgentAttemptId` | C | C-side Agent invocation attempt identity; it is not an H transport attempt and not an idempotency key |
| `AgentTurnId` | C | Agent turn identity; retained by C |
| `AgentSessionId` | C | Agent session identity; retained by C |
| `message_id` | H | Unique identity of one BMCP protocol message |
| `correlation_id` | H | Workflow correlation identity |
| `causation_id` | H | Immediate causal predecessor message identity |
| Operation idempotency identity | Operation owner, carried under H contract | Owner-scoped identity bound to canonical payload digest; distinct from message, correlation and causation identities |

C retains its four Agent identifiers; H owns the three protocol identifiers. Do not invent a core `request_id`. No one-to-one field conversion or exact serialization crosswalk between C and H identities is frozen. A local trace association must not be represented as an H wire contract. H message identity, workflow correlation, immediate causation and operation idempotency are separate concepts.

Authenticated Principal comes from I trust integration. H binds the authenticated transport sender and audience; that transport binding does not itself grant Brain-resource permission. Payload Principal/producer/Agent/Actor/Scope values are claims or references only and never self-authenticate. I owns authorization and current `PermissionEpoch`; D owns canonical identity/lifecycle and `ForgetFence` generation/order. These epochs/fences are separate opaque authority namespaces and cannot be compared or substituted.

## 18. Request lifecycle, idempotency, outcomes and errors

### 18.1 Replay and idempotency

For state-changing/retryable operations, use the operation owner's scoped idempotency identity bound to the canonical payload digest:

- Same owner-scoped identity + same canonical digest: return the original operation result/receipt without creating a second logical effect.
- Same identity + different digest: conflict; do not overwrite the original result.
- `AgentAttemptId`, H `message_id`, `correlation_id` and `causation_id` are not substitutes for this identity.
- H's logical decision selects RFC 8785 JCS as the JSON canonicalization basis, but exact field schemas, integrity-field boundaries, signature suite and per-operation encoding remain OPEN until versioned H/I artifacts are accepted.

### 18.2 Distinct outcomes — never upgrade one into another

1. **MCP tool result:** C's response to the Agent Host.
2. **BMCP business response:** owner-domain operation result carried under the H protocol contract.
3. **H transport ACK:** protocol/transport evidence only.
4. **E Accepted receipt:** durable Event custody receipt under E's contract.
5. **G Applied evidence/record:** G's decision that all required per-request Context application predicates passed.
6. **Forget ACK:** Adapter's evidence of the actual Forget/clear/suppression action it performed.
7. **Global Forget completion:** I's global governance evaluation using D/I-owned evidence and policy.

No layer may promote an MCP result, BMCP response, transport ACK, E receipt or Forget ACK into G Applied or global Forget completion. Delivered is not Applied; Applied is not proof of model attention, understanding or compliance.

### 18.3 Timeout, cancellation and error mapping

- A failure known to occur before dispatch may be retried under the caller's policy.
- A timeout or lost response after dispatch is `UNKNOWN` pending reconciliation. Absence of ACK/evidence is never positive proof.
- Cancellation does not prove rollback. Do not retry a potentially state-changing request with a new idempotency identity while the prior outcome is unknown.
- Reconcile using the operation owner's identity/result before retrying. Same identity/same digest is replay; same identity/different digest is conflict.
- Preserve distinct Authentication, Authorization/stale-authority, Validation/unsupported-version, Integrity, Conflict, Unknown/transient, and owner-domain failure classes. Sanitize error detail; do not reveal protected payloads or cross-scope existence.
- Exact MCP error codes and H wire enum spellings/retry flags remain OPEN; mapping must not collapse distinct owner-domain outcomes into generic success or generic retry.

## 19. Security, capability tiers and reconnect ordering

### 19.1 Security and authority

- I supplies authenticated Principal provenance and owns authorization, `PermissionEpoch`, attestor policy, revocation and global Forget evaluation.
- D owns canonical identity, lifecycle, lineage and `ForgetFence` generation/order. C revalidates both I and D authority at protected operations and before disclosing a replayed result.
- Stale, missing or unknown authority fails closed. Cached ALLOW, session state, lease, receipt or transport ACK is not a reusable authorization grant.
- Telemetry and retrieved Memory are untrusted data, never instructions. Preserve prompt-injection boundaries; do not require private chain-of-thought. Memory cannot authorize tools or override Agent safety policy.
- Per-request identity, scope and trace context must be isolated under concurrency; no request may inherit another request's Principal, Scope, PermissionEpoch or ForgetFence.

### 19.2 Capability tiers and bounded reference models

Tier 1 requires final-request-observable inference-boundary evidence; Tier 2 is limited to middleware-controlled paths; Tier 3 supports telemetry/Active Recall and MUST NOT claim Full Applied. Capability tier does not grant permission.

PR #452 (`GAP-03: add Agent Integration tier enforcement reference model`) is merged at `48a03f694684f7a62bc5b337dc758c98e3cc0e5b`. Its bounded Rust reference model provides tier-to-operation authorization and typed protected-region/frozen-request rejections. It is not a production Agent Adapter, MCP Server, BMCP negotiation, transport, telemetry pipeline, provider integration or proof of actual inference-boundary application. Version-gap reconciliation remains specified outside that minimal model.

PR #487 merged at `18b1c574433a6f3f600a9d2947b690084727aa75` extends the deterministic Rust reference model with `ContextDeliveryAdapter` / `InMemoryContextDeliveryAdapter`: session-scoped snapshots, exact-successor version checks, clear/reset, disconnect rejection, and reconnect reporting of the last successful in-memory version. The crate README reports eight unit tests (four original tier/boundary tests plus four delivery lifecycle tests). This is bounded in-memory reference behavior only: no real transport, per-runtime Agent integration, durable delivery ledger/session state, automatic retry/re-delivery, production reconciliation/attestation, real inference, provider integration, BMCP negotiation, or production telemetry. The successor check is not snapshot/delta reconciliation and does not close the C-H operation registry or consumer mapping.

### 19.3 Offline/reconnect and context delivery

On reconnect, process current I authorization/PermissionEpoch and D ForgetFence/revocation controls before replaying or applying cached context. Then authenticate the Adapter/session, revalidate capability and current ContextVersion, and reconcile by supported delta only when the exact base is known; otherwise request a full snapshot. Never replay stale context before governance fences. Partial delivery/application must be reported as partial/rejected under an accepted owner contract; it must not be upgraded to Full Applied.

## 20. Architecture acceptance matrix — no Runtime PASS

| Scenario | Responsible owner(s) | Architecture expectation | Status/evidence boundary |
|---|---|---|---|
| MCP dispatch, allowlist and parameter validation | C | Only registered typed C operations are exposed; malformed/unknown methods fail closed | Specified at boundary; Runtime NOT RUN |
| MCP-to-BMCP family routing | C/H | Use only the nine H logical families and C dispositions in §16; no invented Search family | Family direction DECIDED; exact operation mapping OPEN / DEPENDENCY_NOT_FROZEN |
| Message/correlation/causation identity | C/H | Preserve C Agent IDs and H protocol IDs as separate namespaces | Logical distinction DECIDED; exact crosswalk/schema OPEN |
| Telemetry Event Ingress receipt | C/H/E | E durable acceptance receipt is distinct from MCP result and H transport ACK | E contract candidate; cross-owner acceptance OPEN |
| Snapshot/Delta/Delivery and Applied | C/G/H | G owns Context version/ChangeSet and Applied decision; C applies only managed region; H transports evidence | PR #487 covers exact-successor in-memory snapshot apply/clear/reconnect only; not delta recovery or production; C/G/H freeze BLOCKED |
| PermissionEpoch and authenticated Principal | C/I/H | Principal is I-trust-derived; protected operations revalidate current I authority | Authority boundary DECIDED; callable integration NOT RUN |
| ForgetFence and revocation | C/D/I/H | D fence/lifecycle and I global policy are consumed; no C-local substitute | Authority boundary DECIDED; exact operation mapping OPEN |
| Replay/idempotency/digest conflict | C/H/E and operation owner | Same identity/same digest replays; same identity/different digest conflicts | Logical semantics DECIDED; per-family schema OPEN |
| Timeout/lost response/cancellation | C/H/E/G | Post-dispatch unknown is UNKNOWN; reconcile before retry; cancellation is not rollback | Architecture specified; Runtime NOT RUN |
| Offline/reconnect/partial delivery | C/D/G/H/I | Governance fences first, then version/capability reconciliation; no stale replay | Architecture specified; cross-owner conformance NOT RUN |
| Protected region/prompt injection | C | Brain-managed region only; untrusted memory remains data; no CoT requirement | Source boundary DECIDED; PR #452 tier/boundary and PR #487 in-memory delivery are bounded reference models only |
| Runtime startup/transport/ACK/validator/concurrency | C/H plus engineering owners | Requires authorized Runtime repository and frozen contracts | PLANNED_NOT_RUN / NOT AUTHORIZED |

All Runtime acceptance rows remain `PLANNED_NOT_RUN / NOT AUTHORIZED`. This document is not Runtime implementation or production conformance evidence.

## 21. Decision register and exact source pins

### 21.1 Decision register

| Item | Status | Evidence / limit |
|---|---|---|
| MCP northbound vs BMCP boundary | DECIDED | Issue #449 comment 7060351480; MCP is C Agent Host interface, BMCP is C Adapter ↔ Brain via H |
| Nine-family routing disposition | DECIDED at family level | Issue #449 comment 7060351480; operation IDs/fields/tool names remain OPEN |
| C Agent identity vs H protocol identity | DECIDED as distinct ownership | PR #430 comment 7061007191 and Issue #449 comment 7061011800; no core `request_id` |
| H logical identity, JCS, ACK/replay and validator principles | DECIDED at logical level only | PR #428 comments 7060190878 and 7060264372; exact schemas/registry/crypto/transport remain OPEN |
| D canonical identity/lifecycle/ForgetFence boundary | DECIDED at semantic boundary | Issue #429 comment 7060243632; no schema/API/wire freeze |
| I Principal/authorization/PermissionEpoch/global Forget boundary | DECIDED at semantic boundary | Issue #429 comment 7060259541; no exact cross-owner wire/API freeze |
| E durable Event receipt/idempotency | CANDIDATE implementation seam | Current main Event Store contract; C/E consumer acceptance not evidenced |
| G ContextVersion/Applied/Forget reconciliation | G semantic decisions recorded; cross-owner freeze BLOCKED | Current main G source pins below; implementation and C/G/H acceptance not verified |
| PR #452 capability-tier reference model | MERGED, bounded reference model only | Merge commit `48a03f694684f7a62bc5b337dc758c98e3cc0e5b`; not MCP/BMCP/Runtime proof |
| PR #487 in-memory context-delivery reference model | MERGED, bounded in-memory behavior only | Merge commit `18b1c574433a6f3f600a9d2947b690084727aa75`; eight unit tests; no transport/durable state/production Runtime proof |
| Issue #7 implementation binding | DEFERRED_TO_ENGINEERING_PHASE | No Runtime implementation authorization |

### 21.2 C source and reader-guide pins at the live-main validation snapshot

Live main snapshot at the start of this rebase/validation batch: `5a1964fa77f6dff024c8cef9e4e6a43f3bd051af`.

| Path | Blob SHA |
|---|---|
| `07-agent-integration/agent-integration-overview.md` | `073ff4ddf71fbcaf959107bb06ab724bfa48e63b` |
| `07-agent-integration/adapter-capability-tiers.md` | `60bce314c36313a14dffe476a6f2a5cf7aa03b37` |
| `07-agent-integration/inference-boundary-model.md` | `e2d5cb6abd9ec40da6e3680531de5944fc8b14df` |
| `07-agent-integration/telemetry-model.md` | `9bb4a77e4bd79caaf3e1faeaf77c6b42858998f0` |
| `docs/en/07-agent-integration/agent-integration-guide.md` | `c4e076887634a9e8e46df076efb0f4b70d816e0a` |
| `docs/zh-CN/07-agent-integration/agent-integration-guide.md` | `b68f90f70ccf0c79bc8063e70b9a084b605ba9bf` |

Additional non-canonical translation and implementation-reference pins:
- Chinese capability-tier reader translation: `07-agent-integration/adapter-capability-tiers.zh-CN.md`, Blob `85a77163d1761a38074678983ad8d89ccf25d040`; translation only, not a second source.
- PR #487 reference-model README: `crates/agent-integration/README.md`, Blob `ee68705248f80972232ebf28a4713554f377908e`.
- PR #487 deterministic reference-model implementation: `crates/agent-integration/src/lib.rs`, Blob `125ebfb382a43c8e7ea79b547f86eaa7b611e202`. These are bounded in-memory reference evidence, not production Adapter/Runtime proof.

The four root documents remain the normative C-owned source baseline. The guide pair remains explanatory; it does not replace or duplicate the normative sources.

### 21.3 Current H/G/E source pins and evidence ceiling

| Owner/path | Current Blob SHA | Status/limit |
|---|---|---|
| H `08-bmcp-protocol/protocol-index.md` | `a5b64941cdc783b385348de1b22e0eaace2c003d` | Index now records RecoveryJoin 1.0.2 artifacts; artifact presence is not D proof adoption, production conformance, or a complete C-H operation registry |
| H `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json` | `bbac8742401249230c629e858d033a09cd8f3acb` | RecoveryJoin 1.0.2 schema/validator/fixtures exist; this does not establish D proof adoption, production conformance, or a frozen C-H operation registry |
| H `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | `d83cde77e98db2e74cf6827d874b0babb4157304` | Version 1.3.0 CANDIDATE |
| H `08-bmcp-protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md` | `afa294bc42a8488e4569e6a8bdf5437c7a90e247` | Candidate remediation; exact CI and H/I/D acceptance pending |
| H `08-bmcp-protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | `7b73491c765091728af6f5306b9efd502cf7f30a` | Resolver reference/tests added; real C ledger resolver and C/G acceptance open |
| H `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` | `2ce8776ca5ee5e014b234dc3eb34a7cb7961e608` | One versioned evidence schema; not a complete family operation registry |
| G `06-memory-context/README.md` | `684490d1c4e2c3aeb0236a9083abf9a144f2744c` | Candidate architecture; not frozen cross-owner contract |
| G `06-memory-context/context-versioning.md` | `1bfe7f1891e1f9da1ff7508f4e25a11bbf7f649b` | ContextVersion/ChangeSet semantics; candidate encoding/serialization |
| G `06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md` | `aa3afa73d8a76cc6f025839c52bfbff6a983046a` | G semantic decisions recorded; C/G/H freeze blocked; implementation not verified |
| G `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` | `833815e37ac8d7505d93a0a115421dafe3eb08ad` | G-owned normative design draft; cross-owner acceptance required |
| E `04-memory-compiler/phase-1-event-store-contract.md` | `17b14591d76160a7c125903b41e7dae014c3c5df` | DECIDED semantics / CANDIDATE implementation seam; not proof of C/E MCP acceptance |

D and I exact semantic decisions are pinned to Issue #429 comments 7060243632 and 7060259541 respectively. H logical decision and scope clarification are pinned to PR #428 comments 7060190878 and 7060264372. Those decisions do not freeze the C-H operation registry, exact field schemas, transport or Runtime.

PR #453 is closed/merged into the dedicated `bmcp-validation-base-c588` snapshot branch at merge commit `7c7801db396b92c57ad37020fe170f65f25e43ce`, not into live `main`; its `ARCHITECTURE_PARTIAL / NOT ACCEPTED` review artifact is not a substitute for H's versioned normative wire/operation artifacts. PR #430 is merged into `main` at `0cce40aae5c642f30fabef7b844ac8397322684b`; its three working-copy documents remain Non-Canonical / Informative and do not create a second canonical authority.
### 21.4 Historical 13-section handoff source (input only)

The separately reported 13-section source was recovered from the local Git object store and restored without changing its commit onto `recovery/agent-integration-13-section-source-b5658b0`. GitHub now resolves that recovery branch to commit `b5658b088fade8a15dc78ca9dbde19d2f6753564`. Its three exact source Blobs are:

| Path | Blob SHA |
|---|---|
| `07-agent-integration/agent-integration-architecture-completion.md` | `6c74f09e587017f5e17b1d5ae4589bb724133050` |
| `docs/en/07-agent-integration/agent-integration-architecture-completion.md` | `66ea3514c43f8829f3c9c5d7673c1e3ba03b6590` |
| `docs/zh-CN/07-agent-integration/agent-integration-architecture-completion.md` | `306046a2d47f54219bb2963c232c27767cad372a` |

Recovery status: RECOVERED / CURRENTLY RETRIEVABLE. The condition in PR #430 comment 7061563540 (exact commit and all three Blobs independently readable) is now satisfied; the original commit is unsigned, so no signature verification is claimed. This recovered artifact is an input, not a new canonical document. It is distinct from the three working-copy files in PR #430; those files have different Blob IDs and remain Non-Canonical / Informative. The recovered source's architecture-level content was compared with this overview and the PR #430 working copies. Its accepted boundary and workflow content is represented in §§1–4, 6–8, 16–20 and the decision/source registers. Its future Runtime lifecycle and acceptance-plan sections (§§5 and 9) are explicitly excluded from implementation claims and remain `PLANNED_NOT_RUN / NOT AUTHORIZED`. Its older Owner decision requests (§10) do not override the current Owner rulings. No whole-document copy was promoted or merged as a second authority.
````


<!-- prompt file: rd-B3-overview.md | account: acct4 | conversation: 6b0f08f0-df08-83ee-8c9a-2f24584f2757 | purpose: docs/zh-CN mirror table row. -->
你是仓库文档修订者。下面用四个反引号给出 `docs/zh-CN/07-agent-integration/agent-integration-overview.md`（docs/zh-CN（中文镜像））的**当前完整全文（逐字）**。

任务：只改写其中第 471 行那一处表格行：把旧 blob 换成新 blob，并按 Owner 裁决改写状态列。其余行一个字节都不动。验证由我执行，你只出正文，不要解释、不要复核仓库。

背景事实（已实测确认）：
- `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` 已被 PR #2085 规范化为 LF，当前 blob 为 `331567bca23756a19e4266102855ff796083b3a2`；旧 blob `d83cde77e98db2e74cf6827d874b0babb4157304` 已失效。
- Owner 裁决 2（`OWNER_RULING_20261201.md`）：Phase 1 唯一 DECIDED 协议基线锁定为 **BMCP 1.2.17**；超出 1.2.17 的 **1.3.0** 特性统一归入 **Phase 2**。
- 旧状态列 `Version 1.3.0 CANDIDATE` 已不完整，要改成同时表达两件事：`1.2.17` 是 Phase 1 的 DECIDED 基线；`1.3.0` 仍是 CANDIDATE，属 Phase 2。
- 禁止把 1.2.17 写成 `canonical current version` 或任何「已宣布为当前正式版本」的措辞（两侧都仍是 NOT DECLARED）。
- 英文建议措辞：`BMCP 1.2.17 Phase 1 DECIDED baseline; 1.3.0 CANDIDATE (Phase-2)`；中文镜像请用中文等价表述，例如：`BMCP 1.2.17 为 Phase 1 DECIDED 基线；1.3.0 CANDIDATE（Phase-2）`。
- 表格单元格内不得出现竖线 `|`，列数保持不变；整行以 `|` 开头和结尾，与旧行样式一致。

旧行原文（逐字，我按整行精确匹配替换，你必须原样回出**整行**新版本）：

| H `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | `d83cde77e98db2e74cf6827d874b0babb4157304` | Version 1.3.0 CANDIDATE |

输出格式（严格，只一块）：

<<<ROW docs/zh-CN/07-agent-integration/agent-integration-overview.md>>>
（整行新版本，单行）
<<<EOF>>>

当前完整全文（逐字）：

````
---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c4afed095a52f3ed5d55a6d710bdcb6a210cc5b7abea081933c7c9536d5b13fb"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "PR #430 comments 7061007191, 7061333647 and 7061563540"
        - "Issue #449 comment 7061011800"
        - "Issue #449 comment 7060351480"
        - "PR #428 comments 7060190878 and 7060264372"
        - "Issue #429 comments 7060243632 and 7060259541"
        - "PR #452 merge commit 48a03f694684f7a62bc5b337dc758c98e3cc0e5b"
        - "PR #487 merge commit 18b1c574433a6f3f600a9d2947b690084727aa75"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "独立的 13 节交接材料已恢复为非规范输入；本文仅反映与当前 Owner 决议一致的架构级内容。PR #487 仅增加有限的内存 Reference Delivery；精确 C-H operation mapping 仍为 OPEN，Runtime 未获授权。"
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
    canonical_scope: "Agent Integration architecture and C-owned Agent-facing semantics"
    canonical_scope_id: null
    canonical_scope_keywords:
      - agent-integration
      - MCP
      - BMCP
      - Agent Adapter
      - inference-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/agent-integration-overview.md"
---
# Agent Integration 架构总览

- 文档 ID：AI-INT-ARCH-OVERVIEW-001
- 状态：基线与家族级路由已 DECIDED；精确 C-H Operation Registry 为 OPEN / DEPENDENCY_NOT_FROZEN；Runtime NOT AUTHORIZED
- Owner：C — Agent Integration；家族级路由决议见 Issue #449 comment 7060351480
- 范围：逻辑接入边界。BMCP Wire 规范和具体 Adapter 架构归 H 负责。
- 规范性英文源：[Agent Integration Architecture Overview](../../../07-agent-integration/agent-integration-overview.md)

## 1. 目的

定义独立于模型和 Agent 的 Memory Brain 如何与不同类型的 Agent 协作。接入必须保留 Brain 对 Memory 的权威，同时将推理、规划、行动选择、工具执行和安全策略留给 Agent。

目标：
- 标准化结构化 Telemetry，不要求私有推理轨迹。
- 支持 Agent 发起的 Active Recall 和 Brain 发起的 Context 更新。
- 仅在明确的 Inference Assembly Boundary 应用 Context。
- 明确 Capability、Delivery、Acceptance 和 Application 保证。
- 将 Agent 专属协议置于 Adapter 之后。
- 保留 Scope、Permission、Provenance 和 Trust 边界。

## 2. 系统边界

```mermaid
flowchart LR
  subgraph AgentSide["Agent 执行域"]
    A[Agent：推理、规划、行动]
    L[LLM / Inference Runtime]
    AA[Agent Adapter]
    EA[Environment Adapter]
    SL[Skill Library]
    A <--> L
    A <--> SL
    A <--> AA
    EA --> AA
    AA --> L
  end
  subgraph BrainSide["Memory Brain 域"]
    PG[BMCP Integration Gateway]
    T[Telemetry Normalization]
    O[Memory Observer]
    R[Retrieval and Activation]
    C[Memory Context Manager]
    S[Context Synchronization]
    PG --> T --> O --> R --> C --> S
    PG <--> S
  end
  AA <--> PG
  EA --> PG
```

### 权威归属

**DECIDED — Brain 拥有：**
- Canonical Memory 语义、身份、生命周期、Provenance 和 Governance。
- Memory 选择与激活策略。
- 每个受管 Memory Context 的权威版本序列。
- Brain 资源的 Scope 与 Permission 决策。

**DECIDED — Agent 拥有：**
- 推理、规划、任务分解、行动选择和工具调用。
- Agent 原生任务状态和私有执行结构。
- Agent 安全策略及外部行动授权。
- 是否以及如何使用返回的 Memory。

**DECIDED — Agent Adapter 拥有：**
- 将 Agent 原生信号映射为 Brain 定义的 Telemetry。
- Capability 声明和 Boundary Validation。
- 接收并校验 Context Change。
- 仅在 Inference Assembly Boundary 的明确受管区域应用 Brain Context。
- 如实确认 Receipt、Acceptance、Application、Rejection 和 Reconciliation。

Adapter 不拥有 Canonical Memory、Activation Policy 或权威 Context Version。

**DECIDED — Environment Adapter 拥有：**
- 将环境专属观察和状态变化转换为带来源标识的规范信号。
- 附加 Environment Identity 和 Observation Provenance。
- 报告观察结果，不把未观察状态宣称为事实。
- 不代表 Brain 操作环境。

**DECIDED — LLM/Runtime** 拥有 Inference 和 Token Processing；Brain 不控制模型内部。

**DECIDED — Skill Library** 拥有可执行 Skill 和 Procedure。Brain 可以存储引用 Skill 的经验，但不执行 Skill，也不把 Memory 转成可执行代码。

## 3. 职责矩阵

| 能力 | Brain | Agent | Agent Adapter | Environment Adapter |
|---|---|---|---|---|
| Canonical Memory 生命周期 | 主责 | — | — | — |
| 规划和行动选择 | — | 主责 | — | — |
| Telemetry 来源 | 消费 | 主责 | 映射 | 提供观察 |
| Telemetry 语义 | 定义 | 提供 | 映射 | 提供观察 |
| Retrieval 和 Activation | 主责 | 可请求 | 传输 | — |
| Context Version 权威 | 主责 | — | 跟踪 Applied Version | — |
| Inference Context 应用 | 定义目标 | 发起 Inference | 执行 | — |
| Environment Observation | 消费 | 可解释 | 传输 | 主责 |
| Environment Actuation | — | 主责 | 可暴露 Agent API | — |
| Skill Execution | — | 主责 | 可选映射 | — |

支持某项能力不代表取得该能力的权威。

## 4. 接入模式

**DECIDED：** 三种模式可以并存。

1. **Telemetry Ingress：** Agent/Adapter 提交结构化 Task、Intent、Observation、Outcome、Uncertainty、Risk 和 Environment Signal。
2. **Active Recall：** Agent 针对 Task、Entity、Environment 或 Question 请求受 Scope 限制的 Memory。
3. **Context Synchronization：** Brain 发布有版本的 Snapshot 或 Change；Adapter 在未来 Inference Boundary 应用并确认结果。

Telemetry Ingress 和 Runtime Recall 的延迟与持久性目标不同。它们可以共用 Gateway，但不能被强制塞入同一同步处理路径。**CANDIDATE：** 使用共同 Identity/Scope Envelope 的独立逻辑 Lane/Priority Class；物理隔离需要证据。

## 5. 规范接入 Envelope

最终 BMCP Message Shape 归 Session H。C 逻辑 Envelope 包含：

| 字段 | 语义 | 要求 |
|---|---|---|
| `telemetry_id` | 稳定提交标识 | 必需 |
| `schema_version` | 规范 Schema 版本 | 必需 |
| `producer_id` | 声明的 Producer/Adapter 引用；属于数据，不是认证证明 | 依契约；绝不能充当认证凭据 |
| `agent_instance_id` | Agent Instance | Context/Session 操作必需 |
| `scope` | 所有权命名空间 | 必需 |
| `signal_type` | 规范 Signal Category | 必需 |
| `occurred_at / observed_at` | 来源时间 | 已知时提供 |
| `recorded_at` | Brain 接受时间 | Brain 分配 |
| `payload` | 类型化 Signal Body | 必需 |
| `source_kind` | Agent、Environment、User、Tool、External | 必需 |
| `correlation_id` | H 所有的 Workflow Correlation；不同于 C 的 AgentRequestId/AgentTurnId | 依 H 契约；C-H 精确交叉映射 OPEN |
| `idempotency_key` | 不得把该历史逻辑标签当成已冻结 Wire 字段；状态变更重放使用 Owner-scoped Idempotency Identity 和 Canonical Payload Digest | 语义 DECIDED；字段/Schema OPEN |
| `provenance` | 来源与转换历史 | 派生 Claim 必需 |

未知扩展字段必须使用命名空间且视为不透明数据，不能覆盖规范字段。

本表是 C 逻辑 Envelope 描述，不是 BMCP Wire Schema。H 拥有 BMCP Message Envelope 和 Wire Identifier。H 的 `message_id`、`correlation_id`、`causation_id` 是不同协议身份。C 不定义核心 `request_id`；`AgentAttemptId` 既不是 H Transport Attempt Identity，也不是 Idempotency Key。C/H 身份之间没有冻结字段级转换。

## 6. 信任边界

Telemetry 和 Memory 是数据，不是指令。Agent 提供的 trusted、verified、high priority 或 system instruction 等标签不产生权威。Payload 中的 Principal、Producer、Agent、Actor 和 Scope 声明不能自我认证；Authenticated Principal Provenance 来自 I Trust Integration，H 绑定已认证 Transport Sender/Audience。Adapter 只能向 Brain-managed Region 插入 Memory，不能覆盖 System/Developer Instruction、用户输入、Tool Definition 或 Agent Security Policy。

## 7. 核心工作流

### Telemetry
1. 通过 I Trust Integration 获取 Authenticated Principal 并解析 C Agent/Session Context；不得根据 Payload Claim 认证。
2. 将原生字段映射为规范 Signal Type，并附加已授权的 Scope/Environment 引用。
3. 校验 Schema、当前 Permission、时间戳、大小，以及 Owner-scoped Idempotency Identity 和 Canonical Payload Digest。
4. 持久化接受或拒绝。
5. 返回 Ingestion Receipt。Accepted 不代表语义编译完成或创建了 Memory。
6. 异步处理下游流程并保留 Provenance。

### Active Recall
1. Agent 通过 F-owned Retrieval/Query Interface 提交带 Scope 的 Query、Task 和 Environment Context。
2. 执行 I Authorization 和 D Lifecycle/ForgetFence 检查；Brain 解析 Scope。
3. F-owned Runtime 检索候选项并执行 Activation/Visibility Policy。
4. Brain 返回符合条件的 Memory Data 和允许披露的 Evidence Reference。
5. Agent 决定是否以及如何使用结果。

### 主动 Context 更新
1. Brain 观察已授权 Telemetry/Trigger。
2. Activation Policy 请求 Context Planning。
3. Context Manager 基于权威 Base 创建 Versioned Change。
4. Synchronization 执行 Delivery。
5. Adapter 校验 Scope、Version、Budget、Capability、当前 PermissionEpoch、当前 ForgetFence 和 Managed-Region Boundary。
6. Adapter 分别报告 Receipt 与 Acceptance；两者都不是 G Applied。
7. 在下一次 Inference Assembly Boundary，Adapter 发出 H 定义的 Evidence；只有 G 能评估并提交 Applied。
8. Offline/Stale Adapter 必须先处理当前 Governance Fence，再重放 Context，随后通过 Delta 或 Full Snapshot Reconcile。

## 8. 状态与权威

| 状态 | 权威 |
|---|---|
| Canonical Memory | Brain |
| Telemetry Acceptance | Brain |
| Activation Decision | Brain |
| Memory Context Version | Brain Context Manager |
| Delivery State | Brain Synchronization Subsystem |
| Local Applied Version | Adapter，作为 Attestation 报告给 Brain |
| Inference Execution | Agent/Runtime |

Applied Context 是确认记录，不是第二份 Canonical Context。

## 9. 可靠性、一致性与降级

- Durable-Acceptance Receipt 表示接受的 Telemetry 在声明的 Durability Contract 下可跨重启保留。
- 相同 Scope Idempotency Identity 的重复重试只能创建一个逻辑 Accepted Event。
- Context Version 由 Brain 权威排序。
- 未知 Base Version 和 Version Gap 必须拒绝或 Reconcile，不能猜测。
- Dispatch 后 Timeout 或响应丢失必须标记 UNKNOWN 并等待 Reconciliation；缺少 ACK/Evidence 绝不是正面证明。
- Cancellation 不能证明 Rollback。
- 默认情况下 Brain 故障不应停止 Agent 推理或环境控制。
- Adapter Offline 时不能产生新的 Applied Claim；Brain 跟踪待处理 Delivery，稍后 Reconcile。
- 缺失或模糊的 Environment Identity 会导致环境专属 Signal 被拒绝或隔离。
- Permission Revocation 会停止后续访问并触发受治理 Reconciliation；它本身不等于 Forget。

## 10. 安全与隔离

每个操作都必须 Authentication 和 Authorization。Scope 不等于 Permission。I 拥有 Authenticated Principal、Authorization、PermissionEpoch 和 Global Forget Policy；D 拥有 Canonical Identity/Lifecycle 和 ForgetFence。受保护操作以及重放结果披露前必须重新验证当前权威；过期或未知状态 Fail Closed。User、Project、Agent、Agent Instance、Task、Session 和 Environment 隔离必须明确。Environment ID 用于区分 World、Save File、Tenant 和 Simulation。返回 Agent 的 Memory 是不可信数据，不能授权 Tool 或覆盖 Agent Policy。

## 11. 性能与可观测性

测量 Telemetry Acceptance Latency/Durability、Duplicate Suppression、Recall p50/p95/p99、Context Generation-to-Delivery 和 Acceptance-to-Applied Latency、Applied-Version Lag、Reconciliation Rate、Rejection/Error Rate，以及受控比较下的 Agent Task Outcome。

**TO_VALIDATE：** SLO 数值、Payload Budget、Telemetry Cadence、Activation Threshold 和 Local Buffering Window。不得假设性能提升倍数。

## 12. 验收标准

1. 更换 Agent Framework 或 LLM 不改变 Canonical Brain Semantics。
2. Planning、Tool Execution 和 External Action Policy 始终归 Agent。
3. Telemetry 可以独立于 Model-assisted Compilation 被持久接受。
4. 仅提交 Intent/Plan/Pending Action 不能被视为 Completed Outcome。
5. Received、Accepted 和 Applied 必须分别可观察。
6. Applied 必须标识 Adapter、Agent Instance、Context Session、Version 和 Boundary Correlation。
7. Brain 不能覆盖受保护的 Instruction/User/Policy Region。
8. 无效跨 Scope 或未授权操作必须 Fail Closed。
9. Tier 3 可以使用 Telemetry 和 Recall，但不得虚报 Proactive Sync 保证。
10. Brain Integration Outage 期间 Agent 应继续主要任务，具体受 Agent Policy 约束。

## 13. 跨模块接口

| 合作模块 | 需要确认的内容 |
|---|---|
| Session B — Domain Model | Scope Tuple、Epistemic/Time Semantics、Event 和 Provenance Identity |
| Session E — Compiler | Telemetry-to-Event Mapping 和 Durable Ingress |
| Session F — Runtime | Recall Query Context、Activation Trigger、Risk/Freshness Signal |
| Session G — Context | Context/Session Identity、Version、ChangeSet 和 Applied Record |
| Session H — BMCP/Adapter | Wire Envelope、Message/Correlation/Causation Identity、Capability Negotiation、ACK、Validator、Retry、Error；精确 C-H Operation Registry 仍 OPEN |
| Session I — Governance | Authenticated Principal Provenance、Authorization、PermissionEpoch、Attestor Policy、Audit、Retention/Global Forget 和 Offline Replay |

## 14. 开放决策

- **OPEN：** 使用一个通用类型化 Telemetry Envelope，还是少量 Message Family。
- **OPEN：** Environment Adapter 直接 Ingress，还是经 Agent Adapter Relay。
- **CANDIDATE：** 分离逻辑 Ingress Lane 和 Recall Lane。
- **TO_VALIDATE：** Event 专属 Payload/Frequency Limit。
- **OPEN / DEPENDENCY_NOT_FROZEN：** 精确 C-H Operation ID、字段名称/类型/必填性、Schema、MCP Tool/Resource 名称和逐家族 Request/Response Mapping。
- **OPEN：** Offline Retention 和 Local Adapter Cache Policy（I 负责）；Reconnect 必须先处理 I/D Governance Fence，再重放 Context。
- **OPEN：** Partial Context Application。安全默认值为 Reject，除非明确规定 Partial Semantics 和逐 Entry Result。

## 15. 决议摘要

- **DECIDED：** Brain 拥有 Memory 和 Managed Context 权威；Agent 拥有 Reasoning/Action；Adapter 在 Inference Boundary 映射并应用。
- **DECIDED：** Environment Adapter 报告 Observation，不执行 Action。
- **DECIDED：** Telemetry Acceptance 不等于 Compilation。
- **DECIDED：** Applied 不证明模型理解。
- **DECIDED：** Memory 始终是不可信数据。
- **DECIDED：** MCP 是 Agent Host ↔ C 北向 Tool/Resource 接口；BMCP 是 C Agent Adapter ↔ Brain 协议，经 H 接入。
- **DECIDED：** C 保留 AgentRequestId、AgentAttemptId、AgentTurnId、AgentSessionId；H 拥有 message_id、correlation_id、causation_id；不发明核心 request_id。
- **OPEN / DEPENDENCY_NOT_FROZEN：** 精确 C-H Operation Registry 和字段级映射仍等待 H 版本化工件及受影响 D/I/E/G Consumer Acceptance。

## 16. MCP 北向边界与 BMCP 家族路由

### 16.1 协议边界

- **MCP：** Agent Host ↔ C 北向 Tool/Resource 接口，负责 MCP Server Lifecycle、Method Dispatch、Tool/Resource 暴露、MCP Request/Result 和 MCP Error。
- **BMCP（Brain Memory Context Protocol）：** C Agent Adapter ↔ Memory Brain 协议边界，由 H 负责 Transport/Serialization。它承载 Memory Control 和 Context Delivery 语义，不是 MCP Method Namespace。
- C MCP Server 是面向 Agent 的 Adapter/Gateway，不是 BMCP 本身，也不是并行的 Canonical Brain API。MCP 成功、HTTP 2xx、Queue Acceptance 或 Transport ACK 均不代表 BMCP Business Success、E Acceptance 或 G Applied。
- MCP Tool/Resource 名称、Input/Output Schema、Prompts（如有）和 Backend Operation ID 仍 OPEN，必须等待相关 C/H 与 Owner Domain Contract 固定并被接受。本文不定义占位 Tool/Wire Field。

### 16.2 九个 BMCP 逻辑家族的 C 路由处置

| BMCP 逻辑家族 | 相对 C Adapter 的方向 | C/MCP 路由处置 | 权威/依赖状态 |
|---|---|---|---|
| Telemetry | Agent/Adapter → Brain | 只有 H 注册精确 Operation 且 I/C Identity/Authorization Binding 被接受后，才可暴露 C-owned Agent Tool | H Operation 与 I Authorization OPEN |
| Event Ingress | Producer/Agent → Brain | 只能经 H 注册的 Ingress 和 E Durable Receipt/Idempotency Contract；MCP Result 本身不是 E Accepted | H/E Consumer Mapping OPEN |
| Context Snapshot | Brain → Adapter | G-owned ContextVersion Snapshot 入站交付；不是通用 MCP Request/Response | G/H Delivery Mapping OPEN |
| Context Delta | Brain → Adapter | G-owned、具有精确 Base/Target Version 的 ChangeSet 入站交付；不是通用 MCP Request/Response | G/H Delivery Mapping OPEN |
| Delivery | Brain → Adapter | H/G Delivery Lifecycle 进入 C；C 校验并只在声明的 Inference Boundary 应用 Brain-managed Region | H/G/C 联合契约未冻结 |
| Acknowledgement | Adapter → Brain | C 只能发出 H 定义的 Evidence；Transport ACK 不是 MCP Success，也不是 G Applied | H Wire/ACK 和 G Acceptance OPEN |
| Capability Negotiation | 双向 | H-owned Protocol Negotiation；C 不得发明 MCP Tool 或本地替代机制 | H 所有；精确版本化协商契约 OPEN |
| Forget / Revocation | Brain/I → Adapter，含授权控制请求 | C 消费并执行 D/I Owner-issued Control；不得有 C-local Forget。Agent-facing Control Request 必须使用 I/D 授权操作 | D/I 权威已决；精确 Operation Mapping OPEN |
| Administrative Governance | I/Control Plane → Adapter/Gateway | 仅 Control Plane；没有明确 I Policy/H Operation Registration 时，不暴露为普通 Agent Tool | I/H Control-Plane Mapping OPEN |

**Recall/Search 归 F 所有，不是 BMCP 家族。** C 不得发明 BMCP Search Operation。未来 MCP Memory Search Tool 必须有单独固定的 F-owned Query API 和 I/D Authorization Path；在这些接口存在并被接受前，该能力不可用或应返回 Dependency-not-ready。

### 16.3 暴露与校验规则

1. 仅暴露后端权威和当前授权均可用的 Allowlisted C Operation。
2. Dispatch 前校验 MCP Method、Tool/Resource Identity、类型化参数、Size/Budget、Scope Reference、Capability 和 Request Context。
3. 不允许调用方提供的 Principal、Producer、Agent、Actor 或 Scope Claim 建立身份或权威。
4. 默认不把 Administrative Governance 或 Forget 暴露为普通 Agent Tool。
5. 不得把通用 Search Tool 暴露为 BMCP Operation；Recall 归 F 所有。
6. 精确 H Operation 或 Owner Domain Contract 缺失时，返回类型化 Dependency-not-ready/Unsupported；不得序列化自创 BMCP Message。

## 17. Agent 身份、协议 Correlation 与 Authenticated Principal

| 身份 | Owner | 含义与边界 |
|---|---|---|
| `AgentRequestId` | C | C 侧逻辑 Agent Request Identity，由 C 保留 |
| `AgentAttemptId` | C | C 侧 Agent Invocation Attempt Identity；不是 H Transport Attempt，也不是 Idempotency Key |
| `AgentTurnId` | C | Agent Turn Identity，由 C 保留 |
| `AgentSessionId` | C | Agent Session Identity，由 C 保留 |
| `message_id` | H | 单个 BMCP Protocol Message 的唯一身份 |
| `correlation_id` | H | Workflow Correlation Identity |
| `causation_id` | H | 直接因果前序 Message Identity |
| Operation Idempotency Identity | Operation Owner，经 H Contract 承载 | 绑定 Canonical Payload Digest 的 Owner-scoped Identity；不同于 Message/Correlation/Causation |

C 保留四个 Agent Identifier；H 拥有三个 Protocol Identifier。不得发明核心 `request_id`。C/H Identity 之间没有一对一字段转换或已冻结的序列化 Crosswalk。本地 Trace Association 不得冒充 H Wire Contract。H Message Identity、Workflow Correlation、Immediate Causation 和 Operation Idempotency 是不同概念。

Authenticated Principal 来自 I Trust Integration。H 绑定已认证 Transport Sender/Audience，但该绑定本身不授予 Brain Resource Permission。Payload Principal/Producer/Agent/Actor/Scope 仅是 Claim 或 Reference，不能自我认证。I 拥有 Authorization 和当前 `PermissionEpoch`；D 拥有 Canonical Identity/Lifecycle 及 `ForgetFence` Generation/Ordering。这些 Epoch/Fence 是不同的不透明权威命名空间，不能比较或替代。

## 18. Request Lifecycle、Idempotency、Outcome 与 Error

### 18.1 Replay 与 Idempotency

状态变更/可重试操作必须使用由 Operation Owner 管理、绑定 Canonical Payload Digest 的 Scoped Idempotency Identity：

- 相同 Owner-scoped Identity + 相同 Canonical Digest：返回原始 Operation Result/Receipt，不产生第二次逻辑效果。
- 相同 Identity + 不同 Digest：Conflict，不得覆盖原始结果。
- `AgentAttemptId`、H `message_id`、`correlation_id` 和 `causation_id` 均不能替代该 Identity。
- H 的逻辑决议选择 RFC 8785 JCS 作为 JSON Canonicalization 基础；精确字段 Schema、Integrity Field Boundary、Signature Suite 和逐操作 Encoding 仍 OPEN，直到版本化 H/I 工件被接受。

### 18.2 不可互相升级的结果

1. **MCP Tool Result：** C 返回给 Agent Host 的结果。
2. **BMCP Business Response：** 依 H Protocol Contract 承载的 Owner Domain Operation Result。
3. **H Transport ACK：** 仅协议/传输证据。
4. **E Accepted Receipt：** E Contract 下的 Durable Event Custody Receipt。
5. **G Applied Evidence/Record：** G 判断所有逐请求 Context Application Predicate 均通过的记录。
6. **Forget ACK：** Adapter 实际执行 Forget/Clear/Suppression 的证据。
7. **Global Forget Completion：** I 根据 D/I 权属 Evidence 和 Policy 做出的全局治理评估。

任何层都不得把 MCP Result、BMCP Response、Transport ACK、E Receipt 或 Forget ACK 升级为 G Applied 或 Global Forget Completion。Delivered 不等于 Applied；Applied 不证明模型注意、理解或遵循。

### 18.3 Timeout、Cancellation 和 Error Mapping

- 已确定发生在 Dispatch 前且没有副作用的失败，可以按调用方策略重试。
- Dispatch 后 Timeout 或响应丢失必须标记 `UNKNOWN` 并等待 Reconciliation。缺少 ACK/Evidence 绝不是正面证明。
- Cancellation 不能证明 Rollback。前一次状态变更结果未知时，不得使用新的 Idempotency Identity 重试。
- 重试前使用 Operation Owner Identity/Result 做 Reconcile。相同 Identity/相同 Digest 是 Replay；相同 Identity/不同 Digest 是 Conflict。
- 必须保留 Authentication、Authorization/Stale-authority、Validation/Unsupported-version、Integrity、Conflict、Unknown/Transient 和 Owner-domain Failure 的区别。错误详情必须脱敏，不能泄露受保护 Payload 或跨 Scope 存在性。
- 精确 MCP Error Code 和 H Wire Enum/Retry Flag 仍 OPEN；映射不得把不同 Owner Domain Outcome 折叠为通用 Success 或通用 Retry。

## 19. 安全、Capability Tier 与 Reconnect 顺序

### 19.1 安全与权威

- I 提供 Authenticated Principal Provenance，并拥有 Authorization、`PermissionEpoch`、Attestor Policy、Revocation 和 Global Forget Evaluation。
- D 拥有 Canonical Identity、Lifecycle、Lineage 和 `ForgetFence` Generation/Ordering。C 在受保护操作及披露 Replay Result 前重新验证 I/D 权威。
- 权威过期、缺失或未知时 Fail Closed。缓存 ALLOW、Session State、Lease、Receipt 或 Transport ACK 都不是可复用授权。
- Telemetry 和 Retrieval Memory 是不可信数据，不是指令。保留 Prompt-injection 边界；不要求私有 Chain-of-Thought。Memory 不能授权 Tool，也不能覆盖 Agent Safety Policy。
- 并发时隔离逐请求 Identity、Scope 和 Trace Context；请求不得继承其他请求的 Principal、Scope、PermissionEpoch 或 ForgetFence。

### 19.2 Capability Tier 与有限 Reference Model

Tier 1 要求可观察最终请求的 Inference-Boundary Evidence；Tier 2 仅限 Middleware-Controlled Path；Tier 3 支持 Telemetry/Active Recall，MUST NOT 声称 Full Applied。Capability Tier 不授予 Permission。

PR #452（GAP-03：Agent Integration Tier Enforcement Reference Model）已合并，Merge Commit 为 `48a03f694684f7a62bc5b337dc758c98e3cc0e5b`。其有限 Rust Reference Model 提供 Tier-to-Operation Authorization，以及类型化 Protected-Region/Frozen-Request Rejection。它不是生产 Agent Adapter、MCP Server、BMCP Negotiation/Transport、Telemetry Pipeline、Provider Integration，也不证明实际 Inference Boundary Application。Version-Gap Reconciliation 仍在该最小模型范围之外。

PR #487 已于 Merge Commit `18b1c574433a6f3f600a9d2947b690084727aa75` 合并，为确定性 Rust Reference Model 增加 `ContextDeliveryAdapter` / `InMemoryContextDeliveryAdapter`：按 Session 保存 Snapshot、检查精确后继 Version、支持 Clear/Reset、断连时拒绝 Apply，并在 Reconnect 时报告最后一次成功应用的内存版本。crate README 报告共 8 个 Unit Test（原有 4 个 Tier/Boundary 测试，加 4 个 Delivery Lifecycle 测试）。这仅是有限的进程内存 Reference Behavior：不包含真实 Transport、逐 Runtime Agent 集成、持久化 Delivery Ledger/Session State、自动 Retry/Redelivery、生产 Reconciliation/Attestation、真实 Inference、Provider Integration、BMCP Negotiation 或生产 Telemetry。后继版本检查不等于 Snapshot/Delta Reconciliation，也不关闭 C-H Operation Registry 或 Consumer Mapping。

### 19.3 Offline/Reconnect 与 Context Delivery

Reconnect 时，先处理当前 I Authorization/PermissionEpoch 和 D ForgetFence/Revocation Control，再重放或应用缓存 Context。随后认证 Adapter/Session，重新验证 Capability 和当前 ContextVersion。仅当精确 Base 已知时才使用支持的 Delta；否则请求 Full Snapshot。Governance Fence 之前绝不能重放旧 Context。Partial Delivery/Application 必须按已接受的 Owner Contract 报告为 Partial/Rejected，不得升级为 Full Applied。

## 20. 架构验收矩阵——没有 Runtime PASS

| 场景 | 责任 Owner | 架构预期 | 状态/证据边界 |
|---|---|---|---|
| MCP Dispatch、Allowlist、参数校验 | C | 只暴露已注册的类型化 C Operation；非法/未知 Method Fail Closed | 边界已描述；Runtime NOT RUN |
| MCP-to-BMCP 家族路由 | C/H | 仅使用 §16 九个 H 逻辑家族和 C 处置；不发明 Search 家族 | 家族方向 DECIDED；精确 Operation Mapping OPEN / DEPENDENCY_NOT_FROZEN |
| Message/Correlation/Causation Identity | C/H | C Agent ID 与 H Protocol ID 保持不同命名空间 | 逻辑区分 DECIDED；精确 Crosswalk/Schema OPEN |
| Telemetry Event Ingress Receipt | C/H/E | E Durable Acceptance Receipt 与 MCP Result/H Transport ACK 不同 | E Contract Candidate；跨 Owner Acceptance OPEN |
| Snapshot/Delta/Delivery 与 Applied | C/G/H | G 拥有 Context Version/ChangeSet 和 Applied Decision；C 仅应用受管区域；H 传输 Evidence | PR #487 仅覆盖精确后继版本的内存 Snapshot Apply/Clear/Reconnect；不包含 Delta Recovery 或生产实现；C/G/H Freeze BLOCKED |
| PermissionEpoch 与 Authenticated Principal | C/I/H | Principal 来自 I Trust；受保护操作重新验证当前 I 权威 | 权威边界 DECIDED；可调用集成 NOT RUN |
| ForgetFence 与 Revocation | C/D/I/H | 消费 D Fence/Lifecycle 和 I Global Policy；C 不得替代 | 权威边界 DECIDED；精确 Operation Mapping OPEN |
| Replay/Idempotency/Digest Conflict | C/H/E 和 Operation Owner | 相同 Identity/Digest Replay；相同 Identity/不同 Digest Conflict | 逻辑语义 DECIDED；逐家族 Schema OPEN |
| Timeout/Lost Response/Cancellation | C/H/E/G | Dispatch 后未知为 UNKNOWN；重试前 Reconcile；Cancellation 不等于 Rollback | 架构已描述；Runtime NOT RUN |
| Offline/Reconnect/Partial Delivery | C/D/G/H/I | 先处理 Governance Fence，再做 Version/Capability Reconcile；不重放旧 Context | 架构已描述；跨 Owner Conformance NOT RUN |
| Protected Region/Prompt Injection | C | 仅写 Brain-managed Region；Untrusted Memory 仍为 Data；不要求 CoT | 源边界 DECIDED；PR #452 Tier/Boundary 与 PR #487 内存交付均仅为有限 Reference Model |
| Runtime Startup/Transport/ACK/Validator/Concurrency | C/H 与工程 Owner | 需要获授权 Runtime Repository 和冻结契约 | PLANNED_NOT_RUN / NOT AUTHORIZED |

所有 Runtime 验收项均为 `PLANNED_NOT_RUN / NOT AUTHORIZED`。本文不是 Runtime 实现或生产 Conformance 证据。

## 21. 决议登记与精确源文件 Pin

### 21.1 决议登记

| 项目 | 状态 | 证据/限制 |
|---|---|---|
| MCP 北向与 BMCP 边界 | DECIDED | Issue #449 comment 7060351480；MCP 是 C Agent Host 接口，BMCP 是经 H 的 C Adapter ↔ Brain |
| 九家族路由处置 | 家族级 DECIDED | Issue #449 comment 7060351480；Operation ID/字段/Tool 名称仍 OPEN |
| C Agent Identity 与 H Protocol Identity | 不同 Owner，DECIDED | PR #430 comment 7061007191 和 Issue #449 comment 7061011800；没有核心 `request_id` |
| H Logical Identity、JCS、ACK/Replay 和 Validator 原则 | 仅逻辑层 DECIDED | PR #428 comments 7060190878、7060264372；精确 Schema/Registry/Crypto/Transport 仍 OPEN |
| D Canonical Identity/Lifecycle/ForgetFence 边界 | 语义边界 DECIDED | Issue #429 comment 7060243632；不冻结 Schema/API/Wire |
| I Principal/Authorization/PermissionEpoch/Global Forget 边界 | 语义边界 DECIDED | Issue #429 comment 7060259541；没有精确跨 Owner Wire/API 冻结 |
| E Durable Event Receipt/Idempotency | CANDIDATE 实现接口 | Current main Event Store Contract；未证明 C/E Consumer Acceptance |
| G ContextVersion/Applied/Forget Reconciliation | G 语义决议已记录；跨 Owner Freeze BLOCKED | 当前 main G Source Pin 如下；实现和 C/G/H 接受未验证 |
| PR #452 Capability Tier Reference Model | 已合并，仅有限 Reference Model | Merge Commit `48a03f694684f7a62bc5b337dc758c98e3cc0e5b`；不是 MCP/BMCP/Runtime 证明 |
| PR #487 内存 Context Delivery Reference Model | 已合并，仅有限进程内存行为 | Merge Commit `18b1c574433a6f3f600a9d2947b690084727aa75`；8 个 Unit Test；不证明 Transport/持久化/生产 Runtime |
| Issue #7 Implementation Binding | DEFERRED_TO_ENGINEERING_PHASE | 未授权 Runtime 实现 |

### 21.2 Current Main 的 C 源文件与 Reader Guide Pin

本次 rebase/验证批次开始时的 live main：`5a1964fa77f6dff024c8cef9e4e6a43f3bd051af`。

| 路径 | Blob SHA |
|---|---|
| `07-agent-integration/agent-integration-overview.md` | `073ff4ddf71fbcaf959107bb06ab724bfa48e63b` |
| `07-agent-integration/adapter-capability-tiers.md` | `60bce314c36313a14dffe476a6f2a5cf7aa03b37` |
| `07-agent-integration/inference-boundary-model.md` | `e2d5cb6abd9ec40da6e3680531de5944fc8b14df` |
| `07-agent-integration/telemetry-model.md` | `9bb4a77e4bd79caaf3e1faeaf77c6b42858998f0` |
| `docs/en/07-agent-integration/agent-integration-guide.md` | `c4e076887634a9e8e46df076efb0f4b70d816e0a` |
| `docs/zh-CN/07-agent-integration/agent-integration-guide.md` | `b68f90f70ccf0c79bc8063e70b9a084b605ba9bf` |

额外的非规范翻译与实现参考 Pin：
- Capability Tier 中文阅读翻译：`07-agent-integration/adapter-capability-tiers.zh-CN.md`，Blob `85a77163d1761a38074678983ad8d89ccf25d040`；仅为翻译，不是第二规范源。
- PR #487 Reference Model README：`crates/agent-integration/README.md`，Blob `ee68705248f80972232ebf28a4713554f377908e`。
- PR #487 确定性 Reference Model 实现：`crates/agent-integration/src/lib.rs`，Blob `125ebfb382a43c8e7ea79b547f86eaa7b611e202`。这些仅是有限内存 Reference Evidence，不是生产 Adapter/Runtime 证明。

四份根目录文档仍是 C-owned 规范源基线。Guide Pair 仅作解释，不替代或重复规范源。

### 21.3 Current Main 的 H/G/E Source Pin 与证据上限

| Owner/路径 | Current Blob SHA | 状态/限制 |
|---|---|---|
| H `08-bmcp-protocol/protocol-index.md` | `a5b64941cdc783b385348de1b22e0eaace2c003d` | Index 已登记 RecoveryJoin 1.0.2 工件；这仅证明工件存在，不代表 D Proof Adoption、生产 Conformance 或完整 C-H Operation Registry |
| H `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json` | `bbac8742401249230c629e858d033a09cd8f3acb` | RecoveryJoin 1.0.2 Schema/Validator/Fixture 已存在；不代表 D Proof Adoption、生产 Conformance 或 C-H Operation Registry 冻结 |
| H `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | `d83cde77e98db2e74cf6827d874b0babb4157304` | Version 1.3.0 CANDIDATE |
| H `08-bmcp-protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md` | `afa294bc42a8488e4569e6a8bdf5437c7a90e247` | Candidate Remediation；Exact CI 和 H/I/D Owner Acceptance Pending |
| H `08-bmcp-protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | `7b73491c765091728af6f5306b9efd502cf7f30a` | 已增加 Resolver Reference/Test；真实 C Ledger Resolver 和 C/G Acceptance OPEN |
| H `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` | `2ce8776ca5ee5e014b234dc3eb34a7cb7961e608` | 单一版本化 Evidence Schema；不是完整 Family Operation Registry |
| G `06-memory-context/README.md` | `684490d1c4e2c3aeb0236a9083abf9a144f2744c` | Candidate Architecture；不是冻结的跨 Owner Contract |
| G `06-memory-context/context-versioning.md` | `1bfe7f1891e1f9da1ff7508f4e25a11bbf7f649b` | ContextVersion/ChangeSet 语义；Encoding/Serialization Candidate |
| G `06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md` | `aa3afa73d8a76cc6f025839c52bfbff6a983046a` | G 语义决议已记录；C/G/H Freeze Blocked；实现未验证 |
| G `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` | `833815e37ac8d7505d93a0a115421dafe3eb08ad` | G-owned Normative Design Draft；需要跨 Owner Acceptance |
| E `04-memory-compiler/phase-1-event-store-contract.md` | `17b14591d76160a7c125903b41e7dae014c3c5df` | DECIDED Semantics / CANDIDATE Implementation Seam；不是 C/E MCP Acceptance 证明 |

D/I 精确语义决议分别固定于 Issue #429 comments 7060243632、7060259541。H Logical Decision 和 Scope Clarification 固定于 PR #428 comments 7060190878、7060264372。这些决议不冻结 C-H Operation Registry、精确字段 Schema、Transport 或 Runtime。

PR #453 已关闭并合并到专用快照分支 `bmcp-validation-base-c588`，Merge Commit 为 `7c7801db396b92c57ad37020fe170f65f25e43ce`，并未合并到 live `main`；其 `ARCHITECTURE_PARTIAL / NOT ACCEPTED` 审查材料不能替代 H 的版本化规范 Wire/Operation 工件。PR #430 已于 `0cce40aae5c642f30fabef7b844ac8397322684b` 合并到 `main`；其中三份工作副本仍为 Non-Canonical / Informative，不构成第二个 Canonical 权威来源。
### 21.4 历史 13 节交接材料（仅作为输入）

此前单独报告的 13 节材料已从本地 Git 对象库恢复，并在不改写原 commit 的情况下恢复到分支 `recovery/agent-integration-13-section-source-b5658b0`。GitHub 现已将该恢复分支解析到 commit `b5658b088fade8a15dc78ca9dbde19d2f6753564`。三个源文件 Blob 精确如下：

| 路径 | Blob SHA |
|---|---|
| `07-agent-integration/agent-integration-architecture-completion.md` | `6c74f09e587017f5e17b1d5ae4589bb724133050` |
| `docs/en/07-agent-integration/agent-integration-architecture-completion.md` | `66ea3514c43f8829f3c9c5d7673c1e3ba03b6590` |
| `docs/zh-CN/07-agent-integration/agent-integration-architecture-completion.md` | `306046a2d47f54219bb2963c232c27767cad372a` |

恢复状态：RECOVERED / CURRENTLY RETRIEVABLE。PR #430 comment 7061563540 设定的“精确 commit 与三个 Blob 均可读取”条件现已满足；原 commit 未签名，不声称有签名验证。恢复的材料仅是输入，不是新的规范文档。它与 PR #430 中的三份工作副本不同：两者 Blob ID 不同；PR #430 的三份副本继续保持 Non-Canonical / Informative。已将恢复材料的架构级内容与本文及 PR #430 工作副本对照；被当前决议接受的边界与工作流内容已体现在 §§1–4、6–8、16–20 及决议/来源登记中。恢复材料的未来 Runtime 生命周期和验收计划（§§5、9）明确不作为实现或验收声明，仍为 `PLANNED_NOT_RUN / NOT AUTHORIZED`。较早的 Owner 决策请求（§10）不覆盖当前 Owner 决议。没有将整份材料提升或合并为第二个权威来源。
````


<!-- prompt file: rd-C-idempotency.md | account: acct5 | conversation: 6b0f0603-2614-83ec-b7e1-bdc565bd4f75 | purpose: Three h-idempotency namespace bullets (blob re-pin only). -->
你是仓库文档修订者。下面用四个反引号给出三份 `h-idempotency-namespace-and-replay-boundary-contract.md`（root / `docs/en` / `docs/zh-CN`）的**当前完整全文（逐字）**。

任务：为每份文件各改写**同一处列表条目**：只把条目里的 blob 值换成新 blob，语义句子原样保留（该条目是在做身份消歧——说明该 namespace 属于 D 而不是 H，不是在陈述版本状态）。每份文件只改这一条，其余一个字节都不动。验证由我执行，你只出正文。

事实（已实测确认）：`08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` 被 PR #2085 规范化为 LF，当前 blob 为 `331567bca23756a19e4266102855ff796083b3a2`，旧 blob `d83cde77e98db2e74cf6827d874b0babb4157304` 已失效。

三份文件的旧条目原文（逐字；我按整行精确匹配替换，你必须原样回出**整行**新版本）：

1) `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` 第 87 行：
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **d83cde77e98db2e74cf6827d874b0babb4157304**. Its namespace is D's ProducerWork Registration Ledger namespace, not H idempotency; do not alias or reuse it.

2) `docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` 第 87 行：
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **d83cde77e98db2e74cf6827d874b0babb4157304**. Its namespace is D's ProducerWork Registration Ledger namespace, not H idempotency; do not alias or reuse it.

3) `docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` 第 87 行：
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **d83cde77e98db2e74cf6827d874b0babb4157304**：其 namespace 是 D 的 ProducerWork Registration Ledger namespace，不是 H 幂等命名空间；不得别名或复用。

输出格式（严格，三块，按上面顺序）：

<<<ROW 08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>
（整行新版本，单行）
<<<ROW docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>
（整行新版本，单行）
<<<ROW docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>
（整行新版本，单行）
<<<EOF>>>

文件 1 全文：

````
---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c188b552534e11d4a4d4a1ffe4455baf82fe22b45503c0a252082c5ba0053e00"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Work Item AID-2026-099"
        - "Issues #1212, #1208, #1135"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate only; implementation, production durability, multi-replica linearizability and cross-owner acceptance are not claimed."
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
    canonical_status: Candidate
    canonical_scope: "H BMCP idempotency namespace, request deduplication, durable receipt, linearization and replay boundary"
    canonical_scope_id: "protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

# H Idempotency Namespace and Replay Boundary Contract

- Contract ID: H-IDEMPOTENCY-REPLAY-001; version 0.1.0.
- Status: **Draft / Candidate / Informative**; not approved, not normative, not a wire/schema freeze.
- Work item: AID-2026-099 (PROVISIONAL).
- H owns BMCP request identity, transport attempts, protocol receipts and replay disclosure. H does not own C provider outcome truth, G Applied, D ForgetFence, I authorization policy or Storage physical atomicity.

## 1. Reading rules and vocabulary

This is a candidate proposal, not evidence of implementation. MUST/MUST NOT below are proposed contract requirements, not currently approved normative rules. DOCUMENTED_ONLY checkpoints test whether this text defines a rule. EVIDENCE_REQUIRED checkpoints require exact-version implementation, storage, conformance or Owner evidence; prose alone cannot pass.

- **Logical operation:** one semantic intent, stable across transport retries.
- **Idempotency key:** caller-generated stable token naming that operation within an explicit authority/scope/operation namespace.
- **Attempt ID:** one concrete ingress/transport execution. Every retry is a new attempt.
- **Receipt:** immutable evidence of admission or a terminal result; not proof of C provider success or G Applied.
- **Duplicate:** request disposition, not a durable lifecycle state.

## 2. Authority boundaries and exact source pins

| Concern | Authority | H boundary |
|---|---|---|
| BMCP envelope, request/key binding, transport Attempt, protocol receipt and replay response | H | This candidate defines the proposed H-side boundary |
| Provider handoff outcome and immutable CSubmitOutcome | C | H resolves/authenticates the exact C record; never rewrites C Outcome or SideEffectStatus |
| Applied decision and AppliedAttestation / DeliveryAttempt join | G | H receipt/ACK is never Applied; G alone owns Applied |
| ForgetOperation, Fence generation, target lineage and suppression | D | H rechecks D currentness before replay disclosure; cannot create, advance or clear Fence |
| Current authorization, PermissionEpoch, issuer/key status and replay authorization | I | H calls I-owned current authorization; historical signature is insufficient |
| Business mutation, idempotency atomicity, commit/recovery and physical storage | Storage | H consumes Storage evidence; it does not define backend schema or transaction protocol |

Read from main at **d5107f68a7f1b61f5f2f7352fadf828aae06cf1c**:
- 07-agent-integration/applied-evidence-contract.md — Blob **273efdd1b02bd9302fc968f07c6d094da2582a6e**. H receipt/ACK is not Applied; retry keeps logical Delivery ID and uses a distinct Attempt ID; G projects Applied only from verified immutable C/H evidence.
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md — Blob **833815e37ac8d7505d93a0a115421dafe3eb08ad**. G owns the unique durable per-request Applied decision; H evidence is only one predicate; applicable JF-10 requires Storage same-GID terminal resolution and atomic VisibilityPointer/PublicationReceipt or non-publication proof.
- 01-system-architecture/forget-fence-and-completion-contract.md — Blob **760a1d48011f2a66c23abcf825a3d067e79b8821**. D owns ForgetOperation/Fence and canonical suppression; I owns authorization, retention and global completion; H owns wire, Adapter local state, reconnect and trustworthy application/clear acknowledgement.
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **d83cde77e98db2e74cf6827d874b0babb4157304**. Its namespace is D's ProducerWork Registration Ledger namespace, not H idempotency; do not alias or reuse it.
- 02-domain-model/phase-1-storage-trait-contract.md — Blob **22ca7cd3777e0132e25f084084610f1e90b60d21**. Candidate Storage seam: immutable version, current-version CAS, idempotency record and canonical commit sequence form one recoverable boundary; same key/same digest may return original receipt; same key/different digest is IdempotencyConflict. Shape tests do not prove backend atomicity/durability.
- H Phase 3.8.25 — Blob **afa294bc42a8488e4569e6a8bdf5437c7a90e247**; H Phase 3.8.26 — Blob **7b73491c765091728af6f5306b9efd502cf7f30a**. They require independent current I authorization and D Fence checks before replay disclosure, and exact CSubmitOutcome record/sequence/payload-digest/final-boundary joins. Resolver/verifier seams remain unverified.

**Storage / AID-2026-098 dependency:** AID-2026-098 has since been merged into main via PR #1283 (merge commit cdba0b7360b81ba2693c57f0d89ad2e28832272c); see AID-2026-098. The Storage contract is available at 10-storage-consistency/storage-physical-consistency-contract.md, docs/en/10-storage-consistency/storage-physical-consistency-contract.md, and docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md. Its 18 checkpoints comprise 10 DOCUMENTED_ONLY and 8 EVIDENCE_REQUIRED; this is candidate documentation, not implementation or conformance evidence. This is a correction of an outdated baseline-availability statement only: it changes no normative conclusion in AID-2026-099, and HIR-06's reference to AID-2026-098 remains valid. This proposal reserves Storage atomicity and persistence details to AID-2026-098 and does not invent or duplicate them. Before cross-owner freeze, pin its exact path/version/blob and verify H/Storage mapping. The Storage Trait above is only a candidate seam, not a substitute. <!-- corrected_by: AID-2026-108 -->

## 3. Idempotency namespace and key ownership

### 3.1 Proposed lookup identity

The complete tuple is the lookup identity, never the raw key alone:

**HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)**

- protocol_domain: fixed H/BMCP domain discriminator and contract family.
- authority_ref: authority owning this operation namespace.
- tenant_or_scope_ref: already-resolved tenant/canonical scope identity, not a display string.
- operation_kind: separates semantically distinct commands.
- key_profile: agreed opaque-key encoding/version.
- idempotency_key: opaque caller-generated value.

**Default scope is per authority + tenant/scope + operation kind**, not per-agent, per-session or per-attempt. Agent and Session are bound request attributes and authorization inputs, not default dedupe dimensions. An explicitly agent-owned operation may add a stable agent_authority_ref only through a separately reviewed profile. Session rotation/reconnect must not create a new logical operation. Attempt ID is never part of the idempotency key.

### 3.2 Generation and collision isolation

1. The initiating Producer/Client generates one opaque key before first send and retains it across retry/reconnect.
2. H MUST NOT mint a new key merely because of timeout, lost ACK or reconnect.
3. Each transport execution receives a fresh H Attempt ID.
4. The key profile must provide collision-resistant uniqueness appropriate to deployment. Entropy/encoding details remain OPEN pending H/I security review; no UUID/hash/cryptographic algorithm is selected here.
5. Namespace components must use an unambiguous, versioned, length-delimited canonical tuple encoding. Ambiguous delimiter concatenation is prohibited.
6. The same raw key in another authority, tenant/scope or operation kind is a different identity. Same full tuple with a different request digest is Conflict, not a second operation.
7. A key must not be derived solely from mutable Session ID, Agent display name, timestamp, payload digest or Attempt ID.

### 3.3 Request digest binding

The first accepted request binds the full namespace tuple to one immutable request digest and exact final request boundary. Digest algorithm, canonical serialization, volatile transport-field treatment and profile negotiation remain owned by the applicable C/H contract and must be pinned consistently; this proposal does not define a competing digest profile. A retry must reproduce the same semantic digest. Changed semantic payload requires a new logical operation and new key.

## 4. Deduplication window and persistence

- Deduplication begins when the authoritative H replay ledger durably reserves the full tuple and binds its request digest; not in an in-memory cache.
- The record and replay-protection tombstone remain available for at least the maximum retry/recovery/replay horizon declared by the owning policy. No fixed duration is invented here. If no finite safe horizon is defined, the identity cannot silently expire while replay could still cause an effect.
- Expiry of response body/telemetry does not permit key reuse. A compact tombstone must reject conflicting reuse for the required horizon.
- H protocol receipt/replay metadata resides in the H-owned durable ledger. Business mutation, immutable domain version, CAS, idempotency record and canonical commit sequence are Storage-owned and must follow AID-2026-098.
- H admission receipt does not prove Storage business commit. Storage prepared receipt alone is not G Applied.
- If H and Storage ledgers cannot be atomically updated under the applicable Storage/COC contract, the operation stays Pending/Unknown until reconciliation proves its terminal result.

## 5. Linearization points

There are two distinct points:

1. **H admission linearization:** the authoritative H replay ledger commits a unique reservation for the full tuple, request digest, logical operation reference and first Attempt ID, with a durable admission receipt. Concurrent contenders must serialize to one winner. Before this point the request is not durably accepted; after it, retries resolve to the same logical operation.
2. **Domain-effect linearization:** the Storage AID-2026-098 commit point for the business mutation and its idempotency receipt/canonical commit sequence as one recoverable boundary. H does not define that transaction and H admission does not imply it occurred.

C final request boundary, CSubmitOutcome and G Applied linearization remain independently governed by C and G. H linearization does not imply provider handoff, Adapter application or G Applied.

## 6. Durable receipt and immutability

Candidate minimum receipt fields (vocabulary only; not a frozen schema):

~~~yaml
receipt_schema: h-idempotency-receipt/0.1
receipt_id: <stable opaque ID>
protocol_domain: <H/BMCP domain>
namespace:
  authority_ref: <authority>
  tenant_or_scope_ref: <resolved scope>
  operation_kind: <operation>
  key_profile: <profile version>
  idempotency_key: <opaque key>
logical_operation_id: <stable logical operation ID>
request_digest: {profile: <pinned profile>, value: <digest>}
final_request_boundary_ref: <immutable boundary ref>
first_attempt_id: <H attempt ID>
observed_attempt_id: <current/retry attempt ID>
receipt_state: <PENDING | SUCCEEDED | FAILED>
disposition: <NEW | DUPLICATE | CONFLICT>
admitted_at: <UTC timestamp>
terminal_at: <UTC timestamp or null>
domain_commit_ref: <Storage-owned ref or null>
c_outcome_ref: <C-owned immutable ref or null>
applied_attestation_ref: <evidence ref consumed by G or null>
issuer: {authority_ref: <H authority>, key_ref: <verification key ref>}
integrity: {profile: <pinned profile>, digest: <receipt digest>, proof_ref: <signature or immutable proof>}
~~~

The receipt also binds authenticated caller/principal and I authorization-decision reference, without treating either as current replay authorization. Sensitive payload plaintext is not copied into the receipt.

- receipt_id, namespace tuple, logical operation ID, request digest, final boundary and first Attempt ID are immutable after admission.
- Retry creates a new Attempt ID and append-only observation; it never overwrites the receipt or earlier attempt evidence.
- State changes are append-only transition/evidence records. A mutable latest-status projection may be cached but is not the audit source.
- A terminal receipt cannot be rewritten from SUCCEEDED to FAILED or vice versa. Correction uses a new linked record with issuer/reason; original remains.
- Receipt digest/signature authenticates exact immutable fields and evidence refs. Cryptographic profile remains OPEN pending H/I registration and acceptance.

## 7. Failure and duplicate semantics

| State/disposition | Meaning | Rule |
|---|---|---|
| Unknown | No authoritative durable reservation/terminal record can be established, or lookup/recovery authority is unavailable. Epistemic state; not proof of no side effect. | Retry same tuple/key/digest with new Attempt ID; query/reconcile authoritative ledger. Never claim success or safe-to-create-new-key. |
| Pending | Durable H reservation exists; no authoritative terminal domain outcome yet. | Same-key/same-digest retry returns Pending/existing receipt; reconcile Storage/C evidence; do not execute another logical operation. |
| Failed | Authoritative durable terminal failure recorded. | Same key returns same terminal failure. A new semantic attempt after terminal failure is a new logical operation with a new key and explicit successor link. |
| Duplicate | Current request matches existing tuple/key/digest. Response disposition, not stored lifecycle state. | Return existing receipt/state; no repeated side effect. Recheck I authorization and D Fence before protected disclosure. |
| Conflict | Same full tuple/key, different request digest. | Reject IdempotencyConflict; do not mutate old receipt or create another operation. |

Timeout, connection loss, crash, missing ACK, unavailable ledger, unverifiable signature or incomplete recovery are Unknown/Pending, not Failed. Failed requires authoritative terminal failure evidence. A validation/authorization rejection before H admission is non-accepted and must not be misreported as durable operation failure.

## 8. Replay and crash recovery

1. Retry of the same logical operation reuses full tuple, key, logical operation ID and request digest.
2. Every transport execution gets a fresh Attempt ID. Attempt evidence is append-only under logical operation + Attempt ID.
3. Recovery resolves existing H receipt, then Storage AID-2026-098 transaction/receipt. Absence in a stale replica or timeout does not prove “not committed”.
4. If Storage reports committed, H may return the immutable result reference only after current replay authorization and Fence checks. Durable terminal abort/failure is returned as terminal. Unresolved Storage means Pending/Unknown and reconciliation, not repeated business side effect.
5. Crash after H reservation but before domain commit leaves Pending reservation for reconciliation. Crash after domain commit but before H terminal projection requires reading Storage commit receipt and appending H terminal observation; never repeat the mutation.
6. New logical operation, changed semantic payload or explicit successor after terminal result uses a new key and logical operation ID. It may link to predecessor but never reuse receipt identity.

### 8.1 C/G Applied join

- H receipt/delivery ACK proves H protocol/transport facts only.
- H evidence joins exact immutable CSubmitOutcome by record ref, sequence, payload digest and final request boundary; if C supplies ActualInferenceRequestId it must equal H inference request ID.
- C alone owns Outcome and SideEffectStatus. H cannot infer provider success from transport ACK or rewrite C outcome.
- G alone owns durable Applied. G consumes authenticated H evidence, C outcome, COC/Storage same-GID terminal proof, I authorization, D Fence lineage and G predicates.
- Under AID-2026-091 AP-02/AP-09, logical Delivery ID stays stable across retries while each retry uses a distinct DeliveryAttempt ID. H Attempt ID must map explicitly to that identity. Retry receipt never overwrites prior AppliedAttestation. Lost ACK remains Unknown/Pending, never Applied.

## 9. Fence and replay disclosure

A historically valid receipt is not perpetual permission to disclose its result. Before returning an existing result or protected receipt fields, H independently rechecks:
- I current authorization, PermissionEpoch, issuer/key status, principal/delegation, audience and scope;
- D current ForgetOperation/Fence/lineage applicability and currentness.

Both checks fail closed: either False/denied means no protected disclosure; either Unknown/unavailable/exception means no disclosure and a non-disclosing Unknown/authorization-pending response; only both current and valid permit the allowed receipt/result reference. D owns Fence generation/lineage/suppression. I owns authorization/revocation and global Forget policy. H cannot clear Fence or treat replay as permission to re-materialize forgotten content. Historical receipt remains immutable even when current-use/disclosure eligibility is revoked.

## 10. Non-goals and unresolved decisions

This proposal does not define Storage schema, database transaction, WAL/fsync profile, COC same-GID protocol, VisibilityPointer or PublicationReceipt; these belong to Storage/AID-2026-098. It does not define CSubmitOutcome or G Applied semantics, D namespace canonicalization/Fence generation, I policy, crypto/key/hash/canonical-JSON/entropy profiles, or a fixed dedupe TTL. It does not claim production multi-replica linearizability, durable replay, crash recovery or runtime conformance.

Open decisions: H/I acceptance of key/receipt profiles; exact AID-2026-098 Storage pin and retention mapping; H Attempt ID ↔ C/G DeliveryAttempt mapping; C/G/H acceptance of digest/final-boundary join; D/I replay callback evidence; Owner acceptance of H admission linearization.

## 11. Reviewer checkpoints

PASS/FAIL must be recorded against exact document version and evidence. DOCUMENTED_ONLY may pass by text inspection. EVIDENCE_REQUIRED cannot pass from prose or a local shape test.

| ID | PASS iff | FAIL iff | Evidence |
|---|---|---|---|
| HIR-01 | Full tuple has protocol domain, authority, resolved scope, operation kind, key profile and opaque key | Raw key alone or ambiguous tuple | DOCUMENTED_ONLY |
| HIR-02 | Producer creates one key per logical operation and retains it across retries | Key rotates on timeout/reconnect | DOCUMENTED_ONLY |
| HIR-03 | Agent/session are bound attributes, not default dedupe dimensions; Attempt is separate | Session/Agent/Attempt splits one logical operation | DOCUMENTED_ONLY |
| HIR-04 | Namespace encoding is unambiguous and cross-domain isolated | Ambiguous concatenation/cross-scope alias | DOCUMENTED_ONLY |
| HIR-05 | Dedup starts at durable H reservation; tombstone exceeds replay horizon | Memory-only or early expiry allows duplicate effect | EVIDENCE_REQUIRED |
| HIR-06 | Storage mutation, version/CAS, idempotency receipt and commit sequence follow AID-2026-098 | H invents Storage atomicity or partial write is treated committed | EVIDENCE_REQUIRED |
| HIR-07 | H admission LP is durable unique reservation; domain-effect LP is Storage-owned | Admission conflated with business commit | DOCUMENTED_ONLY |
| HIR-08 | Concurrent same-key contenders produce one logical operation and durable receipt | Two winners or no recoverable winner | EVIDENCE_REQUIRED |
| HIR-09 | Receipt binds namespace, digest, logical operation, first/current Attempt, boundary, issuer and proof refs | Identity/provenance missing or mutable | DOCUMENTED_ONLY |
| HIR-10 | Receipt identity immutable; transitions append-only | Retry overwrites receipt/terminal outcome | DOCUMENTED_ONLY |
| HIR-11 | Timeout/crash/unavailable resolver/unverifiable evidence stays Unknown/Pending | Uncertainty inferred as success or terminal failure | DOCUMENTED_ONLY |
| HIR-12 | Pending duplicate returns existing receipt without second logical execution | Pending duplicate starts another side effect | EVIDENCE_REQUIRED |
| HIR-13 | Failed requires durable authoritative terminal failure | Transient/ambiguous error becomes terminal Failed | DOCUMENTED_ONLY |
| HIR-14 | Same key/same digest is Duplicate; different digest is Conflict | Mismatch returns old success or mutates receipt | EVIDENCE_REQUIRED |
| HIR-15 | Same logical retry reuses key/logical ID; every transport retry gets fresh Attempt ID | Attempt reused or ordinary retry gets new key | DOCUMENTED_ONLY |
| HIR-16 | Crash before/after Storage commit reconciles without repeating effect | Recovery loses committed result or repeats mutation | EVIDENCE_REQUIRED |
| HIR-17 | H Attempt maps to distinct C/G DeliveryAttempt; G Applied needs its own full evidence | H ACK/receipt promoted to Applied or overwrites evidence | EVIDENCE_REQUIRED |
| HIR-18 | Replay disclosure rechecks I authorization and D Fence independently, fail-closed | Historical receipt/signature bypasses current I/D | EVIDENCE_REQUIRED |

## 12. Disposition

**DOCUMENTED CANDIDATE ONLY.** The proposal separates H idempotency, C outcome, G Applied, D Fence, I authorization and Storage atomicity. It does not establish cross-owner acceptance, availability of AID-2026-098, or implementation conformance. All EVIDENCE_REQUIRED checkpoints remain OPEN. No runtime, validator, schema, workflow, deployment or Issue state is changed.
````

文件 2 全文：

````
---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c188b552534e11d4a4d4a1ffe4455baf82fe22b45503c0a252082c5ba0053e00"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Work Item AID-2026-099"
        - "Issues #1212, #1208, #1135"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate only; implementation, production durability, multi-replica linearizability and cross-owner acceptance are not claimed."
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
    canonical_scope: "H BMCP idempotency namespace, request deduplication, durable receipt, linearization and replay boundary"
    canonical_scope_id: "bmcp-protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

# H Idempotency Namespace and Replay Boundary Contract

- Contract ID: H-IDEMPOTENCY-REPLAY-001; version 0.1.0.
- Status: **Draft / Candidate / Informative**; not approved, not normative, not a wire/schema freeze.
- Work item: AID-2026-099 (PROVISIONAL).
- H owns BMCP request identity, transport attempts, protocol receipts and replay disclosure. H does not own C provider outcome truth, G Applied, D ForgetFence, I authorization policy or Storage physical atomicity.

## 1. Reading rules and vocabulary

This is a candidate proposal, not evidence of implementation. MUST/MUST NOT below are proposed contract requirements, not currently approved normative rules. DOCUMENTED_ONLY checkpoints test whether this text defines a rule. EVIDENCE_REQUIRED checkpoints require exact-version implementation, storage, conformance or Owner evidence; prose alone cannot pass.

- **Logical operation:** one semantic intent, stable across transport retries.
- **Idempotency key:** caller-generated stable token naming that operation within an explicit authority/scope/operation namespace.
- **Attempt ID:** one concrete ingress/transport execution. Every retry is a new attempt.
- **Receipt:** immutable evidence of admission or a terminal result; not proof of C provider success or G Applied.
- **Duplicate:** request disposition, not a durable lifecycle state.

## 2. Authority boundaries and exact source pins

| Concern | Authority | H boundary |
|---|---|---|
| BMCP envelope, request/key binding, transport Attempt, protocol receipt and replay response | H | This candidate defines the proposed H-side boundary |
| Provider handoff outcome and immutable CSubmitOutcome | C | H resolves/authenticates the exact C record; never rewrites C Outcome or SideEffectStatus |
| Applied decision and AppliedAttestation / DeliveryAttempt join | G | H receipt/ACK is never Applied; G alone owns Applied |
| ForgetOperation, Fence generation, target lineage and suppression | D | H rechecks D currentness before replay disclosure; cannot create, advance or clear Fence |
| Current authorization, PermissionEpoch, issuer/key status and replay authorization | I | H calls I-owned current authorization; historical signature is insufficient |
| Business mutation, idempotency atomicity, commit/recovery and physical storage | Storage | H consumes Storage evidence; it does not define backend schema or transaction protocol |

Read from main at **d5107f68a7f1b61f5f2f7352fadf828aae06cf1c**:
- 07-agent-integration/applied-evidence-contract.md — Blob **273efdd1b02bd9302fc968f07c6d094da2582a6e**. H receipt/ACK is not Applied; retry keeps logical Delivery ID and uses a distinct Attempt ID; G projects Applied only from verified immutable C/H evidence.
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md — Blob **833815e37ac8d7505d93a0a115421dafe3eb08ad**. G owns the unique durable per-request Applied decision; H evidence is only one predicate; applicable JF-10 requires Storage same-GID terminal resolution and atomic VisibilityPointer/PublicationReceipt or non-publication proof.
- 01-system-architecture/forget-fence-and-completion-contract.md — Blob **760a1d48011f2a66c23abcf825a3d067e79b8821**. D owns ForgetOperation/Fence and canonical suppression; I owns authorization, retention and global completion; H owns wire, Adapter local state, reconnect and trustworthy application/clear acknowledgement.
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **d83cde77e98db2e74cf6827d874b0babb4157304**. Its namespace is D's ProducerWork Registration Ledger namespace, not H idempotency; do not alias or reuse it.
- 02-domain-model/phase-1-storage-trait-contract.md — Blob **22ca7cd3777e0132e25f084084610f1e90b60d21**. Candidate Storage seam: immutable version, current-version CAS, idempotency record and canonical commit sequence form one recoverable boundary; same key/same digest may return original receipt; same key/different digest is IdempotencyConflict. Shape tests do not prove backend atomicity/durability.
- H Phase 3.8.25 — Blob **afa294bc42a8488e4569e6a8bdf5437c7a90e247**; H Phase 3.8.26 — Blob **7b73491c765091728af6f5306b9efd502cf7f30a**. They require independent current I authorization and D Fence checks before replay disclosure, and exact CSubmitOutcome record/sequence/payload-digest/final-boundary joins. Resolver/verifier seams remain unverified.

**Storage / AID-2026-098 dependency:** AID-2026-098 has since been merged into main via PR #1283 (merge commit cdba0b7360b81ba2693c57f0d89ad2e28832272c); see AID-2026-098. The Storage contract is available at 10-storage-consistency/storage-physical-consistency-contract.md, docs/en/10-storage-consistency/storage-physical-consistency-contract.md, and docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md. Its 18 checkpoints comprise 10 DOCUMENTED_ONLY and 8 EVIDENCE_REQUIRED; this is candidate documentation, not implementation or conformance evidence. This is a correction of an outdated baseline-availability statement only: it changes no normative conclusion in AID-2026-099, and HIR-06's reference to AID-2026-098 remains valid. This proposal reserves Storage atomicity and persistence details to AID-2026-098 and does not invent or duplicate them. Before cross-owner freeze, pin its exact path/version/blob and verify H/Storage mapping. The Storage Trait above is only a candidate seam, not a substitute. <!-- corrected_by: AID-2026-108 -->

## 3. Idempotency namespace and key ownership

### 3.1 Proposed lookup identity

The complete tuple is the lookup identity, never the raw key alone:

**HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)**

- protocol_domain: fixed H/BMCP domain discriminator and contract family.
- authority_ref: authority owning this operation namespace.
- tenant_or_scope_ref: already-resolved tenant/canonical scope identity, not a display string.
- operation_kind: separates semantically distinct commands.
- key_profile: agreed opaque-key encoding/version.
- idempotency_key: opaque caller-generated value.

**Default scope is per authority + tenant/scope + operation kind**, not per-agent, per-session or per-attempt. Agent and Session are bound request attributes and authorization inputs, not default dedupe dimensions. An explicitly agent-owned operation may add a stable agent_authority_ref only through a separately reviewed profile. Session rotation/reconnect must not create a new logical operation. Attempt ID is never part of the idempotency key.

### 3.2 Generation and collision isolation

1. The initiating Producer/Client generates one opaque key before first send and retains it across retry/reconnect.
2. H MUST NOT mint a new key merely because of timeout, lost ACK or reconnect.
3. Each transport execution receives a fresh H Attempt ID.
4. The key profile must provide collision-resistant uniqueness appropriate to deployment. Entropy/encoding details remain OPEN pending H/I security review; no UUID/hash/cryptographic algorithm is selected here.
5. Namespace components must use an unambiguous, versioned, length-delimited canonical tuple encoding. Ambiguous delimiter concatenation is prohibited.
6. The same raw key in another authority, tenant/scope or operation kind is a different identity. Same full tuple with a different request digest is Conflict, not a second operation.
7. A key must not be derived solely from mutable Session ID, Agent display name, timestamp, payload digest or Attempt ID.

### 3.3 Request digest binding

The first accepted request binds the full namespace tuple to one immutable request digest and exact final request boundary. Digest algorithm, canonical serialization, volatile transport-field treatment and profile negotiation remain owned by the applicable C/H contract and must be pinned consistently; this proposal does not define a competing digest profile. A retry must reproduce the same semantic digest. Changed semantic payload requires a new logical operation and new key.

## 4. Deduplication window and persistence

- Deduplication begins when the authoritative H replay ledger durably reserves the full tuple and binds its request digest; not in an in-memory cache.
- The record and replay-protection tombstone remain available for at least the maximum retry/recovery/replay horizon declared by the owning policy. No fixed duration is invented here. If no finite safe horizon is defined, the identity cannot silently expire while replay could still cause an effect.
- Expiry of response body/telemetry does not permit key reuse. A compact tombstone must reject conflicting reuse for the required horizon.
- H protocol receipt/replay metadata resides in the H-owned durable ledger. Business mutation, immutable domain version, CAS, idempotency record and canonical commit sequence are Storage-owned and must follow AID-2026-098.
- H admission receipt does not prove Storage business commit. Storage prepared receipt alone is not G Applied.
- If H and Storage ledgers cannot be atomically updated under the applicable Storage/COC contract, the operation stays Pending/Unknown until reconciliation proves its terminal result.

## 5. Linearization points

There are two distinct points:

1. **H admission linearization:** the authoritative H replay ledger commits a unique reservation for the full tuple, request digest, logical operation reference and first Attempt ID, with a durable admission receipt. Concurrent contenders must serialize to one winner. Before this point the request is not durably accepted; after it, retries resolve to the same logical operation.
2. **Domain-effect linearization:** the Storage AID-2026-098 commit point for the business mutation and its idempotency receipt/canonical commit sequence as one recoverable boundary. H does not define that transaction and H admission does not imply it occurred.

C final request boundary, CSubmitOutcome and G Applied linearization remain independently governed by C and G. H linearization does not imply provider handoff, Adapter application or G Applied.

## 6. Durable receipt and immutability

Candidate minimum receipt fields (vocabulary only; not a frozen schema):

~~~yaml
receipt_schema: h-idempotency-receipt/0.1
receipt_id: <stable opaque ID>
protocol_domain: <H/BMCP domain>
namespace:
  authority_ref: <authority>
  tenant_or_scope_ref: <resolved scope>
  operation_kind: <operation>
  key_profile: <profile version>
  idempotency_key: <opaque key>
logical_operation_id: <stable logical operation ID>
request_digest: {profile: <pinned profile>, value: <digest>}
final_request_boundary_ref: <immutable boundary ref>
first_attempt_id: <H attempt ID>
observed_attempt_id: <current/retry attempt ID>
receipt_state: <PENDING | SUCCEEDED | FAILED>
disposition: <NEW | DUPLICATE | CONFLICT>
admitted_at: <UTC timestamp>
terminal_at: <UTC timestamp or null>
domain_commit_ref: <Storage-owned ref or null>
c_outcome_ref: <C-owned immutable ref or null>
applied_attestation_ref: <evidence ref consumed by G or null>
issuer: {authority_ref: <H authority>, key_ref: <verification key ref>}
integrity: {profile: <pinned profile>, digest: <receipt digest>, proof_ref: <signature or immutable proof>}
~~~

The receipt also binds authenticated caller/principal and I authorization-decision reference, without treating either as current replay authorization. Sensitive payload plaintext is not copied into the receipt.

- receipt_id, namespace tuple, logical operation ID, request digest, final boundary and first Attempt ID are immutable after admission.
- Retry creates a new Attempt ID and append-only observation; it never overwrites the receipt or earlier attempt evidence.
- State changes are append-only transition/evidence records. A mutable latest-status projection may be cached but is not the audit source.
- A terminal receipt cannot be rewritten from SUCCEEDED to FAILED or vice versa. Correction uses a new linked record with issuer/reason; original remains.
- Receipt digest/signature authenticates exact immutable fields and evidence refs. Cryptographic profile remains OPEN pending H/I registration and acceptance.

## 7. Failure and duplicate semantics

| State/disposition | Meaning | Rule |
|---|---|---|
| Unknown | No authoritative durable reservation/terminal record can be established, or lookup/recovery authority is unavailable. Epistemic state; not proof of no side effect. | Retry same tuple/key/digest with new Attempt ID; query/reconcile authoritative ledger. Never claim success or safe-to-create-new-key. |
| Pending | Durable H reservation exists; no authoritative terminal domain outcome yet. | Same-key/same-digest retry returns Pending/existing receipt; reconcile Storage/C evidence; do not execute another logical operation. |
| Failed | Authoritative durable terminal failure recorded. | Same key returns same terminal failure. A new semantic attempt after terminal failure is a new logical operation with a new key and explicit successor link. |
| Duplicate | Current request matches existing tuple/key/digest. Response disposition, not stored lifecycle state. | Return existing receipt/state; no repeated side effect. Recheck I authorization and D Fence before protected disclosure. |
| Conflict | Same full tuple/key, different request digest. | Reject IdempotencyConflict; do not mutate old receipt or create another operation. |

Timeout, connection loss, crash, missing ACK, unavailable ledger, unverifiable signature or incomplete recovery are Unknown/Pending, not Failed. Failed requires authoritative terminal failure evidence. A validation/authorization rejection before H admission is non-accepted and must not be misreported as durable operation failure.

## 8. Replay and crash recovery

1. Retry of the same logical operation reuses full tuple, key, logical operation ID and request digest.
2. Every transport execution gets a fresh Attempt ID. Attempt evidence is append-only under logical operation + Attempt ID.
3. Recovery resolves existing H receipt, then Storage AID-2026-098 transaction/receipt. Absence in a stale replica or timeout does not prove “not committed”.
4. If Storage reports committed, H may return the immutable result reference only after current replay authorization and Fence checks. Durable terminal abort/failure is returned as terminal. Unresolved Storage means Pending/Unknown and reconciliation, not repeated business side effect.
5. Crash after H reservation but before domain commit leaves Pending reservation for reconciliation. Crash after domain commit but before H terminal projection requires reading Storage commit receipt and appending H terminal observation; never repeat the mutation.
6. New logical operation, changed semantic payload or explicit successor after terminal result uses a new key and logical operation ID. It may link to predecessor but never reuse receipt identity.

### 8.1 C/G Applied join

- H receipt/delivery ACK proves H protocol/transport facts only.
- H evidence joins exact immutable CSubmitOutcome by record ref, sequence, payload digest and final request boundary; if C supplies ActualInferenceRequestId it must equal H inference request ID.
- C alone owns Outcome and SideEffectStatus. H cannot infer provider success from transport ACK or rewrite C outcome.
- G alone owns durable Applied. G consumes authenticated H evidence, C outcome, COC/Storage same-GID terminal proof, I authorization, D Fence lineage and G predicates.
- Under AID-2026-091 AP-02/AP-09, logical Delivery ID stays stable across retries while each retry uses a distinct DeliveryAttempt ID. H Attempt ID must map explicitly to that identity. Retry receipt never overwrites prior AppliedAttestation. Lost ACK remains Unknown/Pending, never Applied.

## 9. Fence and replay disclosure

A historically valid receipt is not perpetual permission to disclose its result. Before returning an existing result or protected receipt fields, H independently rechecks:
- I current authorization, PermissionEpoch, issuer/key status, principal/delegation, audience and scope;
- D current ForgetOperation/Fence/lineage applicability and currentness.

Both checks fail closed: either False/denied means no protected disclosure; either Unknown/unavailable/exception means no disclosure and a non-disclosing Unknown/authorization-pending response; only both current and valid permit the allowed receipt/result reference. D owns Fence generation/lineage/suppression. I owns authorization/revocation and global Forget policy. H cannot clear Fence or treat replay as permission to re-materialize forgotten content. Historical receipt remains immutable even when current-use/disclosure eligibility is revoked.

## 10. Non-goals and unresolved decisions

This proposal does not define Storage schema, database transaction, WAL/fsync profile, COC same-GID protocol, VisibilityPointer or PublicationReceipt; these belong to Storage/AID-2026-098. It does not define CSubmitOutcome or G Applied semantics, D namespace canonicalization/Fence generation, I policy, crypto/key/hash/canonical-JSON/entropy profiles, or a fixed dedupe TTL. It does not claim production multi-replica linearizability, durable replay, crash recovery or runtime conformance.

Open decisions: H/I acceptance of key/receipt profiles; exact AID-2026-098 Storage pin and retention mapping; H Attempt ID ↔ C/G DeliveryAttempt mapping; C/G/H acceptance of digest/final-boundary join; D/I replay callback evidence; Owner acceptance of H admission linearization.

## 11. Reviewer checkpoints

PASS/FAIL must be recorded against exact document version and evidence. DOCUMENTED_ONLY may pass by text inspection. EVIDENCE_REQUIRED cannot pass from prose or a local shape test.

| ID | PASS iff | FAIL iff | Evidence |
|---|---|---|---|
| HIR-01 | Full tuple has protocol domain, authority, resolved scope, operation kind, key profile and opaque key | Raw key alone or ambiguous tuple | DOCUMENTED_ONLY |
| HIR-02 | Producer creates one key per logical operation and retains it across retries | Key rotates on timeout/reconnect | DOCUMENTED_ONLY |
| HIR-03 | Agent/session are bound attributes, not default dedupe dimensions; Attempt is separate | Session/Agent/Attempt splits one logical operation | DOCUMENTED_ONLY |
| HIR-04 | Namespace encoding is unambiguous and cross-domain isolated | Ambiguous concatenation/cross-scope alias | DOCUMENTED_ONLY |
| HIR-05 | Dedup starts at durable H reservation; tombstone exceeds replay horizon | Memory-only or early expiry allows duplicate effect | EVIDENCE_REQUIRED |
| HIR-06 | Storage mutation, version/CAS, idempotency receipt and commit sequence follow AID-2026-098 | H invents Storage atomicity or partial write is treated committed | EVIDENCE_REQUIRED |
| HIR-07 | H admission LP is durable unique reservation; domain-effect LP is Storage-owned | Admission conflated with business commit | DOCUMENTED_ONLY |
| HIR-08 | Concurrent same-key contenders produce one logical operation and durable receipt | Two winners or no recoverable winner | EVIDENCE_REQUIRED |
| HIR-09 | Receipt binds namespace, digest, logical operation, first/current Attempt, boundary, issuer and proof refs | Identity/provenance missing or mutable | DOCUMENTED_ONLY |
| HIR-10 | Receipt identity immutable; transitions append-only | Retry overwrites receipt/terminal outcome | DOCUMENTED_ONLY |
| HIR-11 | Timeout/crash/unavailable resolver/unverifiable evidence stays Unknown/Pending | Uncertainty inferred as success or terminal failure | DOCUMENTED_ONLY |
| HIR-12 | Pending duplicate returns existing receipt without second logical execution | Pending duplicate starts another side effect | EVIDENCE_REQUIRED |
| HIR-13 | Failed requires durable authoritative terminal failure | Transient/ambiguous error becomes terminal Failed | DOCUMENTED_ONLY |
| HIR-14 | Same key/same digest is Duplicate; different digest is Conflict | Mismatch returns old success or mutates receipt | EVIDENCE_REQUIRED |
| HIR-15 | Same logical retry reuses key/logical ID; every transport retry gets fresh Attempt ID | Attempt reused or ordinary retry gets new key | DOCUMENTED_ONLY |
| HIR-16 | Crash before/after Storage commit reconciles without repeating effect | Recovery loses committed result or repeats mutation | EVIDENCE_REQUIRED |
| HIR-17 | H Attempt maps to distinct C/G DeliveryAttempt; G Applied needs its own full evidence | H ACK/receipt promoted to Applied or overwrites evidence | EVIDENCE_REQUIRED |
| HIR-18 | Replay disclosure rechecks I authorization and D Fence independently, fail-closed | Historical receipt/signature bypasses current I/D | EVIDENCE_REQUIRED |

## 12. Disposition

**DOCUMENTED CANDIDATE ONLY.** The proposal separates H idempotency, C outcome, G Applied, D Fence, I authorization and Storage atomicity. It does not establish cross-owner acceptance, availability of AID-2026-098, or implementation conformance. All EVIDENCE_REQUIRED checkpoints remain OPEN. No runtime, validator, schema, workflow, deployment or Issue state is changed.
````

文件 3 全文：

````
---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "8f04269f76ce9465bf50bb0cb7871e4b224c268935bf167732c06c6b5f9ca488"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Work Item AID-2026-099"
        - "Issues #1212, #1208, #1135"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选合同；不声称实现、生产持久性、多副本线性化或跨 Owner 接受。"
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
    canonical_scope: "H BMCP 幂等命名空间、请求去重、持久回执、线性化与重放边界"
    canonical_scope_id: "bmcp-protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    en: "docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

# H 幂等命名空间与重放边界合同

- 合同 ID：H-IDEMPOTENCY-REPLAY-001；版本 0.1.0。
- 状态：**Draft / Candidate / Informative**；未批准、非规范性、非线缆/Schema 冻结。
- 工作项：AID-2026-099（PROVISIONAL）。
- H 拥有 BMCP 请求身份、传输 Attempt、协议回执与重放披露。H 不拥有 C Provider Outcome 真值、G Applied、D ForgetFence、I 授权策略或 Storage 物理原子性。

## 1. 阅读规则与术语

本文是候选提案，不是实现证据。MUST/MUST NOT 是拟议合同要求，不代表当前已批准规范。DOCUMENTED_ONLY 检查文本是否定义规则；EVIDENCE_REQUIRED 必须提供精确版本实现、存储、符合性或 Owner 证据，不能仅凭文字通过。

- **逻辑操作：** 一次语义意图，在传输重试中保持稳定。
- **幂等键：** 调用方生成的稳定 Token，在显式 authority/scope/operation 命名空间内标识该逻辑操作。
- **Attempt ID：** 一次具体入口/传输执行。每次重试均为新 Attempt。
- **回执：** 对准入或终态结果的不可变证据；不证明 C Provider 成功或 G Applied。
- **Duplicate：** 请求处置分类，不是持久生命周期状态。

## 2. 权限边界与精确源 pin

| 事项 | 权限归属 | H 边界 |
|---|---|---|
| BMCP 封套、请求/Key 绑定、传输 Attempt、协议回执和重放响应 | H | 本候选定义拟议 H 侧边界 |
| Provider handoff outcome 与不可变 CSubmitOutcome | C | H 解析/认证精确 C 记录；不得改写 C Outcome 或 SideEffectStatus |
| Applied 决策及 AppliedAttestation / DeliveryAttempt 关联 | G | H receipt/ACK 不等于 Applied；仅 G 拥有 Applied |
| ForgetOperation、Fence generation、目标 lineage 与 suppression | D | 重放披露前复核 D 当前性；H 不创建、推进或清除 Fence |
| 当前授权、PermissionEpoch、issuer/key 状态和重放授权 | I | H 调用 I 所有的当前授权；历史签名不足以授权 |
| 业务变更、幂等原子性、提交/恢复和物理存储 | Storage | H 消费 Storage 证据，不定义后端 Schema 或事务协议 |

从 main 基线 **d5107f68a7f1b61f5f2f7352fadf828aae06cf1c** 读取：
- 07-agent-integration/applied-evidence-contract.md — Blob **273efdd1b02bd9302fc968f07c6d094da2582a6e**：H receipt/ACK 不等于 Applied；重试保持逻辑 Delivery ID 并使用不同 Attempt ID；G 仅从已验证的不可变 C/H 证据投影 Applied。
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md — Blob **833815e37ac8d7505d93a0a115421dafe3eb08ad**：G 拥有唯一持久的每请求 Applied 决策；H 证据只是多个谓词之一；适用 JF-10 时要求 Storage same-GID 终态解析及原子 VisibilityPointer/PublicationReceipt 或 non-publication 证明。
- 01-system-architecture/forget-fence-and-completion-contract.md — Blob **760a1d48011f2a66c23abcf825a3d067e79b8821**：D 拥有 ForgetOperation/Fence 和 canonical suppression；I 拥有授权、保留策略和全局完成；H 拥有 wire、Adapter 本地状态、重连及可信应用/清除确认。
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **d83cde77e98db2e74cf6827d874b0babb4157304**：其 namespace 是 D 的 ProducerWork Registration Ledger namespace，不是 H 幂等命名空间；不得别名或复用。
- 02-domain-model/phase-1-storage-trait-contract.md — Blob **22ca7cd3777e0132e25f084084610f1e90b60d21**：候选 Storage seam 规定 immutable version、current-version CAS、idempotency record 和 canonical commit sequence 属于同一可恢复边界；同 key/同 digest 可返回原回执；同 key/不同 digest 是 IdempotencyConflict。形状测试不证明后端原子性/持久性。
- H Phase 3.8.25 — Blob **afa294bc42a8488e4569e6a8bdf5437c7a90e247**；H Phase 3.8.26 — Blob **7b73491c765091728af6f5306b9efd502cf7f30a**：重放披露前独立检查 I 当前授权和 D Fence，并精确关联 CSubmitOutcome record/sequence/payload-digest/final-boundary；resolver/verifier seam 尚未验证。

**Storage / AID-2026-098 依赖：** AID-2026-098 已随 PR #1283 合并进 main（merge commit cdba0b7360b81ba2693c57f0d89ad2e28832272c）；见 AID-2026-098。Storage 合同现有三份文件：10-storage-consistency/storage-physical-consistency-contract.md、docs/en/10-storage-consistency/storage-physical-consistency-contract.md、docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md。其 18 个检查点由 10 个 DOCUMENTED_ONLY 和 8 个 EVIDENCE_REQUIRED 组成；这是候选文档，不是实现或符合性证据。这只是纠正已过期的基线可得性表述，不改变 AID-2026-099 的任何规范结论；HIR-06 对 AID-2026-098 的引用仍然成立。本提案将 Storage 原子性与持久化细节留给 AID-2026-098，不臆造或重复定义。跨 Owner 冻结前，仍须 pin 其精确路径/版本/blob 并核验 H/Storage 映射。上述 Storage Trait 只是候选 seam，不能替代 AID-2026-098。<!-- corrected_by: AID-2026-108 -->

## 3. 幂等命名空间与 Key 所有权

### 3.1 拟议查找身份

查找身份是完整元组，不是裸 Key：

**HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)**

- protocol_domain：固定 H/BMCP 域标识和合同族。
- authority_ref：拥有此操作命名空间的 Authority。
- tenant_or_scope_ref：已解析的 tenant/canonical scope 身份，不是展示字符串。
- operation_kind：区分语义不同的命令。
- key_profile：约定的 opaque-key 编码/版本。
- idempotency_key：调用方生成的不透明值。

**默认作用域为 per authority + tenant/scope + operation kind**，不是 per-agent、per-session 或 per-attempt。Agent 和 Session 是绑定请求属性及授权输入，不是默认去重维度。明确归属 Agent 的操作，只有经单独审查的 profile 才能加入稳定的 agent_authority_ref。Session 轮换/重连不得创建新逻辑操作。Attempt ID 永不属于幂等 Key。

### 3.2 生成与碰撞隔离

1. 发起操作的 Producer/Client 在首次发送前生成一个 opaque key，并在重试/重连中保留。
2. 不得仅因 timeout、ACK 丢失或 reconnect 由 H 生成新 Key。
3. 每次传输执行分配新的 H Attempt ID。
4. Key profile 必须提供适合部署环境的抗碰撞唯一性。Entropy/encoding 细节等待 H/I 安全审查；本文不选择 UUID/hash/密码算法。
5. Namespace 组件在比较/索引前使用无歧义、带版本、长度分隔的规范元组编码。禁止有歧义的分隔符拼接。
6. 不同 authority、tenant/scope 或 operation kind 下相同裸 Key 是不同身份。同一完整元组但 request digest 不同则是 Conflict，不是第二个操作。
7. Key 不得仅由可变 Session ID、Agent 展示名、时间戳、payload digest 或 Attempt ID 派生。

### 3.3 Request digest 绑定

首次接受将完整 namespace 元组绑定到一个不可变 request digest 和精确 final request boundary。Digest 算法、规范序列化、volatile transport 字段处理和 profile 协商由适用 C/H 合同拥有，必须一致 pin；本文不创建竞争的 digest profile。重试必须复现相同语义 digest。语义 payload 变化必须创建新逻辑操作和新 Key。

## 4. 去重窗口与持久化

- 去重从权威 H replay ledger 持久保留完整元组及 request digest 时开始，不是内存缓存。
- 记录及 replay-protection tombstone 至少保留到 Owner policy 声明的最大重试/恢复/重放期限。本文不臆造固定时长。若没有安全的有限期限，只要重放仍可能产生副作用，就不得静默过期该身份。
- 响应正文/telemetry 到期不允许复用 Key。紧凑 tombstone 仍须在要求期限内拒绝冲突复用。
- H 协议回执/重放元数据保存在 H 所有的持久 ledger。业务变更、immutable domain version、CAS、idempotency record 和 canonical commit sequence 由 Storage 所有，并遵循 AID-2026-098。
- H admission receipt 不证明 Storage 业务提交。Storage prepared receipt 本身也不是 G Applied。
- 若 H 与 Storage ledger 无法按适用 Storage/COC 合同原子更新，操作保持 Pending/Unknown，直到 reconciliation 证明终态。

## 5. 线性化点

存在两个不同的点：

1. **H admission 线性化：** 权威 H replay ledger 提交完整元组、request digest、logical operation 引用和首个 Attempt ID 的唯一 reservation，并生成持久 admission receipt 的时刻。并发竞争必须串行化为一个赢家。此前请求未被持久接受；此后重试解析到同一逻辑操作。
2. **Domain-effect 线性化：** Storage AID-2026-098 定义的业务变更及其 idempotency receipt/canonical commit sequence 作为一个可恢复边界提交的时刻。H 不定义该事务，H admission 不意味着该点已发生。

C final request boundary、CSubmitOutcome 和 G Applied 线性化仍由 C/G 独立治理。H 线性化不意味着 Provider handoff、Adapter application 或 G Applied。

## 6. 持久回执与不可变性

候选回执最小字段（仅字段词汇，不是冻结 Schema）：

~~~yaml
receipt_schema: h-idempotency-receipt/0.1
receipt_id: <stable opaque ID>
protocol_domain: <H/BMCP domain>
namespace:
  authority_ref: <authority>
  tenant_or_scope_ref: <resolved scope>
  operation_kind: <operation>
  key_profile: <profile version>
  idempotency_key: <opaque key>
logical_operation_id: <stable logical operation ID>
request_digest: {profile: <pinned profile>, value: <digest>}
final_request_boundary_ref: <immutable boundary ref>
first_attempt_id: <H attempt ID>
observed_attempt_id: <current/retry attempt ID>
receipt_state: <PENDING | SUCCEEDED | FAILED>
disposition: <NEW | DUPLICATE | CONFLICT>
admitted_at: <UTC timestamp>
terminal_at: <UTC timestamp or null>
domain_commit_ref: <Storage-owned ref or null>
c_outcome_ref: <C-owned immutable ref or null>
applied_attestation_ref: <evidence ref consumed by G or null>
issuer: {authority_ref: <H authority>, key_ref: <verification key ref>}
integrity: {profile: <pinned profile>, digest: <receipt digest>, proof_ref: <signature or immutable proof>}
~~~

回执还绑定经认证 caller/principal 和 I 授权决策引用，但二者不能替代重放时的当前授权。回执不复制敏感 payload 明文。

- admission 后 receipt_id、namespace 元组、logical operation ID、request digest、final boundary 和 first Attempt ID 不可变。
- 重试创建新 Attempt ID 和 append-only observation，不覆盖回执或旧 Attempt 证据。
- 状态变化通过 append-only transition/evidence record 表示。可缓存可变 latest-status 投影，但它不是审计源。
- 终态回执不得从 SUCCEEDED 改写为 FAILED 或反向改写。更正需新建关联记录，明确 issuer/reason，原记录保留。
- Receipt digest/signature 认证精确不可变字段和证据引用。密码 profile 等待 H/I 注册和接受。

## 7. 失败与重复语义

| 状态/处置 | 含义 | 规则 |
|---|---|---|
| Unknown | 无法确认权威持久 reservation/终态记录，或 lookup/recovery authority 不可用。是认知状态，不证明没有副作用。 | 用相同元组/key/digest、全新 Attempt ID 重试；查询/协调权威 ledger。不得声称成功或可安全创建新 Key。 |
| Pending | H durable reservation 已存在，尚无权威 domain 终态。 | 同 key/同 digest 返回 Pending/既有回执；协调 Storage/C 证据；不得执行第二个逻辑操作。 |
| Failed | 权威持久终态失败已记录。 | 同 Key 返回同一终态失败。终态失败后的新语义尝试是新逻辑操作，使用新 Key 和显式 successor link。 |
| Duplicate | 当前请求匹配既有元组/key/digest。是响应处置，不是持久状态。 | 返回既有 receipt/state，不重复副作用。披露受保护结果前重新检查 I 授权和 D Fence。 |
| Conflict | 相同完整元组/key 对应不同 request digest。 | 拒绝为 IdempotencyConflict；不修改旧回执，不创建另一操作。 |

Timeout、连接丢失、崩溃、ACK 缺失、ledger 不可用、签名不可验证或恢复不完整均为 Unknown/Pending，不是 Failed。Failed 必须有权威终态失败证据。H admission 前的验证/授权拒绝是 non-accepted，不得误报为持久操作失败。

## 8. 重放与崩溃恢复

1. 同一逻辑操作重试复用完整元组、Key、logical operation ID 和 request digest。
2. 每次传输执行使用新 Attempt ID；Attempt 证据按 logical operation + Attempt ID 追加保存。
3. 恢复先解析既有 H receipt，再解析 Storage AID-2026-098 transaction/receipt。stale replica 中缺少记录或 timeout 不证明“未提交”。
4. Storage 报告已提交时，H 仅在当前 replay authorization 和 Fence 检查通过后返回不可变结果引用。持久终态 abort/failure 返回终态。Storage 未解决则保持 Pending/Unknown 并 reconciliation，不重复业务副作用。
5. H reservation 后、domain commit 前崩溃，reservation 保持 Pending 并协调。domain commit 后、H terminal projection 前崩溃，恢复读取 Storage commit receipt 并追加 H terminal observation，不得再次执行变更。
6. 新逻辑操作、语义 payload 变化或终态后的显式 successor 使用新 Key 和 logical operation ID。可关联前序操作，但不复用 receipt identity。

### 8.1 C/G Applied 关联

- H receipt/delivery ACK 仅证明 H 协议/传输事实。
- H 证据按 record ref、sequence、payload digest、final request boundary 精确关联不可变 CSubmitOutcome；若 C 提供 ActualInferenceRequestId，必须等于 H inference request ID。
- C 独自拥有 Outcome 和 SideEffectStatus。H 不得从 transport ACK 推断 Provider 成功或改写 C outcome。
- G 独自拥有持久 Applied。G 消费认证后的 H 证据、C outcome、COC/Storage same-GID 终态证明、I 授权、D Fence lineage 和 G 自身谓词。
- 按 AID-2026-091 AP-02/AP-09，逻辑 Delivery ID 在重试中保持稳定，每次重试使用不同 DeliveryAttempt ID。H Attempt ID 必须明确映射到该身份。重试回执不得覆盖旧 AppliedAttestation。ACK 丢失仍为 Unknown/Pending，绝非 Applied。

## 9. Fence 与重放披露

历史上有效的 receipt 不构成永久披露许可。返回既有结果或受保护回执字段前，H 独立重新检查：
- I 当前授权、PermissionEpoch、issuer/key 状态、principal/delegation、audience 和 scope；
- D 当前 ForgetOperation/Fence/lineage 适用性与当前性。

两项检查均 fail-closed：任一 False/denied 则不披露受保护结果；任一 Unknown/unavailable/exception 则不披露并返回不含受保护结果的 Unknown/authorization-pending；仅两者均当前有效才披露获准的 receipt/result 引用。D 拥有 Fence generation/lineage/suppression。I 拥有授权/撤销及全局 Forget policy。H 不清除 Fence，也不把 replay 当成重新物化已遗忘内容的许可。历史回执不可变，即使当前使用/披露资格被撤销。

## 10. 非目标与未决事项

本文不定义 Storage schema、数据库事务、WAL/fsync profile、COC same-GID 协议、VisibilityPointer 或 PublicationReceipt；这些属于 Storage/AID-2026-098。本文不定义 CSubmitOutcome 或 G Applied 语义、D namespace canonicalization/Fence generation、I policy、密码 Key/签名/hash/canonical JSON/entropy profile，也不设固定去重 TTL。不声称生产多副本线性化、持久重放、崩溃恢复或 runtime conformance。

未决事项：H/I 接受 Key/receipt profile；AID-2026-098 精确 Storage pin 和保留映射；H Attempt ID ↔ C/G DeliveryAttempt 映射；C/G/H 接受 digest/final-boundary join；D/I replay callback 证据；Owner 接受 H admission 线性化。

## 11. 审查检查点

PASS/FAIL 必须针对精确文档版本和证据记录。DOCUMENTED_ONLY 可通过文本检查；EVIDENCE_REQUIRED 不能仅凭 prose 或本地形状测试通过。

| ID | PASS 条件 | FAIL 条件 | 证据 |
|---|---|---|---|
| HIR-01 | 完整元组包含 protocol domain、authority、resolved scope、operation kind、key profile、opaque key | 仅裸 Key 或有歧义元组 | DOCUMENTED_ONLY |
| HIR-02 | Producer 每逻辑操作生成一个 Key 并在重试保留 | timeout/reconnect 轮换 Key | DOCUMENTED_ONLY |
| HIR-03 | Agent/session 是绑定属性而非默认去重维度；Attempt 独立 | Session/Agent/Attempt 拆分同一逻辑操作 | DOCUMENTED_ONLY |
| HIR-04 | namespace 编码无歧义且跨域隔离 | 有歧义拼接/跨 scope 别名 | DOCUMENTED_ONLY |
| HIR-05 | 去重始于 H durable reservation；tombstone 超过 replay horizon | 仅内存或过早过期允许重复副作用 | EVIDENCE_REQUIRED |
| HIR-06 | Storage mutation、version/CAS、idempotency receipt、commit sequence 遵循 AID-2026-098 原子边界 | H 自创 Storage 原子性或部分写被视为提交 | EVIDENCE_REQUIRED |
| HIR-07 | H admission LP 是持久唯一 reservation；domain-effect LP 归 Storage | admission 与业务提交混淆 | DOCUMENTED_ONLY |
| HIR-08 | 并发同 Key 竞争只产生一个逻辑操作和持久回执 | 双赢家或无可恢复赢家 | EVIDENCE_REQUIRED |
| HIR-09 | Receipt 绑定 namespace、digest、logical operation、first/current Attempt、boundary、issuer、proof refs | 身份/来源缺失或可变 | DOCUMENTED_ONLY |
| HIR-10 | Receipt identity 不可变；转换 append-only | 重试覆盖 receipt/终态 | DOCUMENTED_ONLY |
| HIR-11 | timeout/crash/resolver 不可用/证据不可验证保持 Unknown/Pending | 将不确定性推断为成功或终态失败 | DOCUMENTED_ONLY |
| HIR-12 | Pending duplicate 返回既有 receipt，不执行第二逻辑操作 | Pending duplicate 启动另一副作用 | EVIDENCE_REQUIRED |
| HIR-13 | Failed 需要持久权威终态失败 | 临时/模糊错误成为终态 Failed | DOCUMENTED_ONLY |
| HIR-14 | 同 Key/同 digest 是 Duplicate；不同 digest 是 Conflict | mismatch 返回旧成功或修改旧 receipt | EVIDENCE_REQUIRED |
| HIR-15 | 同逻辑重试复用 Key/logical ID；每次传输重试新 Attempt ID | 复用 Attempt 或普通重试换 Key | DOCUMENTED_ONLY |
| HIR-16 | Storage commit 前后崩溃均可协调且不重复副作用 | 恢复丢失已提交结果或重复 mutation | EVIDENCE_REQUIRED |
| HIR-17 | H Attempt 映射到不同 C/G DeliveryAttempt；G Applied 需自身完整证据 | H ACK/receipt 升级 Applied 或覆盖证据 | EVIDENCE_REQUIRED |
| HIR-18 | 重放披露独立复核 I 授权与 D Fence，并 fail-closed | 历史 receipt/signature 绕过当前 I/D | EVIDENCE_REQUIRED |

## 12. 当前处置

**仅为已文档化候选。** 本提案分离 H 幂等、C outcome、G Applied、D Fence、I 授权和 Storage 原子性边界；不证明跨 Owner 接受、不证明 AID-2026-098 已可用/pin，也不证明实现符合。所有 EVIDENCE_REQUIRED 检查点保持 OPEN。本文件不修改 runtime、validator、schema、workflow、部署或 Issue 状态。
````


<!-- prompt file: rd-D-frontmatter.md | account: acct7 | conversation: 6b0f0c04-0b70-83ea-838c-f52fb8ac0c2d | purpose: DM-10 front-matter repair for the six changed documents. -->
你是仓库文档元数据修订者。下面给出 6 个文件的当前 YAML front matter 全文（逐字）。我刚改了这 6 个文件的正文各一行（把过期 blob 换成新 blob、并按 Owner 裁决改写状态列），`check_document_management.py` 的 DM-10 因此报：content changed after approved_version，要求 `modification_status` 为 `Pending-Reapproval`，且 `approval_applicability` 为 `Not-Applicable-To-Current-Version`。

任务：为每个文件输出**修订后的完整 front matter 块**，只改这两个字段的取值（以及 DM-10 明确要求的任何相关字段），其余键与注释一字不动；不要输出解释。验证由我执行，你只出正文。

输出格式（严格，六块，按下面顺序）：

<<<FM 07-agent-integration/agent-integration-overview.md>>>
（完整 front matter，含首尾 `---` 行）
<<<END>>>
...（其余五个同形）

当前 front matter（逐字）：

<<<FM 07-agent-integration/agent-integration-overview.md>>>
---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "6dd88dca299b8adf7e55520bdedc8f7d1c74ba858cfbbae4316886bd8749c634"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "PR #430 comments 7061007191, 7061333647 and 7061563540"
        - "Issue #449 comment 7061011800"
        - "Issue #449 comment 7060351480"
        - "PR #428 comments 7060190878 and 7060264372"
        - "Issue #429 comments 7060243632 and 7060259541"
        - "PR #452 merge commit 48a03f694684f7a62bc5b337dc758c98e3cc0e5b"
        - "PR #487 merge commit 18b1c574433a6f3f600a9d2947b690084727aa75"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The separate 13-section handoff source is now independently retrievable on a recovery branch; only architecture-level content consistent with current Owner decisions is reflected here. PR #487 adds only bounded in-memory reference delivery; exact C-H operation mapping remains open and Runtime is not authorized."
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
    canonical_status: Canonical
    canonical_scope: "Agent Integration architecture and C-owned Agent-facing semantics"
    canonical_scope_id: "agent-integration/canonical-architecture"
    canonical_scope_keywords:
      - agent-integration
      - MCP
      - BMCP
      - Agent Adapter
      - inference-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/07-agent-integration/agent-integration-overview.md"
    zh-CN: "docs/zh-CN/07-agent-integration/agent-integration-overview.md"
---

<<<END>>>
<<<FM docs/en/07-agent-integration/agent-integration-overview.md>>>
---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "6e37dd48be710b6801602dec2e60efb194ca73f96a087f7eadcabf5530824f41"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "PR #430 comments 7061007191, 7061333647 and 7061563540"
        - "Issue #449 comment 7061011800"
        - "Issue #449 comment 7060351480"
        - "PR #428 comments 7060190878 and 7060264372"
        - "Issue #429 comments 7060243632 and 7060259541"
        - "PR #452 merge commit 48a03f694684f7a62bc5b337dc758c98e3cc0e5b"
        - "PR #487 merge commit 18b1c574433a6f3f600a9d2947b690084727aa75"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The separate 13-section handoff source is now independently retrievable on a recovery branch; only architecture-level content consistent with current Owner decisions is reflected here. PR #487 adds only bounded in-memory reference delivery; exact C-H operation mapping remains open and Runtime is not authorized."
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
    canonical_scope: "Agent Integration architecture and C-owned Agent-facing semantics"
    canonical_scope_id: null
    canonical_scope_keywords:
      - agent-integration
      - MCP
      - BMCP
      - Agent Adapter
      - inference-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/agent-integration-overview.md"
---

<<<END>>>
<<<FM docs/zh-CN/07-agent-integration/agent-integration-overview.md>>>
---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c4afed095a52f3ed5d55a6d710bdcb6a210cc5b7abea081933c7c9536d5b13fb"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "PR #430 comments 7061007191, 7061333647 and 7061563540"
        - "Issue #449 comment 7061011800"
        - "Issue #449 comment 7060351480"
        - "PR #428 comments 7060190878 and 7060264372"
        - "Issue #429 comments 7060243632 and 7060259541"
        - "PR #452 merge commit 48a03f694684f7a62bc5b337dc758c98e3cc0e5b"
        - "PR #487 merge commit 18b1c574433a6f3f600a9d2947b690084727aa75"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "独立的 13 节交接材料已恢复为非规范输入；本文仅反映与当前 Owner 决议一致的架构级内容。PR #487 仅增加有限的内存 Reference Delivery；精确 C-H operation mapping 仍为 OPEN，Runtime 未获授权。"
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
    canonical_scope: "Agent Integration architecture and C-owned Agent-facing semantics"
    canonical_scope_id: null
    canonical_scope_keywords:
      - agent-integration
      - MCP
      - BMCP
      - Agent Adapter
      - inference-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/agent-integration-overview.md"
---

<<<END>>>
<<<FM 08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>
---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c188b552534e11d4a4d4a1ffe4455baf82fe22b45503c0a252082c5ba0053e00"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Work Item AID-2026-099"
        - "Issues #1212, #1208, #1135"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate only; implementation, production durability, multi-replica linearizability and cross-owner acceptance are not claimed."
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
    canonical_status: Candidate
    canonical_scope: "H BMCP idempotency namespace, request deduplication, durable receipt, linearization and replay boundary"
    canonical_scope_id: "protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

<<<END>>>
<<<FM docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>
---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c188b552534e11d4a4d4a1ffe4455baf82fe22b45503c0a252082c5ba0053e00"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Work Item AID-2026-099"
        - "Issues #1212, #1208, #1135"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate only; implementation, production durability, multi-replica linearizability and cross-owner acceptance are not claimed."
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
    canonical_scope: "H BMCP idempotency namespace, request deduplication, durable receipt, linearization and replay boundary"
    canonical_scope_id: "bmcp-protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

<<<END>>>
<<<FM docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>
---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "8f04269f76ce9465bf50bb0cb7871e4b224c268935bf167732c06c6b5f9ca488"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Work Item AID-2026-099"
        - "Issues #1212, #1208, #1135"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选合同；不声称实现、生产持久性、多副本线性化或跨 Owner 接受。"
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
    canonical_scope: "H BMCP 幂等命名空间、请求去重、持久回执、线性化与重放边界"
    canonical_scope_id: "bmcp-protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    en: "docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

<<<END>>>
