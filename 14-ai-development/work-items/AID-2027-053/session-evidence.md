

# Session Evidence — AID-2027-053

## Work item

- Work Item ID: `AID-2027-053`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Pull request: #2883
- Base commit: `40afc35eb83761aa0f64dac893198bb064542a49`
- Implementing ChatGPT session: `6b15106b-92a8-83e8-9117-3afce9e634c1`
- Account: `acct1`
implementing_ai_session: 6b15106b-92a8-83e8-9117-3afce9e634c1
- Related issues: NONE
- AI-assisted work: YES
- Claim record: `scripts/ci/aid-claims/records/AID-2027-053.yaml`
- Claim ref: `refs/heads/aid-claims/AID-2027-053`
- Claim status: `CLAIMED`
- Claim binding: PR #2883, branch `docs/pure-arch-m13-docs-08-bmcp`

## Session role / use case

This session acted as the sole content author for the M13 pure-architecture documentation-convergence workstream. Its role was to author and align the BMCP 08 documentation in English and Simplified Chinese, with the work organized around three contract areas:

1. **H Idempotency Namespace and Replay Boundary:** define the proposed complete idempotency identity, deterministic namespace construction, request-digest binding, replay horizon, and fail-closed behavior.
2. **Owner Snapshot Namespace and Fence Currentness:** define the proposed Owner Snapshot capture/publication boundary, namespace separation, currentness checks, and rejection behavior for stale, invalid, or unknown state.
3. **Adapter Capability and Applied Attestation:** define the proposed closed capability declaration profile, deny-by-default evaluation, capability-to-attestation binding, and conformance-tier proof boundaries.

The session also aligned the BMCP guide and the English and Simplified Chinese protocol indexes with those three contracts. The documentation explicitly distinguishes new candidate design constraints from facts already approved in BMCP 1.2.17.

**Out of scope:** this session did not author or change Rust implementation, Cargo files, governance scripts, CI workflows, CI configuration, or test logic. It did not modify the root-level `08-bmcp-protocol/**` tree or other parallel workstreams. It did not claim production implementation, runtime conformance, independent review, or Owner acceptance.

## Evidence status

The nine prompt snapshot files are present on the PR head under `14-ai-development/work-items/AID-2027-053/`. Their contents were retrieved from the PR head for this evidence registration. The SHA-256 values and byte counts below are the supplied metadata; they have not been independently recomputed in this registration pass. Accordingly, prompt provenance remains `NOT_VERIFIED`.

The implementing session was not readable through the session orchestration interface during this registration pass. The session identifier is retained exactly as supplied and recorded in the manifest; this document does not claim independent retrieval of the original conversation messages.

The PR documentation diff contains ten BMCP documentation paths. The excerpts in **AI-visible output** are verbatim excerpts retrieved from those files at PR head `46701d25c5ca3e81a770991ef79e43502525ad44`, or from the corresponding PR description and work-item manifest where the round concerned metadata and PR preparation. The byte counts identify the complete retrieved file or PR description, not the excerpt length.

## Actual AI input

The following are verbatim key instruction passages from the nine prompt snapshots. Each entry identifies its committed prompt path, supplied SHA-256, byte count, and the exact instruction text used for that round.

### Round 1 — BMCP bilingual documentation baseline

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v1.md`
- SHA-256: `51b0d389dcec977950a7b4220a43cce23d24dbfa515fe40f689fb7c5676e5573`
- Bytes: `4262`

Verbatim core instruction:

```text
你是这条赛道的**唯一内容作者**。本地 Windows 编排器只做机械落盘、提交、推送、开 PR，不写任何规范正文。所有文档内容必须由你产出。

## 你独占的写入范围（越界即作废）

只允许动这两个目录下的文件：
- `docs/en/08-bmcp-protocol/**`
- `docs/zh-CN/08-bmcp-protocol/**`

**严禁**写根目录 `08-bmcp-protocol/**`（那是另一条根赛道，正在并行改动）。也严禁碰 `crates/**`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/**` 下其他任何目录。

第一步：用 GitHub MCP 把这 12 个文件在基线 SHA 上的内容读全，读完后先给我一份**差距清单**（不超过 20 行），逐条写：文件 → 缺什么/错什么 → 依据（哪一行、哪个版本声明、哪个术语不一致）。
```

### Round 2 — H idempotency namespace and replay boundary

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v2.md`
- SHA-256: `26c066b228984b25a5a8d8c53be007bcb20313234dfbe4c61d6dc720ab3993e8`
- Bytes: `2527`

Verbatim core instruction:

```text
**确认授权**：允许你把三项要求作为**新的规范设计依据**进行明确设计（命名空间拼装与逐段转义、replay horizon、Owner Snapshot 原子捕获时点、Adapter capability 封闭字段集合），**但必须标注规范适用范围**，不得冒充既有 1.2.17 已批准事实。写得越精确越好，宁可显式标注"本文件定义的规范性约束，不属于 1.2.17 已批准基线"，也不要暗示已获批。

- 命名空间必须是可逐段复现的拼装规则：每一维取什么、如何规范化（大小写/空白/Unicode 归一）、如何转义或长度界定以避免拼接歧义、哪些维缺失即拒绝（fail-closed）。
- replay horizon 必须给出可判定的边界：窗口起点、窗口键、超窗后的语义（拒绝还是新事件）、以及安全期限未定义时的 fail-closed 行为。
- 跨 tenant/scope、跨 authority 的隔离必须写成"不可互通"的硬约束，并给出判定点。
- 同一完整 tuple + 不同 digest = Conflict 的规则保留并写清判定位置。
```

### Round 3 — Owner Snapshot namespace and Fence currentness

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v3.md`
- SHA-256: `20e4f151918108ade1907d949ed0c96ac7328f3848913fb4c89049eb6d6ac70b`
- Bytes: `2210`

Verbatim core instruction:

```text
本轮交付范围：仅 `owner-snapshot-namespace-and-fence-currentness-contract.md`（EN + ZH）

继续沿用上一轮已确认的授权：允许你作**新的规范设计**，但必须标注规范适用范围，不得冒充 1.2.17 已批准事实。

1. **原子捕获时点**：明确一次 Owner Snapshot 的捕获边界——participant enumeration、manifest assembly、digest 计算、签名、installed 水位推进，这几步哪些必须在同一原子窗口内、哪一步是线性化点；窗口外发生的变更如何判定（不得出现"半新半旧"快照可用）。
2. **snapshot namespace 绑定**：明确 H 幂等命名空间与 Owner Snapshot 命名空间是两个不同命名空间（D 的 ProducerWork Registration Ledger namespace 也不得混用），给出各自判定点与不得互用的硬约束。
3. **fence currentness 保持既有 fail-closed 语义**：`STALE` / `INVALID` / `UNKNOWN` 的判定不得放宽；补充"每次使用重新校验、禁止跨操作缓存 VALID"的显式条款（若原文已有，保留并强化，不要改成可选）。
4. **无权威状态时必须拒绝**：给出可判定的拒绝条件与错误语义，不得引入"降级放行"。
```

### Round 4 — Adapter capability and Applied attestation

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v4.md`
- SHA-256: `c39ab31b2178a45112efd832e0c63774ebe8ea9d947cdc4d0c39cd0e6fd0b860`
- Bytes: `2108`

Verbatim core instruction:

```text
本轮交付范围：仅 `adapter-capability-and-applied-attestation.md`（EN + ZH）

沿用已确认的授权：可作新的规范设计，但必须显式标注规范适用范围，不得冒充 1.2.17 已批准事实。

1. **封闭的能力声明字段集**：给出字段级封闭集合（哪些字段必需、哪些可选、哪些禁止出现），并明确 `additionalProperties` 语义上是禁止的；列出每个字段的取值域与规范化要求。
2. **deny-by-default**：未声明的能力一律拒绝，写成可判定的硬规则（判定点在哪一步、拒绝的错误语义是什么、不得"空声明=全能力"、不得读配置默认放行）。
3. **Applied attestation 绑定**：delivery / context / adapter / epoch / digest / authority 的绑定点与不可替换性；说明 attestation 与 capability 声明的对应关系（声明了但未 attest、attest 了但未声明，两种都必须拒绝）。
4. **证明层级边界**：保留既有 Tier 1/2/3 定义；补充"哪一层能证明什么、不能证明什么"的显式边界，避免把候选证据读成实现证据。
```

### Round 5 — BMCP guide

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v5.md`
- SHA-256: `bfb294935e31e8d8f71c56faf2244d1663c7f7155b47424c7f21e6484e919da7`
- Bytes: `1766`

Verbatim core instruction:

```text
本轮交付范围：仅 `bmcp-guide.md`（EN + ZH）

沿用已确认授权：可作新的规范设计，但必须标注规范适用范围，不得冒充 1.2.17 已批准事实。

1. 指南必须把三块规则表达成**读者可直接执行的判断**，而不是概述：
   - 幂等：命名空间怎么拼、缺维即拒绝、replay horizon 超窗后的行为。
   - Owner Snapshot：什么时候快照可用、什么时候必须拒绝（STALE/INVALID/UNKNOWN 的处置）。
   - 适配器能力：未声明能力一律拒绝；声明与 attestation 必须双向对应。
2. 每条规则给出"判定点 / 失败表现形式"，让实现方知道在哪一步拒绝、拒绝看起来是什么。
3. 保留原指南已有的章节结构与链接锚点；不得新增与已落盘三份合同冲突的表述——如有冲突，以三份合同为准，并在指南里显式指向它们。
```

### Round 6 — English protocol index

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v6.md`
- SHA-256: `77cf1cbdcb52dae9a5a8194e345cb6e961b9d6dc1f65b67f0724e866dcb4040b`
- Bytes: `1723`

Verbatim core instruction:

```text
本轮交付范围：仅 `docs/en/08-bmcp-protocol/protocol-index.md`（英文版）

1. 修正你在差距清单第 13 条指出的自引用路径不一致问题（中文文件实际名为 `protocol-index.md`，不是 `protocol-index.zh-CN.md`）——英文索引里凡指向中文索引的链接必须指向 `docs/zh-CN/08-bmcp-protocol/protocol-index.md`。
2. 保持 1.2.17 = DECIDED Phase 1 与 `canonical current version` = NOT DECLARED 两者**分开表述**，不得合并成一个版本声明。
3. 索引必须把已落盘的三份合同按新名称/新章节对齐：`h-idempotency-...md`、`owner-snapshot-...md`、`adapter-capability-...md` 的章节锚点与标题要与实际文件一致（不得指向不存在的锚点）。
4. 新增索引条目时只写文件路径与实际章节标题，不复制正文。
```

### Round 7 — Simplified Chinese protocol index

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v7.md`
- SHA-256: `1981f1384b0a2c364c6fa8867d5b71058c464ce8173b3cdc60993620391d99b2`
- Bytes: `1621`

Verbatim core instruction:

```text
英文版已在分支上重写并落盘（61342 B，32 个标题，已修正 `protocol-index.zh-CN.md` 自引用错误）。本轮中文版必须与**新的英文版**逐节对等，不是与旧中文版对等。

先用 GitHub MCP 读取分支 `docs/pure-arch-m13-docs-08-bmcp` 上 `docs/en/08-bmcp-protocol/protocol-index.md` 的**最新内容**，再产出中文镜像。

要求：
1. 标题层级与顺序必须与英文版**逐一对应**（32 个标题，同层级同顺序）；锚点用中文标题的 GitHub 规则自然生成，不要伪造锚点。
2. 表格行数、ledger 条目、测量数字、版本声明（1.2.17 = DECIDED Phase 1；`canonical current version` = NOT DECLARED）必须与英文版一致，不得增删条目。
3. 指向中文文档的链接写 `docs/zh-CN/08-bmcp-protocol/protocol-index.md`；指向英文文档的链接保持 `docs/en/...`。
```

### Round 8 — Metadata and PR preparation

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v8.md`
- SHA-256: `21144deadc5f800c23733fcae0ef46a7e7dc08080952c224df224ca40a840b63`
- Bytes: `3762`

Verbatim core instruction:

```text
# 本轮任务：解决两个本地门禁发现 + 交付 PR 元数据 + 六问自检

## 事实（本地实跑，原文）

**A. `scripts/ci/check_approved_status_provenance.py` exit=1**，与本次改动相关的行：

CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md	517a2f92...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md	f8295ead...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md	d98875cd...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md	78a75da8...

1. **四个受影响文档的 frontmatter 处置**：给出每个文件 YAML 头部里需要改的**精确字段与值**（`lifecycle.approval.decision_status`、`approved_version.value`、`modification_status` 等）。
```

### Round 9 — PR field verification

- Prompt file: `14-ai-development/work-items/AID-2027-053/prompt-v9.md`
- SHA-256: `49af1f42583f49ff6ee466994c89bfe5e2f1bc5d62d773cfe919e8991471be50`
- Bytes: `2896`

Verbatim core instruction:

```text
# 现状（PR #2883 已开，head `6fef66dddf9710531588a01072a3d21f097b8a37`）

CI 结果（实跑）：
- 6 项必需检查**全部 SUCCESS**：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`。
- `Session Evidence` = **FAILURE**，失败步骤 7 `Validate session evidence`。
- 另有 3 条非必需红：`GOV-DOC-002 metadata checks`（step 10 steward census）、`Repository hygiene (hard gate)`、`Test reachability (canary)`（step 5 self-test）——都在 main 既有红名单里，与本次 diff 无关。

本轮要你交付（一次给全）：

1. **重写 PR 正文**（英文，纯 Markdown，可直接 `--body-file` 落盘），必须：
   - 保留现有 Summary / Changed files / Convergence conclusions / Approval provenance / Scope exclusions 五节；
   - 新增合规字段：`## Related issue(s)`、`## AI-assisted work`、`## Session evidence reference(s)`，以及每个 Related Issue 一行映射表；
   - 保留独立一行 `BILINGUAL-MANIFEST: COMPLETE`；
```

## AI-visible output

The following excerpts are verbatim historical captures from the actual files retrieved at PR head `46701d25c5ca3e81a770991ef79e43502525ad44`; they are not represented as a fresh retrieval from frozen head `052d2a5299d17afc399dcecf22ea745f50a94dde` or any later head. Each entry gives the corresponding output path and the byte count of the complete retrieved file. Round 9 records the actual GitHub PR description, which is PR metadata rather than a repository file.

CI evidence is head-specific: each workflow run/job result MUST be recorded against the exact commit SHA it observed and MUST NOT be represented as a result for a later SHA. Recording those results in a subsequent evidence commit changes the PR head, so the recorded CI evidence necessarily describes the preceding observed head rather than the evidence-recording commit itself. Every subsequent PR commit triggers the same configured workflow set again; the new head must be observed, its actual results recorded, and the process repeated. This one-commit evidence lag does not waive, hide, reclassify or supersede any failure: every red result remains explicitly recorded against the SHA on which it occurred. No statement here claims that frozen head `052d2a5299d17afc399dcecf22ea745f50a94dde` is fully green.

### Round 1 — BMCP documentation baseline and guide entry point

- Output path: `docs/en/08-bmcp-protocol/bmcp-guide.md`
- Complete file bytes: `27204`

```markdown
# BMCP — Protocol Architecture Guide

- Document ID: DOC-BMCP-001
- Version: 1.0
- Owner: H — BMCP Protocol
- Source: H owner branch, protocol overview and Adapter capability/Applied attestation contracts
- Chinese counterpart: [BMCP 协议架构指南](../../zh-CN/08-bmcp-protocol/bmcp-guide.md)
- Status: CANDIDATE architecture; dependent wire/identity elements remain OPEN or ADR-BLOCKED

**Contract precedence and applicability:** This guide is an operational entry point. Where a detailed contract defines a stricter rule, the detailed contract controls. In particular, apply [H Idempotency Namespace and Replay Boundary Contract](h-idempotency-namespace-and-replay-boundary-contract.md), [Owner Snapshot Namespace and Fence Currentness Contract](owner-snapshot-namespace-and-fence-currentness-contract.md), and [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md). New enforcement rules explicitly marked as proposals in those contracts are candidate design constraints within their stated applicability; they must not be represented as previously approved BMCP 1.2.17 facts or as proof of implementation.

## 1. What BMCP does
```

### Round 2 — H idempotency and replay horizon

- Output path: `docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`
- Complete file bytes: `38171`

```markdown
## 4. Deduplication window and persistence

The replay horizon is measured from the first successful H admission of the complete identity, not from request creation, first network transmission, last retry, receipt retrieval or terminal completion.

- **Window start:** the instant at which the authoritative H replay ledger durably commits the unique reservation for the complete namespace tuple and binds the request digest and first Attempt ID. This is the H admission linearization point in §5. The durable `admitted_at` timestamp records that instant.
- **Window key:** the complete canonical `HIdempotencyIdentity` encoding defined in §3.1–§3.2, together with its immutable request digest. The raw `idempotency_key` alone is never a replay-window key.
- **Window duration:** the maximum retry, recovery and replay interval explicitly declared by the owning policy for that complete identity/profile. The policy must define a finite, enforceable duration and its time basis before admission. H MUST NOT invent a default duration or derive one from cache TTL, transport timeout, receipt-body retention or an implementation's incidental storage lifecycle.
- **In-window boundary:** a retry is within the replay horizon only when its authoritative admission-relative time is strictly earlier than `admitted_at + replay_horizon`. At or after that instant it is outside the replay horizon.
```

### Round 3 — Owner Snapshot atomic capture and publication

- Output path: `docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
- Complete file bytes: `40244`

```markdown
**2.1. Owner Snapshot capture boundary — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT**

This subsection is a new proposed normative constraint. It defines the required observable atomicity of an Owner Snapshot capture and publication. It does not assert that the existing BMCP 1.2.17 baseline already specifies or implements this capture protocol.

For one Owner Snapshot generation, the following operations MUST belong to one logical atomic capture-and-publication window:

1. **Participant enumeration:** obtain the complete participant set from one authoritative source revision or one equivalent consistent read boundary.
2. **Manifest assembly:** assemble the complete manifest exclusively from the participant set and authoritative values observed within that same capture boundary.
3. **Digest calculation:** calculate the digest over the exact assembled manifest bytes or the contractually defined canonical manifest representation. The digest MUST NOT describe a different participant set or a different manifest revision.
4. **Signature generation and binding:** generate or validate the signature over the exact digest and snapshot identity that will be published.
```

### Round 4 — Adapter capability evaluation

- Output path: `docs/en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`
- Complete file bytes: `47954`

```markdown
### 1.2 Deny-by-default capability evaluation — proposed normative constraint

**Applicability:** This subsection is a new candidate H enforcement rule. It does not retroactively describe an approved BMCP 1.2.17 implementation behavior.

The receiver MUST evaluate capability declarations before accepting an operation, selecting an Adapter path, materializing a managed region, emitting a capability-dependent ACK, or accepting capability-dependent attestation evidence.

The decision is deterministic:

1. Authenticate the declaration issuer and bind the declaration to the exact Adapter identity, Adapter instance, and capability epoch.
2. Validate the complete closed field set, value domains, normalization, declaration digest, and epoch freshness.
3. Resolve the requested operation and every proof predicate it requires to explicit declared capability fields.
4. Verify that each required capability is present and has a value that supports the requested operation at the required conformance tier.
```

### Round 5 — BMCP guide in Simplified Chinese

- Output path: `docs/zh-CN/08-bmcp-protocol/bmcp-guide.md`
- Complete file bytes: `24636`

```markdown
# BMCP 协议架构指南

- 文档 ID：DOC-BMCP-001
- 版本：1.0
- Owner：H — BMCP Protocol
- 源规范：H Owner 分支中的 Protocol Overview 及 Adapter Capability/Applied Attestation 契约
- 对应英文：[BMCP Protocol Architecture Guide](../../en/08-bmcp-protocol/bmcp-guide.md)
- 状态：CANDIDATE 架构；依赖的 Wire/身份契约仍有 OPEN 或 ADR-BLOCKED 项

**契约优先级与适用范围：** 本指南是面向实现者的操作入口。详细契约定义了更严格规则时，以详细契约为准。特别适用 [H Idempotency Namespace and Replay Boundary Contract](h-idempotency-namespace-and-replay-boundary-contract.md)、[Owner Snapshot Namespace and Fence Currentness Contract](owner-snapshot-namespace-and-fence-currentness-contract.md) 和 [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md)。
```

### Round 6 — English protocol index contract entry

- Output path: `docs/en/08-bmcp-protocol/protocol-index.md`
- Complete file bytes: `61613`

```markdown
### H Idempotency Namespace and Replay Boundary Contract

File: [`docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`](h-idempotency-namespace-and-replay-boundary-contract.md)

- [§1. Reading rules and vocabulary](h-idempotency-namespace-and-replay-boundary-contract.md#1-reading-rules-and-vocabulary)
- [§2. Authority boundaries and exact source pins](h-idempotency-namespace-and-replay-boundary-contract.md#2-authority-boundaries-and-exact-source-pins)
- [§3. Idempotency namespace and key ownership](h-idempotency-namespace-and-replay-boundary-contract.md#3-idempotency-namespace-and-key-ownership)
- [§3.1 Proposed lookup identity](h-idempotency-namespace-and-replay-boundary-contract.md#31-proposed-lookup-identity)
- [§3.2 Canonicalization and deterministic tuple encoding](h-idempotency-namespace-and-replay-boundary-contract.md#32-canonicalization-and-deterministic-tuple-encoding)
- [§3.3 Generation and collision isolation](h-idempotency-namespace-and-replay-boundary-contract.md#33-generation-and-collision-isolation)
- [§3.4 Request digest binding](h-idempotency-namespace-and-replay-boundary-contract.md#34-request-digest-binding)
- [§4. Deduplication window and persistence](h-idempotency-namespace-and-replay-boundary-contract.md#4-deduplication-window-and-persistence)
- [§5. Linearization points](h-idempotency-namespace-and-replay-boundary-contract.md#5-linearization-points)
```

### Round 7 — Simplified Chinese protocol index contract entry

- Output path: `docs/zh-CN/08-bmcp-protocol/protocol-index.md`
- Complete file bytes: `60327`

```markdown
### Owner Snapshot Namespace and Fence Currentness Contract

文件：[`docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`](../../en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md)

- §1. Document identity and status
- §2. Scope and out-of-scope
- §2.1. Owner Snapshot capture boundary — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT
- §3. Namespace definition (NS-PR-01..05)
- §3.1. Three independent namespaces and their decision points — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT
- §4. Canonicalization algorithm
- §5. Dual high-water comparison
- §6. Currentness determination
- §6.1. Mandatory authoritative-state availability and rejection — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT
- §7. Issuer identity and keys
- §8. Decision table
```

### Round 8 — Work-item manifest session registration

- Output path: `14-ai-development/work-items/AID-2027-053/manifest.yaml`
- Complete file bytes: `15940`

```yaml
session_evidence:
  - role: documentation_authoring
    issue_refs: []
    implementing_ai_session: "6b15106b-92a8-83e8-9117-3afce9e634c1"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2027-053/prompt-v1.md"
    executed_prompt_sha256: "51b0d389dcec977950a7b4220a43cce23d24dbfa515fe40f689fb7c5676e5573"
    executed_prompt_bytes: 4262
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED
    session_evidence_ref: "14-ai-development/work-items/AID-2027-053/session-evidence.md"

  - role: documentation_authoring
    issue_refs: []
    implementing_ai_session: "6b15106b-92a8-83e8-9117-3afce9e634c1"
```

### Round 9 — PR metadata and evidence fields

- Output location: GitHub PR #2883 description (PR metadata, not a repository file)
- Complete PR description bytes: `3070`

```markdown
## AI-assisted work

YES

## Session evidence reference(s)

- `14-ai-development/work-items/AID-2027-053/session-evidence.md`

## Work Item ID

AID-2027-053

## Per-Issue mapping

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |

BILINGUAL-MANIFEST: COMPLETE
```

## Nine-round execution record

### Round 1 — BMCP documentation baseline

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v1.md`
- SHA-256: `51b0d389dcec977950a7b4220a43cce23d24dbfa515fe40f689fb7c5676e5573`
- Bytes: `4262`
- Work recorded: BMCP documentation baseline and initial documentation alignment.
- Related output paths:
  - `docs/en/08-bmcp-protocol/bmcp-guide.md`
  - `docs/zh-CN/08-bmcp-protocol/bmcp-guide.md`

### Round 2 — H idempotency and replay boundary

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v2.md`
- SHA-256: `26c066b228984b25a5a8d8c53be007bcb20313234dfbe4c61d6dc720ab3993e8`
- Bytes: `2527`
- Work recorded: H idempotency namespace, operation identity, transport-attempt identity, and replay-boundary documentation.
- Related output paths:
  - `docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`
  - `docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`

### Round 3 — Owner Snapshot namespace and Fence currentness

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v3.md`
- SHA-256: `20e4f151918108ade1907d949ed0c96ac7328f3848913fb4c89049eb6d6ac70b`
- Bytes: `2210`
- Work recorded: Owner Snapshot namespace separation and Fence currentness contract documentation.
- Related output paths:
  - `docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
  - `docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`

### Round 4 — Adapter capability and Applied attestation

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v4.md`
- SHA-256: `c39ab31b2178a45112efd832e0c63774ebe8ea9d947cdc4d0c39cd0e6fd0b860`
- Bytes: `2108`
- Work recorded: Adapter capability declarations and the separate evidence requirements for Applied attestation.
- Related output paths:
  - `docs/en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`
  - `docs/zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`

### Round 5 — BMCP guide

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v5.md`
- SHA-256: `bfb294935e31e8d8f71c56faf2244d1663c7f7155b47424c7f21e6484e919da7`
- Bytes: `1766`
- Work recorded: BMCP guide alignment with the protocol contracts and their authority boundaries.
- Related output paths:
  - `docs/en/08-bmcp-protocol/bmcp-guide.md`
  - `docs/zh-CN/08-bmcp-protocol/bmcp-guide.md`

### Round 6 — English protocol index

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v6.md`
- SHA-256: `77cf1cbdcb52dae9a5a8194e345cb6e961b9d6dc1f65b67f0724e866dcb4040b`
- Bytes: `1723`
- Work recorded: English BMCP protocol index alignment.
- Related output path:
  - `docs/en/08-bmcp-protocol/protocol-index.md`

### Round 7 — Simplified Chinese protocol index

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v7.md`
- SHA-256: `1981f1384b0a2c364c6fa8867d5b71058c464ce8173b3cdc60993620391d99b2`
- Bytes: `1621`
- Work recorded: Simplified Chinese BMCP protocol index alignment.
- Related output path:
  - `docs/zh-CN/08-bmcp-protocol/protocol-index.md`

### Round 8 — Metadata and PR preparation

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v8.md`
- SHA-256: `21144deadc5f800c23733fcae0ef46a7e7dc08080952c224df224ca40a840b63`
- Bytes: `3762`
- Work recorded: Work-item metadata, approval-provenance handling, and PR evidence-field preparation.
- Related output paths:
  - `14-ai-development/work-items/AID-2027-053/manifest.yaml`
  - PR #2883 description

### Round 9 — PR field verification

- Prompt snapshot: `14-ai-development/work-items/AID-2027-053/prompt-v9.md`
- SHA-256: `49af1f42583f49ff6ee466994c89bfe5e2f1bc5d62d773cfe919e8991471be50`
- Bytes: `2896`
- Work recorded: PR metadata field requirements, session-evidence reference, and NONE-branch issue-mapping requirements.
- Related output:
  - PR #2883 description

## PR documentation diff

The ten BMCP documentation paths associated with PR #2883 are:

1. `docs/en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`
2. `docs/en/08-bmcp-protocol/bmcp-guide.md`
3. `docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`
4. `docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
5. `docs/en/08-bmcp-protocol/protocol-index.md`
6. `docs/zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`
7. `docs/zh-CN/08-bmcp-protocol/bmcp-guide.md`
8. `docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`
9. `docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
10. `docs/zh-CN/08-bmcp-protocol/protocol-index.md`

The generated work-item registry sidecar `14-ai-development/work-items/INDEX.md` is also part of the PR diff and manifest scope; it is not one of the ten BMCP documentation paths.

## Explicit limitations

- The nine prompt snapshot files are present on the PR head and their contents were retrieved. Their declared SHA-256 values and byte counts have not been independently recomputed in this registration pass.
- The session orchestration interface did not establish ownership/read access to the implementing session during this registration pass. The session identifier is recorded as supplied; original session messages were not independently retrieved.
- The claim record `scripts/ci/aid-claims/records/AID-2027-053.yaml` was retrieved from `refs/heads/aid-claims/AID-2027-053`; it records `status: CLAIMED`, `pull_request_number: 2883`, and source branch `docs/pure-arch-m13-docs-08-bmcp`.
- The work-item manifest remains `status: PROPOSED` with `id_status: PROVISIONAL`; these manifest lifecycle fields are distinct from the separately recorded claim status.
- No CI result is asserted by this evidence document.
- No independent reviewer or approver is named.
- No Owner acceptance is asserted.
- No Related Issue is associated with this work item.
