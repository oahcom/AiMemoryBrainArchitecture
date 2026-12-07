P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# M17-03：两位独立审查员的 P1 复核与规范正文定稿（你是唯一作者，我只做机械落盘）

## 你的角色与硬约束

- 规范正文只能由你产出。我（编排器）此前为了验证，用脚本把两位审查员的 P1 建议机械地落到了两个文件里；**该落盘文本未经你定稿，视为草稿**。现在请你逐条审阅、判定，并产出**最终定稿文本**。
- 你可以用 GitHub MCP 读取 `oahcom/AiMemoryBrainArchitecture` 仓库（base `40afc35eb83761aa0f64dac893198bb064542a49`，head `aac965c26520fc59bfc152cfd26ef9b2aa5ee2e8`）核对源记录与蓝图原文；如 MCP 不可用，就以我下面给出的源事实为准，并明确说明你用的是哪一类证据。
- 只允许改 `13-engineering-decisions/decision-register.md` 与 `decision-register.en.md`。禁止改 `.github/**`、`scripts/**`、`crates/**`、`benchmarks/**`、`00-governance/**`、`14-ai-development/**`、`docs/**`、`rt-evidence-ledger*`、`architecture-freeze-v3-contract*`、`README*.md`、蓝图。

## 已核验的源事实（我用 git 直接读取，可作为依据）

1. `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md` 中 C-DEC-006 原文：
   - 标题：`## C-DEC-006 — OTel trace context, not audit authority`
   - Status：`CANDIDATE`
   - Decision：`use W3C trace context for causal observability; keep audit and authorization evidence under I.`
   - 中文：`OTel/W3C 用于调用链关联，不等同于安全审计或业务提交证明。`
2. 同一文件 C-DEC-001 中文：`Agent Runtime 位于 Brain 领域之外。状态 DECIDED（边界原则，依据当前 C Overview 和责任矩阵）。Agent 负责规划和工具循环，Brain 保留规范 Memory 权威。`
3. 蓝图 `technology-architecture-blueprint.md` 第 90 行原文：`- The D/E/Storage atomic producer-admission, fence-installation, dependency-registration, and publication contract remains OPEN pending implementable operation semantics and tests.`（第 91 行是 Fact/Claim 限制）
4. B 类记录源：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`（含 `B-DEC-001`..`B-DEC-012`，24 处标识引用）。
5. Fact/Claim 源：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`（含 `B-ADR-FACT-CLAIM-001`）。
6. 蓝图来源 pin（可复算）：commit `40afc35eb83761aa0f64dac893198bb064542a49`，路径 `13-engineering-decisions/technology-architecture-blueprint.md`，`git rev-parse <commit>:<path>` = `19c469475875afcd9c32038ce037f697a5ee359e`。

## 审查员 B 的 P1（会话 `6b152122`，0 P0 / 4 P1 / REJECT）

- **B-P1-01（D1）**：B-DEC-001..012 与 B-ADR-FACT-CLAIM-001 的状态与限定缺少可追溯的源依据（我给出的材料只含 C 摘录）。要求：确保每条 B 类记录能追溯到源记录及状态依据，特别 B-DEC-004 的 Option A 候选、B-DEC-011 的 Storage 联合接受/L4、B-DEC-012 的生产 crypto/trust/ingress、B-ADR-FACT-CLAIM-001 的 Option A/C2 关系。
- **B-P1-02（D1）**：C-DEC-006 条目中的「不转移 I 的审计或授权权威」超出其拿到的源摘录（他只看到 `OTel trace context, not audit authority`）。
- **B-P1-03（D2）**：中文 §5「权限边界」、§5.2「规范域权威」与英文 `authority boundary` / `canonical domain authority` 三种表述不等价；源记录是 `outside Brain domain`。建议中文统一为「规范域权威边界」，英文统一为 `domain authority boundary`。
- **B-P1-04（D6）**：blob pin 在其材料内不可复算；要求提供 `git rev-parse` 等价输出与行号核验（不要改 hash）。

## 审查员 C 的 P1（会话 `6b15217a`，0 P0 / 2 P1 / REJECT）

- **C-P1-01（D1）**：§5 主表用 `OTel trace context`，§5.2 用 `W3C trace context`，与源记录不一致；要求统一（他建议统一为 `OTel trace context`）。
- **C-P1-02（D1）**：ADR-TEC-002 未登记蓝图第 90 行「D/E/Storage 原子 producer-admission / fence-installation / dependency-registration / publication 契约仍为 `OPEN`」这一限定；要求以独立说明补入，不得把 `OPEN` 改写成 `CANDIDATE` 或 `DECIDED`。

## 我上一轮（未定稿草稿）实际落盘的 diff，供你逐项审阅

```diff
diff --git a/13-engineering-decisions/decision-register.en.md b/13-engineering-decisions/decision-register.en.md
index dbc862fc9f..0e69a7267a 100644
--- a/13-engineering-decisions/decision-register.en.md
+++ b/13-engineering-decisions/decision-register.en.md
@@ -55,6 +55,8 @@ A record may contain multiple status qualifications. For example, a semantic pri
 
 ## 3. B-class decision records
 
+Source record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`. This section indexes `B-DEC-001` through `B-DEC-012` and their statuses only; it does not reproduce the record.
+
 | ID | Status | Partition | Topic and qualification | Disposition |
 |---|---|---|---|---|
 | B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | The semantic principle is decided; the concrete implementation ID algorithm remains a candidate. | `INDEX_ONLY` |
@@ -122,6 +124,8 @@ The semantic boundary remains a candidate/recommended direction. Production cryp
 
 ## 4. B-class Fact/Claim identity record
 
+Source record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`. This section indexes that record's identity status and qualifications only.
+
 | ID | Status | Partition | Topic and qualification | Disposition |
 |---|---|---|---|---|
 | B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim identity record. Option A remains a candidate and has not become a decided, accepted, or frozen pattern. C2/Option B is no longer the current B-preferred candidate; this record does not constitute a new ruling on its formal supersession. | `INDEX_ONLY` |
@@ -140,14 +144,16 @@ No Fact/Claim schema freeze is authorized by this register. The Fact/Claim ident
 
 ## 5. C-class decision records
 
+Source record: `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`. This section indexes `C-DEC-001` through `C-DEC-006` and their statuses only.
+
 | ID | Status | Partition | Topic and qualification | Disposition |
 |---|---|---|---|---|
-| C-DEC-001 | `DECIDED` | C | Agent Runtime is outside the Brain authority boundary. | `INDEX_ONLY` |
+| C-DEC-001 | `DECIDED` | C | Agent Runtime is outside Brain's canonical domain authority boundary. | `INDEX_ONLY` |
 | C-DEC-002 | `DECIDED (B epistemic distinctions + C boundary); OPEN (exact pipeline)` | C | Model output is untrusted candidate data. Generation does not establish truth, verification, or canonical status; validation/provenance and D/E rules remain mandatory, while the exact pipeline remains open. | `INDEX_ONLY` |
 | C-DEC-003 | `CANDIDATE (exact joint adoption OPEN)` | C | Preserve the C Provider Handoff Outcome algebra: `HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`; exact joint adoption remains open. | `INDEX_ONLY` |
 | C-DEC-004 | `CANDIDATE` | C | Layered Provider Capability Registry remains a candidate and is not an approved implementation contract. | `INDEX_ONLY` |
 | C-DEC-005 | `CANDIDATE (A topology remains unapproved)` | C | Modular Integration Layer, not distributed services; A topology approval remains outstanding. | `INDEX_ONLY` |
-| C-DEC-006 | `CANDIDATE` | C | Use OTel trace context for causal observability; trace context does not confer audit authority or transfer I's audit or authorization authority. | `INDEX_ONLY` |
+| C-DEC-006 | `CANDIDATE` | C | Use OTel/W3C trace context for causal observability; audit and authorization evidence remain under I. | `INDEX_ONLY` |
 
 ### 5.1 Phase 1 Owner rulings (2026-12-01)
 
@@ -181,7 +187,7 @@ C-DEC-004 proposes a layered Provider Capability Registry. It is not an approved
 
 C-DEC-005 proposes a modular integration layer in a local-first modular monolith. A topology approval remains absent.
 
-C-DEC-006 proposes W3C trace context for causal observability. It does not transfer audit or authorization authority from I.
+C-DEC-006 proposes OTel/W3C trace context for causal observability; audit and authorization evidence remain under I.
 
 The following remain open in the source record:
 
@@ -196,14 +202,14 @@ The following remain open in the source record:
 
 Section 15 of `technology-architecture-blueprint.md` requires the following ADRs to be created after Owner review. This register records only the identifiers, topics, initial recommendations, and blueprint statuses. These ADRs do not currently exist, have no ADR bodies, and have not undergone Owner review.
 
-The blueprint source cited in this section is pinned to commit `40afc35eb83761aa0f64dac893198bb064542a49`; the Git blob SHA-1 for `13-engineering-decisions/technology-architecture-blueprint.md` at that commit is `19c469475875afcd9c32038ce037f697a5ee359e`. The cited locations are §15, the initial-recommendation table at lines 643–660, and the Fact/Claim restriction at line 91. This pin identifies the immutable source used by this register; it does not change the meaning or authority of that source text.
+The blueprint source cited in this section is pinned to commit `40afc35eb83761aa0f64dac893198bb064542a49`; the Git blob SHA-1 for `13-engineering-decisions/technology-architecture-blueprint.md` at that commit is `19c469475875afcd9c32038ce037f697a5ee359e`. The cited locations are §15, the initial-recommendation table at lines 643–660, and the Fact/Claim restriction at line 91. This pin identifies the immutable source used by this register; it does not change the meaning or authority of that source text. Reproduction: `git rev-parse 40afc35eb83761aa0f64dac893198bb064542a49:13-engineering-decisions/technology-architecture-blueprint.md` must return the blob SHA-1 above.
 
 For each row, `NOT_CREATED` means only that the corresponding ADR record has not yet been created. It does not mean that the ADR has been approved, that a decision has been made or frozen, or that any initial recommendation listed below has become a formal architecture decision. Initial recommendations and statuses are recorded only as stated in the blueprint's lines 643–660; no recommendation is inferred where the blueprint does not provide one.
 
 | ID | Status | Partition | Topic and qualification (blueprint initial recommendation and status) | Disposition |
 |---|---|---|---|---|
 | ADR-TEC-001 | `NOT_CREATED` | `13-engineering-decisions/` | Primary transactional database and transaction model. Corresponding initial recommendations: SQLite + WAL for single-node prototype, status `CANDIDATE / TO_VALIDATE`; PostgreSQL evolution path for multi-writer/remote database, status `CANDIDATE`. These are blueprint initial recommendations, not decisions in a created ADR. | `INDEX_ONLY` |
-| ADR-TEC-002 | `NOT_CREATED` | `13-engineering-decisions/` | Canonical persistence, event/outbox, and blob storage layout. Corresponding initial recommendations: content-addressed local filesystem plus metadata, status `RECOMMENDED`; versioned SQL migrations and compatibility checks, status `RECOMMENDED`; transactional outbox plus durable DB-backed workers initially, status `CANDIDATE`. | `INDEX_ONLY` |
+| ADR-TEC-002 | `NOT_CREATED` | `13-engineering-decisions/` | Canonical persistence, event/outbox, and blob storage layout. Corresponding initial recommendations: content-addressed local filesystem plus metadata, status `RECOMMENDED`; versioned SQL migrations and compatibility checks, status `RECOMMENDED`; transactional outbox plus durable DB-backed workers initially, status `CANDIDATE`. Blueprint line 90 separately records that the D/E/Storage atomic producer-admission, fence-installation, dependency-registration, and publication contract remains `OPEN` pending implementable operation semantics and tests; that item is not an initial recommendation for this ADR. | `INDEX_ONLY` |
 | ADR-TEC-003 | `NOT_CREATED` | `13-engineering-decisions/` | Lexical search engine selection. Corresponding initial recommendation: FTS5 first; Tantivy comparison, status `DECIDED / FROZEN`. This status qualification is limited to the blueprint table entry and does not mean this register has created an ADR body. | `INDEX_ONLY` |
 | ADR-TEC-004 | `NOT_CREATED` | `13-engineering-decisions/` | Vector index and hybrid retrieval architecture. Corresponding initial recommendation: embedded ANN (e.g. usearch) versus sqlite-vec, status `OPEN`. | `INDEX_ONLY` |
 | ADR-TEC-005 | `NOT_CREATED` | `13-engineering-decisions/` | Embedding and reranker inference backend. The blueprint's initial-recommendation table provides a recommendation only for the Embedding inference item: ONNX Runtime where compatible artifacts exist, status `CANDIDATE`. The blueprint provides no separate initial recommendation for the reranker inference backend; this register does not add or infer one. | `INDEX_ONLY` |
diff --git a/13-engineering-decisions/decision-register.md b/13-engineering-decisions/decision-register.md
index 0745d6a59b..3c3bcba259 100644
--- a/13-engineering-decisions/decision-register.md
+++ b/13-engineering-decisions/decision-register.md
@@ -55,6 +55,8 @@ document_metadata:
 
 ## 3. B 类决策记录
 
+来源记录：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`。本节仅索引该记录中的 `B-DEC-001` 至 `B-DEC-012` 及其状态，不复制正文。
+
 | 标识 | 状态 | 分区 | 主题与限定 | 处置 |
 |---|---|---|---|---|
 | B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | 语义原则已经决定；具体实现 ID 算法仍为候选。 | `INDEX_ONLY` |
@@ -122,6 +124,8 @@ B 的委派技术批准包含明确限定。Storage v3.2.11 尚未获得联合
 
 ## 4. B 类 Fact/Claim 身份记录
 
+来源记录：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`。本节仅索引该记录的身份状态与限定。
+
 | 标识 | 状态 | 分区 | 主题与限定 | 处置 |
 |---|---|---|---|---|
 | B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim 身份记录。Option A 仍是候选方案，尚未成为已决定、已接受或已冻结的模式。C2/Option B 不再作为当前 B 优先候选；该记录不构成对其正式取代关系的新增裁决。 | `INDEX_ONLY` |
@@ -140,14 +144,16 @@ B 的委派技术批准包含明确限定。Storage v3.2.11 尚未获得联合
 
 ## 5. C 类决策记录
 
+来源记录：`13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`。本节仅索引该记录中的 `C-DEC-001` 至 `C-DEC-006` 及其状态。
+
 | 标识 | 状态 | 分区 | 主题与限定 | 处置 |
 |---|---|---|---|---|
-| C-DEC-001 | `DECIDED` | C | Agent Runtime 位于 Brain 权限边界之外。 | `INDEX_ONLY` |
+| C-DEC-001 | `DECIDED` | C | Agent Runtime 位于 Brain 规范域权威边界之外。 | `INDEX_ONLY` |
 | C-DEC-002 | `DECIDED (B epistemic distinctions + C boundary); OPEN (exact pipeline)` | C | 模型输出是不可信的候选数据。生成本身不建立真实性、验证结果或规范性状态；验证/来源信息及 D/E 规则仍为强制要求，精确处理流水线仍未解决。 | `INDEX_ONLY` |
 | C-DEC-003 | `CANDIDATE (exact joint adoption OPEN)` | C | 保留 C Provider Handoff Outcome 五态代数：`HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN`、`IN_DOUBT`；精确联合采纳仍未解决。 | `INDEX_ONLY` |
 | C-DEC-004 | `CANDIDATE` | C | Layered Provider Capability Registry（分层 Provider Capability Registry）仍为候选方案，尚非已批准的实现契约。 | `INDEX_ONLY` |
 | C-DEC-005 | `CANDIDATE (A topology remains unapproved)` | C | Modular Integration Layer，而非分布式服务；A 的拓扑批准仍未完成。 | `INDEX_ONLY` |
-| C-DEC-006 | `CANDIDATE` | C | 使用 OTel trace context 进行因果可观测性追踪；该追踪上下文不构成审计权威，也不转移 I 的审计或授权权威。 | `INDEX_ONLY` |
+| C-DEC-006 | `CANDIDATE` | C | 使用 OTel/W3C trace context 进行因果可观测性追踪；审计与授权证据仍保留在 I 之下。 | `INDEX_ONLY` |
 
 ### 5.1 业主 Phase 1 裁决记录（2026-12-01）
 
@@ -167,7 +173,7 @@ B 的委派技术批准包含明确限定。Storage v3.2.11 尚未获得联合
 
 ### 5.2 限定语
 
-C-DEC-001 记录 Agent Runtime 位于 Brain 规范域权威之外这一边界原则。
+C-DEC-001 记录 Agent Runtime 位于 Brain 规范域权威边界之外这一边界原则。
 
 C-DEC-002 记录模型输出是不可信的候选数据；精确处理流水线仍未解决。
 
@@ -179,7 +185,7 @@ C-DEC-004 提出分层 Provider Capability Registry；它不是已批准的实
 
 C-DEC-005 提出 local-first modular monolith 中的模块化集成层；拓扑批准仍不存在。
 
-C-DEC-006 提出使用 W3C trace context 进行因果可观测性追踪；这不转移 I 的审计或授权权威。
+C-DEC-006 提出使用 OTel/W3C trace context 进行因果可观测性追踪；审计与授权证据仍保留在 I 之下。
 
 源记录中以下事项仍未解决：
 
@@ -194,14 +200,14 @@ C-DEC-006 提出使用 W3C trace context 进行因果可观测性追踪；这不
 
 蓝图 `technology-architecture-blueprint.md` 第 15 节要求在业主评审后创建以下 ADR。当前登记仅记录这些 ADR 的标识、蓝图所列主题、初始建议及蓝图状态；这些 ADR 当前尚不存在、尚无正文、未经业主评审。
 
-本节所引用的蓝图来源固定为 commit `40afc35eb83761aa0f64dac893198bb064542a49`，对应文件 `13-engineering-decisions/technology-architecture-blueprint.md` 的 Git blob SHA-1 为 `19c469475875afcd9c32038ce037f697a5ee359e`。引用位置为该文件 §15、初始建议表第 643–660 行，以及 Fact/Claim 限制第 91 行。上述 pin 用于标识本登记所依据的不可变来源，不改变来源文本的含义或权威性。
+本节所引用的蓝图来源固定为 commit `40afc35eb83761aa0f64dac893198bb064542a49`，对应文件 `13-engineering-decisions/technology-architecture-blueprint.md` 的 Git blob SHA-1 为 `19c469475875afcd9c32038ce037f697a5ee359e`。引用位置为该文件 §15、初始建议表第 643–660 行，以及 Fact/Claim 限制第 91 行。上述 pin 用于标识本登记所依据的不可变来源，不改变来源文本的含义或权威性。复算方式：`git rev-parse 40afc35eb83761aa0f64dac893198bb064542a49:13-engineering-decisions/technology-architecture-blueprint.md` 应返回上述 blob SHA-1。
 
 本节每行的 `NOT_CREATED` 只表示相应 ADR 记录尚未创建。它不表示该 ADR 已经批准、已形成决策、已冻结，或其中列出的初始建议已经成为正式架构要求。初始建议和状态仅按蓝图第 643–660 行所列内容登记；未提供对应初始建议的主题不作推断。
 
 | 标识 | 状态 | 分区 | 主题与限定（蓝图初始建议及状态） | 处置 |
 |---|---|---|---|---|
 | ADR-TEC-001 | `NOT_CREATED` | `13-engineering-decisions/` | Primary transactional database and transaction model。初始建议对应项：SQLite + WAL for single-node prototype，状态 `CANDIDATE / TO_VALIDATE`；PostgreSQL evolution path for multi-writer/remote database，状态 `CANDIDATE`。这些是蓝图初始建议，不是已创建 ADR 的决定。 | `INDEX_ONLY` |
-| ADR-TEC-002 | `NOT_CREATED` | `13-engineering-decisions/` | Canonical persistence, event/outbox, and blob storage layout。初始建议对应项：content-addressed local filesystem plus metadata，状态 `RECOMMENDED`；versioned SQL migrations and compatibility checks，状态 `RECOMMENDED`；transactional outbox plus durable DB-backed workers initially，状态 `CANDIDATE`。 | `INDEX_ONLY` |
+| ADR-TEC-002 | `NOT_CREATED` | `13-engineering-decisions/` | Canonical persistence, event/outbox, and blob storage layout。初始建议对应项：content-addressed local filesystem plus metadata，状态 `RECOMMENDED`；versioned SQL migrations and compatibility checks，状态 `RECOMMENDED`；transactional outbox plus durable DB-backed workers initially，状态 `CANDIDATE`。蓝图第 90 行另记：D/E/Storage 的原子 producer-admission、fence-installation、dependency-registration 与 publication 契约仍为 `OPEN`，待可实现的操作语义与测试；该项不是本 ADR 的初始建议。 | `INDEX_ONLY` |
 | ADR-TEC-003 | `NOT_CREATED` | `13-engineering-decisions/` | Lexical search engine selection。初始建议对应项：FTS5 first; Tantivy comparison，状态 `DECIDED / FROZEN`。该状态限定为蓝图表中该项的状态，不表示本登记表创建了 ADR 正文。 | `INDEX_ONLY` |
 | ADR-TEC-004 | `NOT_CREATED` | `13-engineering-decisions/` | Vector index and hybrid retrieval architecture。初始建议对应项：embedded ANN（例如 usearch）versus sqlite-vec，状态 `OPEN`。 | `INDEX_ONLY` |
 | ADR-TEC-005 | `NOT_CREATED` | `13-engineering-decisions/` | Embedding and reranker inference backend。蓝图初始建议表仅为 Embedding inference 单项提供建议：ONNX Runtime where compatible artifacts exist，状态 `CANDIDATE`。蓝图未为 reranker inference backend 提供独立初始建议，本登记不补写或推断。 | `INDEX_ONLY` |

```

## 当前文件全文（草稿态，head `aac965c265`）

### A. decision-register.md

```markdown
---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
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

# M17 — 工程决策登记表

## 1. 目的与使用规则

本登记表为 `13-engineering-decisions/` 中的工程决策记录提供导航和状态摘要。它用于帮助读者定位记录、理解其当前状态及识别尚未解决的限定条件。

本登记表是非规范性索引，不取代任何源记录，不独立批准决策，也不改变源记录的权威性。若登记表与源记录不一致，应以源记录为准，并通过独立变更修正登记表。

本登记表新增的核心 ADR 条目仅登记蓝图明确列出的待创建记录及其当前不存在状态。登记这些标识不等于创建 ADR 正文、批准其中的任何方案，或替代蓝图要求的业主评审。

## 2. 状态词汇

| 状态值 | 含义 |
|---|---|
| `DECIDED` | 在该条记录明确限定的范围内，决定已经形成；不得将其扩大解释为未注明范围的实现批准。 |
| `RECOMMENDED` | 已提出建议，但建议本身不等同于正式批准或规范性采纳。 |
| `CANDIDATE` | 仍在评估或等待验证的候选方案，尚不能视为已采纳设计。 |
| `BLOCKED` | 因缺少必要证据、评审、接受或其他前置条件，相关事项尚不能完成。 |
| `OPEN` | 该问题仍未解决，尚无足够依据作出最终决定。 |
| `SUPERSEDED` | 已由明确的后续记录取代；历史记录仍可为审计和追踪目的保留。 |
| `WITHDRAWN` | 已撤回，不应再作为当前建议或有效决定使用。 |
| `OUT_OF_SCOPE` | 不属于该记录或本分区当前明确界定的范围。 |
| `NOT_CREATED` | 仅表示计划登记的记录尚未创建：当前没有该 ADR 的正文，也没有可供登记的 ADR 决策内容。它是记录存在性状态，不是决策成熟度状态，不表示方案已提出、评审、批准或冻结。 |

`NOT_CREATED` 与既有状态的关系：

- `NOT_CREATED` 不替代、升级或重新解释 `DECIDED`、`RECOMMENDED`、`CANDIDATE`、`BLOCKED`、`OPEN`、`SUPERSEDED`、`WITHDRAWN` 或 `OUT_OF_SCOPE`。
- `BLOCKED` 描述已有事项因前置条件而不能完成；`OPEN` 描述已有问题尚未解决；`CANDIDATE` 描述已有候选方案。它们均不能准确表达 ADR 正文尚不存在这一记录事实。
- `NOT_CREATED` 只应用于蓝图明确要求在业主评审后创建、但当前尚不存在的 ADR 条目。待创建 ADR 的初始建议仍按蓝图原文单独限定，不因登记而变成 ADR 的正式决定。
- `NOT_CREATED` 不表示创建工作已经获得批准或排期，也不代表任何业主已完成评审。

一条记录可以同时包含多个状态限定。例如，某项语义原则可能已经 `DECIDED`，但其实现算法仍为 `CANDIDATE`，或某项跨分区契约仍然 `BLOCKED`。这些限定必须完整保留，不得简化成单一的已完成状态。

## 3. B 类决策记录

来源记录：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`。本节仅索引该记录中的 `B-DEC-001` 至 `B-DEC-012` 及其状态，不复制正文。

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | 语义原则已经决定；具体实现 ID 算法仍为候选。 | `INDEX_ONLY` |
| B-DEC-002 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚未形成可视为已采纳的最终结论。 | `INDEX_ONLY` |
| B-DEC-003 | `DECIDED` | B | 该记录所明确限定的决策范围内已形成决定。 | `INDEX_ONLY` |
| B-DEC-004 | `BLOCKED` | B | 相关事项仍受前置条件限制，不能视为已完成决定或实施批准。 | `INDEX_ONLY` |
| B-DEC-005 | `DECIDED (semantic distinctions); OPEN (identity granularity)` | B | Source、Evidence 与 Provenance 的语义区分已经决定；每条 Source/Provenance 边的独立身份粒度仍未解决。 | `INDEX_ONLY` |
| B-DEC-006 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚待进一步验证或评审。 | `INDEX_ONLY` |
| B-DEC-007 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` |
| B-DEC-008 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` |
| B-DEC-009 | `DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract)` | B | 语义区分已经决定；精确的 Applied/JF-10 契约仍受阻塞。 | `INDEX_ONLY` |
| B-DEC-010 | `DECIDED (semantic split); OPEN (global completion and physical proof)` | B | Forget、Forgotten、Deleted 与 Purged 的语义区分已经决定；全局完成状态及物理清除证据仍未解决。 | `INDEX_ONLY` |
| B-DEC-011 | `DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence)` | B | B 委派的 L1/L2 语义边界已经决定；联合 Storage 接受、重新进行 A 评审及 L4 证据仍是阻塞条件。 | `INDEX_ONLY` |
| B-DEC-012 | `CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress)` | B | 语义边界仍处于候选/建议状态；生产级密码学、信任与入口条件仍受阻塞。 | `INDEX_ONLY` |

### 3.1 限定语

**B-DEC-001**

语义原则已经在源记录中决定。具体实现 ID 算法仍为候选。

**B-DEC-002**

类型化引用区分被提议用于规范性采纳。现有委派技术证据不构成新的 B 业主接受。

**B-DEC-003**

认识状态与生命周期的分离已经在源记录中决定。

**B-DEC-004**

Fact/Claim 身份仍受阻塞。当前 B 优先的 Option A 是候选方案，不是已批准架构；正式 Architecture Governance 批准仍不存在。

**B-DEC-005**

Source、Evidence 与 Provenance 之间的区分已经决定。每条 Source/Provenance 边的独立身份粒度仍未解决。

**B-DEC-006**

时间区分作为建议保留。精确 schema 及其权威性仍未解决。

**B-DEC-007**

该建议不是对通用 Event Sourcing 架构的正式批准。

**B-DEC-008**

该建议不构成对图数据库或本体的批准。

**B-DEC-009**

语义区分已在源记录中决定。精确的 Applied/JF-10 契约仍受阻塞。

**B-DEC-010**

Forget、Forgotten、Deleted 与 Purged 之间的语义区分已经决定。全局完成状态及物理 purge 证据仍未解决。

**B-DEC-011**

B 的委派技术批准包含明确限定。Storage v3.2.11 尚未获得联合接受或冻结；仍需要新的 A 评审和 L4 证据。

**B-DEC-012**

语义边界仍是候选/建议方向。生产级密码学、信任与入口条件仍受阻塞。

## 4. B 类 Fact/Claim 身份记录

来源记录：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`。本节仅索引该记录的身份状态与限定。

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim 身份记录。Option A 仍是候选方案，尚未成为已决定、已接受或已冻结的模式。C2/Option B 不再作为当前 B 优先候选；该记录不构成对其正式取代关系的新增裁决。 | `INDEX_ONLY` |

### 4.1 限定语

源记录状态为：

`DECISION REQUEST / CANDIDATE — NOT DECIDED, NOT ACCEPTED, NOT SCHEMA-FROZEN`。

当前建议为 Option A——独立的 Fact attestation object 与 Claim proposition thread。该建议状态为 `CANDIDATE / NOT APPROVED`。

历史建议为 C2 / Option B——Fact as a qualified Claim。其仅在“当前 B 优先候选”这一范围内被标记为 `SUPERSEDED`，不表示整个 ADR 已被取代。

本登记表不授权任何 Fact/Claim schema freeze。Fact/Claim 身份记录仍为 `BLOCKED`；本节新增的核心 ADR 登记不改变该状态或其限定。

## 5. C 类决策记录

来源记录：`13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`。本节仅索引该记录中的 `C-DEC-001` 至 `C-DEC-006` 及其状态。

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| C-DEC-001 | `DECIDED` | C | Agent Runtime 位于 Brain 规范域权威边界之外。 | `INDEX_ONLY` |
| C-DEC-002 | `DECIDED (B epistemic distinctions + C boundary); OPEN (exact pipeline)` | C | 模型输出是不可信的候选数据。生成本身不建立真实性、验证结果或规范性状态；验证/来源信息及 D/E 规则仍为强制要求，精确处理流水线仍未解决。 | `INDEX_ONLY` |
| C-DEC-003 | `CANDIDATE (exact joint adoption OPEN)` | C | 保留 C Provider Handoff Outcome 五态代数：`HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN`、`IN_DOUBT`；精确联合采纳仍未解决。 | `INDEX_ONLY` |
| C-DEC-004 | `CANDIDATE` | C | Layered Provider Capability Registry（分层 Provider Capability Registry）仍为候选方案，尚非已批准的实现契约。 | `INDEX_ONLY` |
| C-DEC-005 | `CANDIDATE (A topology remains unapproved)` | C | Modular Integration Layer，而非分布式服务；A 的拓扑批准仍未完成。 | `INDEX_ONLY` |
| C-DEC-006 | `CANDIDATE` | C | 使用 OTel/W3C trace context 进行因果可观测性追踪；审计与授权证据仍保留在 I 之下。 | `INDEX_ONLY` |

### 5.1 业主 Phase 1 裁决记录（2026-12-01）

以下五条记录登记业主已作出的范围限定决定。登记表只索引这些决定，不扩张其适用范围，也不证明实现或验证已经完成。

| 标识 | 状态 | 分区 | 决定、范围限定与证据锚点 | Phase | 复核条件 | 处置 |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED` | C / Architecture | 保留现有 14 个物理 Cargo crate，不作破坏性合并；按四个逻辑支柱映射至 12 个职责 crate，并将 `crates/brain-cli` 单列为 `E2E-VS-01` 垂直切片总装入口。逻辑支柱仅是文档/架构口径单位，物理 crate 仍是编译与依赖单位。当前 `crates/` 有 14 个物理 crate 目录；`Cargo.toml` 有 15 个 workspace members，即 14 个 `crates/*` crate 加 1 个 `benchmarks/brain-bench`。workspace member 数与物理 crate 目录数不是同一统计口径。证据锚点：`ARCHITECTURE_ROADMAP.md`；`#1988`、`#2001`、`#2043`。 | Phase 1 | 复核物理 crate 目录数为 14、Cargo workspace members 为 15，且路线图映射与 workspace 清单一致；任何拓扑变更须另行裁决。 | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` 是 Phase 1 唯一 `DECIDED` 协议基线。范围仅覆盖 Phase 1 协议冻结与一致性判断，不表示超出该版本的协议能力已被采纳。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 1 | 复核协议门禁、基线引用及相关文档均指向 BMCP `1.2.17`；协议基线变更须形成新的明确业主决定。 | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` 中超出 `1.2.17` 的特性统一归为 Phase 2 演进项，不得作为 Phase 1 冻结或合入的阻塞条件。此决定仅调整阶段归属，不预先批准任何 `1.3.0` 特性的最终设计。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 2 | 复核 Phase 1 文档、门禁及验收条件未将 `1.3.0` 特性列为前置要求；Phase 2 特性须另行评审和决定。 | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED` | C / Security & Identity | Phase 1 禁止静默 reinstatement。任何恢复必须以带新 provenance 的新 Revision/Claim 追加，保持 append-only；`ActorRef`、`ScopeRef` 与单调 `Epoch` 以 `crates/memory-domain` 和 `crates/memory-authorization` 已合入的强类型为权威基准。范围不包括外部联邦或密钥轮换的详细方案。证据锚点：`#2022`；`crates/memory-domain`；`crates/memory-authorization`。 | Phase 1 | 复核撤销后恢复路径不会重活化或改写原 Revision/Claim，且身份、Scope、Epoch 使用上述强类型；联邦与密钥轮换另按 Phase 2 复核。 | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | Storage 权威 | D 是唯一逻辑 Fence/Cursor 签发者。本地 SQLite AUTOINCREMENT 序列、隐式 rowid 及其他 Storage 本地单调计数器不得形成竞争性的逻辑签发权威。Storage 只持久化并执行 D 签发的值。FTS5 仍是 external-content index 候选方案，在全部强制升格条件满足前保持 `TO_VALIDATE`。决策来源：Owner Ruling 2026-12-01 §4；权威契约记录：`storage-physical-consistency-contract.md` §6.4 Entry 1 和 Entry 2。历史引用：#2022。实现证据独立跟踪，不得从本决策记录或其历史引用推断实现符合性。 | 架构治理 | 适用的检查点与证据要求仍须独立满足；FTS5 升格要求全部强制条件通过。 | Owner 裁决引用；不构成独立实现或证据接受。 |

**INDEX_ONLY 权威与证据说明**

`INDEX_ONLY` 记录仅作为导航引用，不构成独立 Owner 裁决。必须区分权威决策来源与实现/证据引用。历史 Issue 或 PR 引用不得被表述为后续 Owner 裁决的来源。`INDEX_ONLY` 记录不构成实现符合性、检查点闭合或证据接受的证明。

### 5.2 限定语

C-DEC-001 记录 Agent Runtime 位于 Brain 规范域权威边界之外这一边界原则。

C-DEC-002 记录模型输出是不可信的候选数据；精确处理流水线仍未解决。

C-DEC-003 保留五状态 Provider Handoff 候选：

`HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN` 和 `IN_DOUBT`。联合采纳仍未解决。

C-DEC-004 提出分层 Provider Capability Registry；它不是已批准的实现契约。

C-DEC-005 提出 local-first modular monolith 中的模块化集成层；拓扑批准仍不存在。

C-DEC-006 提出使用 OTel/W3C trace context 进行因果可观测性追踪；审计与授权证据仍保留在 I 之下。

源记录中以下事项仍未解决：

- C crypto profile 与 I trust profile 注册。
- H 1.2.15 validator/CI 与 Storage successor bundle。
- G Applied exact predicate 与端到端接受。
- I tool permission/capability policy。
- Provider API version 与 SDK/license pins。
- Runtime repository 与承担责任的 engineering owner。

## 6. 核心架构 ADR 登记

蓝图 `technology-architecture-blueprint.md` 第 15 节要求在业主评审后创建以下 ADR。当前登记仅记录这些 ADR 的标识、蓝图所列主题、初始建议及蓝图状态；这些 ADR 当前尚不存在、尚无正文、未经业主评审。

本节所引用的蓝图来源固定为 commit `40afc35eb83761aa0f64dac893198bb064542a49`，对应文件 `13-engineering-decisions/technology-architecture-blueprint.md` 的 Git blob SHA-1 为 `19c469475875afcd9c32038ce037f697a5ee359e`。引用位置为该文件 §15、初始建议表第 643–660 行，以及 Fact/Claim 限制第 91 行。上述 pin 用于标识本登记所依据的不可变来源，不改变来源文本的含义或权威性。复算方式：`git rev-parse 40afc35eb83761aa0f64dac893198bb064542a49:13-engineering-decisions/technology-architecture-blueprint.md` 应返回上述 blob SHA-1。

本节每行的 `NOT_CREATED` 只表示相应 ADR 记录尚未创建。它不表示该 ADR 已经批准、已形成决策、已冻结，或其中列出的初始建议已经成为正式架构要求。初始建议和状态仅按蓝图第 643–660 行所列内容登记；未提供对应初始建议的主题不作推断。

| 标识 | 状态 | 分区 | 主题与限定（蓝图初始建议及状态） | 处置 |
|---|---|---|---|---|
| ADR-TEC-001 | `NOT_CREATED` | `13-engineering-decisions/` | Primary transactional database and transaction model。初始建议对应项：SQLite + WAL for single-node prototype，状态 `CANDIDATE / TO_VALIDATE`；PostgreSQL evolution path for multi-writer/remote database，状态 `CANDIDATE`。这些是蓝图初始建议，不是已创建 ADR 的决定。 | `INDEX_ONLY` |
| ADR-TEC-002 | `NOT_CREATED` | `13-engineering-decisions/` | Canonical persistence, event/outbox, and blob storage layout。初始建议对应项：content-addressed local filesystem plus metadata，状态 `RECOMMENDED`；versioned SQL migrations and compatibility checks，状态 `RECOMMENDED`；transactional outbox plus durable DB-backed workers initially，状态 `CANDIDATE`。蓝图第 90 行另记：D/E/Storage 的原子 producer-admission、fence-installation、dependency-registration 与 publication 契约仍为 `OPEN`，待可实现的操作语义与测试；该项不是本 ADR 的初始建议。 | `INDEX_ONLY` |
| ADR-TEC-003 | `NOT_CREATED` | `13-engineering-decisions/` | Lexical search engine selection。初始建议对应项：FTS5 first; Tantivy comparison，状态 `DECIDED / FROZEN`。该状态限定为蓝图表中该项的状态，不表示本登记表创建了 ADR 正文。 | `INDEX_ONLY` |
| ADR-TEC-004 | `NOT_CREATED` | `13-engineering-decisions/` | Vector index and hybrid retrieval architecture。初始建议对应项：embedded ANN（例如 usearch）versus sqlite-vec，状态 `OPEN`。 | `INDEX_ONLY` |
| ADR-TEC-005 | `NOT_CREATED` | `13-engineering-decisions/` | Embedding and reranker inference backend。蓝图初始建议表仅为 Embedding inference 单项提供建议：ONNX Runtime where compatible artifacts exist，状态 `CANDIDATE`。蓝图未为 reranker inference backend 提供独立初始建议，本登记不补写或推断。 | `INDEX_ONLY` |
| ADR-TEC-006 | `NOT_CREATED` | `13-engineering-decisions/` | Local generative inference backend and GPU scheduling。初始建议对应项：llama.cpp-compatible backend，状态 `CANDIDATE`。 | `INDEX_ONLY` |
| ADR-TEC-007 | `NOT_CREATED` | `13-engineering-decisions/` | BMCP encoding, transport, and schema compatibility。初始建议对应项：JSON initial candidate; binary alternative retained，状态 `OPEN / H-owned`；HTTP/local IPC adapter abstraction，状态 `OPEN / H-owned`。 | `INDEX_ONLY` |
| ADR-TEC-008 | `NOT_CREATED` | `13-engineering-decisions/` | Observability, audit, and diagnostics stack。蓝图初始建议表仅为 Observability 单项提供建议：tracing + metrics facade; OpenTelemetry/Prometheus exporters，状态 `RECOMMENDED`。蓝图未为 audit 或 diagnostics 提供独立初始建议，本登记不补写或推断。 | `INDEX_ONLY` |
| ADR-TEC-009 | `NOT_CREATED` | `13-engineering-decisions/` | Local deployment, process boundaries, and upgrade model。初始建议对应项：local modular monolith + optional inference worker，状态 `CANDIDATE`。 | `INDEX_ONLY` |
| ADR-TEC-010 | `NOT_CREATED` | `13-engineering-decisions/` | Backup, restore, encryption, and key management。蓝图初始建议表提供了相关 secrets/crypto 项：OS key store where available; vetted crypto libraries，状态 `OPEN / I-owned`。该初始建议仅覆盖蓝图明确列出的 secrets/crypto 内容；该表未提供独立的 backup/restore 初始建议，本登记不补写或推断。 | `INDEX_ONLY` |

**核心 ADR 的登记边界**

1. 蓝图第 15 节的原文要求是业主评审后创建 ADR；本节据此将十个标识登记为 `NOT_CREATED`，而不是将它们登记为已存在的决策记录。
2. 蓝图第 643–660 行提供的初始建议及状态只作为主题限定信息。`DECIDED`、`FROZEN`、`RECOMMENDED`、`CANDIDATE`、`OPEN` 及其责任归属均按蓝图原有范围保留，不因本登记而扩张。
3. 登记表不创建十份 ADR 正文，不替代业主评审，不授予批准或冻结效力，也不将任何初始建议转化为规范性决定。
4. `ADR-TEC-010` 对应的蓝图初始建议表没有给出独立的 backup/restore 建议；本登记只保留其明确给出的 secrets/crypto 初始建议，不推断备份或恢复方案。
5. 本节不改变 B 的 Fact/Claim 身份记录状态。`B-ADR-FACT-CLAIM-001` 仍为 `BLOCKED`；蓝图第 91 行关于 Fact/Claim ADR 保持 `ADR-BLOCKED` 的限定继续有效：在其未解决选择确定前，不得冻结依赖该选择的 schema 或 wire field。

## 7. 跨分区 ADR 索引

以下条目属于 `14-ai-development/adr/` 分区。本表仅提供跨分区导航，不修改其正文、状态或治理效力。

| 标识 | 状态 | 所属分区 | 主题 | 处置 |
|---|---|---|---|---|
| ADR-RUN-001 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-002 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-003 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-004 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |

### 7.1 原始状态保留

ADR-RUN-001：

`PROPOSED — decision pending Owner, I/security and independent review`。

ADR-RUN-002：

`PROPOSED — decision pending`。

ADR-RUN-003：

`PROPOSED — decision pending`。

ADR-RUN-004：

`DRAFT — no independent Owner approval recorded`。

登记表对这四条记录使用的 `CANDIDATE` 是规范化索引分类，不改变其原始批准状态。

ADR-RUN-004 保留其现有 Draft metadata 和 Candidate canonical status。

本登记表不批准任何 RUN 决策。

## 8. 阅读与解释限制

1. 本登记表中的状态是源记录状态的摘要，不是独立的批准或裁决。
2. `DECIDED` 只适用于其所在行明确写出的决定范围。
3. 同一行中的 `CANDIDATE`、`RECOMMENDED`、`OPEN` 或 `BLOCKED` 限定不得因存在局部 `DECIDED` 而被省略。
4. `NOT_CREATED` 仅说明 ADR 正文尚不存在，不表示其内容已被决定、批准或冻结。
5. `INDEX_ONLY` 表示本登记表仅提供导航，不表示源文件已被修改、批准或重新分类。
6. 对于跨分区 ADR，应以 `14-ai-development/adr/` 中的源记录及其治理流程为准。
7. 如源记录发生变化，应通过独立变更同步更新本登记表，并保持中英文版本的行序、标识和状态限定一致。

## 9. 当前登记结论

本登记表记录了 B 类、Fact/Claim、C 类、蓝图要求创建但尚未创建的核心架构 ADR，以及跨分区 ADR 的导航信息。各项决定仍受其行内限定约束。

十个核心架构 ADR 当前均为 `NOT_CREATED`：尚无正文，未经业主评审。本登记不构成创建、批准或冻结。

本登记表不提升候选方案或建议的权威性，不将阻塞事项视为已完成，也不对任何源记录建立新的取代关系。

```

### B. decision-register.en.md

```markdown
---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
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

# M17 — Engineering Decision Register

## 1. Purpose and interpretation

This register provides navigation and status summaries for engineering decision records under `13-engineering-decisions/`. It helps readers locate records, understand their current status, and identify unresolved qualifications.

This register is a non-normative index. It does not replace any source record, independently approve a decision, or change the authority of a source record. If this register conflicts with a source record, the source record prevails; the register must be corrected through a separate change.

The core ADR entries added here record only the planned records explicitly listed by the blueprint and their current non-existence. Registering these identifiers does not create ADR bodies, approve any proposal, or replace the Owner review required by the blueprint.

## 2. Status vocabulary

| Status | Meaning |
|---|---|
| `DECIDED` | A decision has been made within the scope expressly qualified in that record; it must not be expanded into implementation approval beyond that scope. |
| `RECOMMENDED` | A recommendation has been made, but the recommendation itself is not formal approval or normative adoption. |
| `CANDIDATE` | An option remains under evaluation or awaits validation and must not be treated as an adopted design. |
| `BLOCKED` | The matter cannot be closed because necessary evidence, review, acceptance, or another prerequisite is missing. |
| `OPEN` | The question remains unresolved and there is insufficient basis for a final decision. |
| `SUPERSEDED` | An explicit later record has replaced it; the historical record may remain for audit and traceability. |
| `WITHDRAWN` | It has been withdrawn and must no longer be used as a current recommendation or effective decision. |
| `OUT_OF_SCOPE` | It is outside the scope expressly defined for that record or this partition. |
| `NOT_CREATED` | Indicates only that a planned record has not yet been created: no ADR body or ADR decision content currently exists for it. This is a record-existence status, not a decision-maturity status; it does not mean that a proposal has been made, reviewed, approved, or frozen. |

Relationship of `NOT_CREATED` to the existing status vocabulary:

- `NOT_CREATED` does not replace, upgrade, or reinterpret `DECIDED`, `RECOMMENDED`, `CANDIDATE`, `BLOCKED`, `OPEN`, `SUPERSEDED`, `WITHDRAWN`, or `OUT_OF_SCOPE`.
- `BLOCKED` describes an existing matter that cannot be completed because a prerequisite is missing; `OPEN` describes an existing unresolved question; `CANDIDATE` describes an existing candidate option. None accurately describes the fact that an ADR body does not yet exist.
- `NOT_CREATED` applies only to ADR entries that the blueprint explicitly requires to be created after Owner review but that do not currently exist. Any initial recommendation for such an ADR remains qualified by the blueprint and does not become a formal decision of the ADR through registration.
- `NOT_CREATED` does not mean that creation has been approved or scheduled, nor that any Owner review has been completed.

A record may contain multiple status qualifications. For example, a semantic principle may be `DECIDED` while its implementation algorithm remains `CANDIDATE`, or a cross-partition contract may remain `BLOCKED`. These qualifications must be preserved and must not be collapsed into a single completed status.

## 3. B-class decision records

Source record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`. This section indexes `B-DEC-001` through `B-DEC-012` and their statuses only; it does not reproduce the record.

| ID | Status | Partition | Topic and qualification | Disposition |
|---|---|---|---|---|
| B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | The semantic principle is decided; the concrete implementation ID algorithm remains a candidate. | `INDEX_ONLY` |
| B-DEC-002 | `CANDIDATE` | B | The decision topic remains a candidate and has not reached a final conclusion that can be treated as adopted. | `INDEX_ONLY` |
| B-DEC-003 | `DECIDED` | B | A decision has been made within the decision scope expressly qualified by the record. | `INDEX_ONLY` |
| B-DEC-004 | `BLOCKED` | B | The matter remains subject to prerequisites and must not be treated as a completed decision or implementation approval. | `INDEX_ONLY` |
| B-DEC-005 | `DECIDED (semantic distinctions); OPEN (identity granularity)` | B | The semantic distinctions among Source, Evidence, and Provenance are decided; the independent identity granularity of each Source/Provenance edge remains unresolved. | `INDEX_ONLY` |
| B-DEC-006 | `CANDIDATE` | B | The decision topic remains a candidate and awaits further validation or review. | `INDEX_ONLY` |
| B-DEC-007 | `RECOMMENDED` | B | The record makes a recommendation; the recommendation is not formal approval or normative adoption. | `INDEX_ONLY` |
| B-DEC-008 | `RECOMMENDED` | B | The record makes a recommendation; the recommendation is not formal approval or normative adoption. | `INDEX_ONLY` |
| B-DEC-009 | `DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract)` | B | The semantic distinctions are decided; the exact Applied/JF-10 contract remains blocked. | `INDEX_ONLY` |
| B-DEC-010 | `DECIDED (semantic split); OPEN (global completion and physical proof)` | B | The semantic distinctions among Forget, Forgotten, Deleted, and Purged are decided; global completion status and physical purge evidence remain unresolved. | `INDEX_ONLY` |
| B-DEC-011 | `DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence)` | B | The B-delegated L1/L2 semantic boundary is decided; joint Storage acceptance, a fresh A review, and L4 evidence remain blocking conditions. | `INDEX_ONLY` |
| B-DEC-012 | `CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress)` | B | The semantic boundary remains a candidate/recommended direction; production cryptography, trust, and ingress conditions remain blocked. | `INDEX_ONLY` |

### 3.1 Qualifications

**B-DEC-001**

The semantic principle is decided in the source record. The concrete implementation ID algorithm remains a candidate.

**B-DEC-002**

Typed reference distinctions are proposed for canonical adoption. Existing delegated technical evidence does not establish new B Owner acceptance.

**B-DEC-003**

The separation of epistemic status from lifecycle is decided in the source.

**B-DEC-004**

Fact/Claim identity remains blocked. The current B-preferred Option A is a candidate, not an approved architecture. Formal Architecture Governance approval remains absent.

**B-DEC-005**

The distinction between Source, Evidence, and Provenance is decided. The independent identity granularity of every Source/Provenance edge remains open.

**B-DEC-006**

Temporal distinctions are retained as a recommendation. The exact schema and its authority remain open.

**B-DEC-007**

The recommendation is not a formally approved universal Event Sourcing architecture.

**B-DEC-008**

The recommendation is not approval of a graph database or ontology.

**B-DEC-009**

Semantic distinctions are decided in the source record. The exact Applied/JF-10 contract remains blocked.

**B-DEC-010**

The semantic distinction between Forget, Forgotten, Deleted, and Purged is decided. Global completion and physical purge evidence remain open.

**B-DEC-011**

B's delegated technical approval contains explicit clarifications. Storage v3.2.11 has not been jointly accepted or frozen. Fresh A review and L4 evidence remain required.

**B-DEC-012**

The semantic boundary remains a candidate/recommended direction. Production crypto, trust, and ingress remain blocked.

## 4. B-class Fact/Claim identity record

Source record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`. This section indexes that record's identity status and qualifications only.

| ID | Status | Partition | Topic and qualification | Disposition |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim identity record. Option A remains a candidate and has not become a decided, accepted, or frozen pattern. C2/Option B is no longer the current B-preferred candidate; this record does not constitute a new ruling on its formal supersession. | `INDEX_ONLY` |

### 4.1 Qualifications

The recorded source status is:

`DECISION REQUEST / CANDIDATE — NOT DECIDED, NOT ACCEPTED, NOT SCHEMA-FROZEN`.

The current recommendation is Option A — a separate Fact attestation object and Claim proposition thread. Its recommendation status is `CANDIDATE / NOT APPROVED`.

The historical recommendation is C2 / Option B — Fact as a qualified Claim. Its `SUPERSEDED` relationship applies only to its status as the current B-preferred candidate; it does not mean that the entire ADR is superseded.

No Fact/Claim schema freeze is authorized by this register. The Fact/Claim identity record remains `BLOCKED`; registration of the core ADRs in this section does not change that status or its qualifications.

## 5. C-class decision records

Source record: `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`. This section indexes `C-DEC-001` through `C-DEC-006` and their statuses only.

| ID | Status | Partition | Topic and qualification | Disposition |
|---|---|---|---|---|
| C-DEC-001 | `DECIDED` | C | Agent Runtime is outside Brain's canonical domain authority boundary. | `INDEX_ONLY` |
| C-DEC-002 | `DECIDED (B epistemic distinctions + C boundary); OPEN (exact pipeline)` | C | Model output is untrusted candidate data. Generation does not establish truth, verification, or canonical status; validation/provenance and D/E rules remain mandatory, while the exact pipeline remains open. | `INDEX_ONLY` |
| C-DEC-003 | `CANDIDATE (exact joint adoption OPEN)` | C | Preserve the C Provider Handoff Outcome algebra: `HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`; exact joint adoption remains open. | `INDEX_ONLY` |
| C-DEC-004 | `CANDIDATE` | C | Layered Provider Capability Registry remains a candidate and is not an approved implementation contract. | `INDEX_ONLY` |
| C-DEC-005 | `CANDIDATE (A topology remains unapproved)` | C | Modular Integration Layer, not distributed services; A topology approval remains outstanding. | `INDEX_ONLY` |
| C-DEC-006 | `CANDIDATE` | C | Use OTel/W3C trace context for causal observability; audit and authorization evidence remain under I. | `INDEX_ONLY` |

### 5.1 Phase 1 Owner rulings (2026-12-01)

The following five records index explicit Owner decisions with bounded scope. They do not enlarge the decisions beyond their stated scope and do not constitute evidence that implementation or validation has completed.

| ID | Status | Partition | Decision, scope qualification and evidence anchor | Phase | Review condition | Disposition |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED` | C / Architecture | Retain all existing 14 physical Cargo crates without destructive consolidation. Map the four logical pillars to the 12 responsibility crates and list `crates/brain-cli` separately as the `E2E-VS-01` vertical-slice assembly entry. Logical pillars are documentation/architecture-vocabulary units; physical crates remain compilation and dependency units. The current `crates/` directory contains 14 physical crates; `Cargo.toml` has 15 workspace members: 14 `crates/*` crates plus `benchmarks/brain-bench`. Workspace-member count and physical crate-directory count are distinct measures. Evidence: `ARCHITECTURE_ROADMAP.md`; `#1988`, `#2001`, `#2043`. | Phase 1 | Recheck that the physical crate-directory count is 14, Cargo workspace-member count is 15, and the roadmap mapping matches the workspace inventory; any topology change requires a separate ruling. | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` is the sole `DECIDED` protocol baseline for Phase 1. This decision governs Phase 1 protocol freeze and consistency; it does not adopt protocol capabilities beyond that version. Evidence: `#2062`, `#1999`, `#2022`. | Phase 1 | Recheck that protocol gates, baseline references, and related documents point to BMCP `1.2.17`; changing the baseline requires a new explicit Owner decision. | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` features beyond `1.2.17` are classified as Phase 2 evolution items and MUST NOT block Phase 1 freeze or integration. This changes phase assignment only; it does not pre-approve the final design of any `1.3.0` feature. Evidence: `#2062`, `#1999`, `#2022`. | Phase 2 | Recheck that Phase 1 documents, gates, and acceptance criteria do not make `1.3.0` features prerequisites; Phase 2 features require separate review and decision. | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED` | C / Security & Identity | Silent reinstatement is prohibited in Phase 1. Any restoration MUST be appended as a new Revision/Claim with new provenance, preserving append-only history. `ActorRef`, `ScopeRef`, and monotonic `Epoch` in the already-merged `crates/memory-domain` and `crates/memory-authorization` are the authoritative strong-type baseline. External federation and key-rotation details are excluded from this scope. Evidence: `#2022`; `crates/memory-domain`; `crates/memory-authorization`. | Phase 1 | Recheck that reinstatement cannot reactivate or rewrite the revoked Revision/Claim and that the stated strong types are used for identity, Scope, and Epoch; federation and key rotation are reviewed separately as Phase 2 work. | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | Storage authority | D is the sole logical Fence/Cursor issuer. Local SQLite AUTOINCREMENT sequences, implicit rowids, and other storage-local monotonic counters MUST NOT create competing logical issuance authority. Storage only persists and enforces D-issued values. FTS5 remains an external-content index candidate with `TO_VALIDATE` status until all mandatory promotion conditions pass. Decision source: Owner Ruling 2026-12-01 §4; authoritative contract records: `storage-physical-consistency-contract.md` §6.4 Entry 1 and Entry 2. Historical reference: #2022. Implementation evidence is tracked separately and must not be inferred from this decision record or its historical references. | Architecture governance | Applicable checkpoint and evidence requirements remain independently enforceable; FTS5 promotion requires all mandatory conditions to pass. | Owner ruling reference; no independent implementation or evidence acceptance. |

**INDEX_ONLY authority and evidence clarification**

`INDEX_ONLY` records are navigational references, not independent Owner rulings. The authoritative decision source and its implementation/evidence references MUST be distinguished. Historical issue or PR references MUST NOT be represented as the source of a later Owner ruling. An `INDEX_ONLY` record does not establish implementation conformance, checkpoint closure, or evidence acceptance.

### 5.2 Qualifications

C-DEC-001 records the boundary principle that Agent Runtime remains outside Brain's canonical domain authority.

C-DEC-002 records that model output is untrusted candidate data. The exact pipeline remains open.

C-DEC-003 retains a five-state Provider Handoff candidate:

`HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`.

Exact joint adoption remains open.

C-DEC-004 proposes a layered Provider Capability Registry. It is not an approved implementation contract.

C-DEC-005 proposes a modular integration layer in a local-first modular monolith. A topology approval remains absent.

C-DEC-006 proposes OTel/W3C trace context for causal observability; audit and authorization evidence remain under I.

The following remain open in the source record:

- C crypto profile and I trust profile registration.
- H 1.2.15 validator/CI and Storage successor bundle.
- G Applied exact predicate and end-to-end acceptance.
- I tool permission/capability policy.
- Provider API version and SDK/license pins.
- Runtime repository and accountable engineering owner.

## 6. Core architecture ADR register

Section 15 of `technology-architecture-blueprint.md` requires the following ADRs to be created after Owner review. This register records only the identifiers, topics, initial recommendations, and blueprint statuses. These ADRs do not currently exist, have no ADR bodies, and have not undergone Owner review.

The blueprint source cited in this section is pinned to commit `40afc35eb83761aa0f64dac893198bb064542a49`; the Git blob SHA-1 for `13-engineering-decisions/technology-architecture-blueprint.md` at that commit is `19c469475875afcd9c32038ce037f697a5ee359e`. The cited locations are §15, the initial-recommendation table at lines 643–660, and the Fact/Claim restriction at line 91. This pin identifies the immutable source used by this register; it does not change the meaning or authority of that source text. Reproduction: `git rev-parse 40afc35eb83761aa0f64dac893198bb064542a49:13-engineering-decisions/technology-architecture-blueprint.md` must return the blob SHA-1 above.

For each row, `NOT_CREATED` means only that the corresponding ADR record has not yet been created. It does not mean that the ADR has been approved, that a decision has been made or frozen, or that any initial recommendation listed below has become a formal architecture decision. Initial recommendations and statuses are recorded only as stated in the blueprint's lines 643–660; no recommendation is inferred where the blueprint does not provide one.

| ID | Status | Partition | Topic and qualification (blueprint initial recommendation and status) | Disposition |
|---|---|---|---|---|
| ADR-TEC-001 | `NOT_CREATED` | `13-engineering-decisions/` | Primary transactional database and transaction model. Corresponding initial recommendations: SQLite + WAL for single-node prototype, status `CANDIDATE / TO_VALIDATE`; PostgreSQL evolution path for multi-writer/remote database, status `CANDIDATE`. These are blueprint initial recommendations, not decisions in a created ADR. | `INDEX_ONLY` |
| ADR-TEC-002 | `NOT_CREATED` | `13-engineering-decisions/` | Canonical persistence, event/outbox, and blob storage layout. Corresponding initial recommendations: content-addressed local filesystem plus metadata, status `RECOMMENDED`; versioned SQL migrations and compatibility checks, status `RECOMMENDED`; transactional outbox plus durable DB-backed workers initially, status `CANDIDATE`. Blueprint line 90 separately records that the D/E/Storage atomic producer-admission, fence-installation, dependency-registration, and publication contract remains `OPEN` pending implementable operation semantics and tests; that item is not an initial recommendation for this ADR. | `INDEX_ONLY` |
| ADR-TEC-003 | `NOT_CREATED` | `13-engineering-decisions/` | Lexical search engine selection. Corresponding initial recommendation: FTS5 first; Tantivy comparison, status `DECIDED / FROZEN`. This status qualification is limited to the blueprint table entry and does not mean this register has created an ADR body. | `INDEX_ONLY` |
| ADR-TEC-004 | `NOT_CREATED` | `13-engineering-decisions/` | Vector index and hybrid retrieval architecture. Corresponding initial recommendation: embedded ANN (e.g. usearch) versus sqlite-vec, status `OPEN`. | `INDEX_ONLY` |
| ADR-TEC-005 | `NOT_CREATED` | `13-engineering-decisions/` | Embedding and reranker inference backend. The blueprint's initial-recommendation table provides a recommendation only for the Embedding inference item: ONNX Runtime where compatible artifacts exist, status `CANDIDATE`. The blueprint provides no separate initial recommendation for the reranker inference backend; this register does not add or infer one. | `INDEX_ONLY` |
| ADR-TEC-006 | `NOT_CREATED` | `13-engineering-decisions/` | Local generative inference backend and GPU scheduling. Corresponding initial recommendation: llama.cpp-compatible backend, status `CANDIDATE`. | `INDEX_ONLY` |
| ADR-TEC-007 | `NOT_CREATED` | `13-engineering-decisions/` | BMCP encoding, transport, and schema compatibility. Corresponding initial recommendations: JSON initial candidate; binary alternative retained, status `OPEN / H-owned`; HTTP/local IPC adapter abstraction, status `OPEN / H-owned`. | `INDEX_ONLY` |
| ADR-TEC-008 | `NOT_CREATED` | `13-engineering-decisions/` | Observability, audit, and diagnostics stack. The blueprint's initial-recommendation table provides a recommendation only for the Observability item: tracing + metrics facade; OpenTelemetry/Prometheus exporters, status `RECOMMENDED`. The blueprint provides no separate initial recommendation for audit or diagnostics; this register does not add or infer one. | `INDEX_ONLY` |
| ADR-TEC-009 | `NOT_CREATED` | `13-engineering-decisions/` | Local deployment, process boundaries, and upgrade model. Corresponding initial recommendation: local modular monolith + optional inference worker, status `CANDIDATE`. | `INDEX_ONLY` |
| ADR-TEC-010 | `NOT_CREATED` | `13-engineering-decisions/` | Backup, restore, encryption, and key management. The blueprint's initial-recommendation table includes a related secrets/crypto item: OS key store where available; vetted crypto libraries, status `OPEN / I-owned`. This initial recommendation covers only the secrets/crypto content expressly listed by the blueprint; the table provides no separate backup/restore initial recommendation, which this register does not invent or infer. | `INDEX_ONLY` |

**Core ADR registration boundaries**

1. Section 15 of the blueprint says that these ADRs are to be created after Owner review. Accordingly, this section registers the ten identifiers as `NOT_CREATED`, not as existing decision records.
2. Initial recommendations and statuses in lines 643–660 of the blueprint are recorded only as topic qualifications. `DECIDED`, `FROZEN`, `RECOMMENDED`, `CANDIDATE`, `OPEN`, and their ownership qualifications retain their original blueprint scope and are not expanded by this register.
3. This register does not create ten ADR bodies, replace Owner review, grant approval or freeze authority, or convert any initial recommendation into a normative decision.
4. The blueprint's initial-recommendation table provides no separate backup/restore recommendation for `ADR-TEC-010`. This register retains only the expressly listed secrets/crypto recommendation and does not infer a backup or restore design.
5. This section does not change the status of B's Fact/Claim identity record. `B-ADR-FACT-CLAIM-001` remains `BLOCKED`. The blueprint's line 91 qualification that the Fact/Claim ADR remains `ADR-BLOCKED` continues to apply: no schema or wire field depending on its unresolved choice may be frozen.

## 7. Cross-partition ADR index

The following entries belong to the `14-ai-development/adr/` partition. This table provides cross-partition navigation only; it does not modify their bodies, statuses, or governance effect.

| ID | Status | Owning partition | Topic | Disposition |
|---|---|---|---|---|
| ADR-RUN-001 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |
| ADR-RUN-002 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |
| ADR-RUN-003 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |
| ADR-RUN-004 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |

### 7.1 Original status preservation

ADR-RUN-001:

`PROPOSED — decision pending Owner, I/security and independent review`.

ADR-RUN-002:

`PROPOSED — decision pending`.

ADR-RUN-003:

`PROPOSED — decision pending`.

ADR-RUN-004:

`DRAFT — no independent Owner approval recorded`.

The register's `CANDIDATE` classification for these four entries is a normalized index classification, not a change to their original approval status.

ADR-RUN-004 retains its existing Draft metadata and Candidate canonical status.

No RUN decision is approved by this register.

## 8. Reading and interpretation limits

1. Statuses in this register summarize source-record statuses; they are not independent approvals or rulings.
2. `DECIDED` applies only to the decision scope expressly stated in its row.
3. `CANDIDATE`, `RECOMMENDED`, `OPEN`, or `BLOCKED` qualifications in the same row must not be omitted because a narrower aspect is `DECIDED`.
4. `NOT_CREATED` means only that the ADR body does not yet exist; it does not mean that its contents have been decided, approved, or frozen.
5. `INDEX_ONLY` means that this register provides navigation only; it does not mean that the source file has been modified, approved, or reclassified.
6. For cross-partition ADRs, the source records and their governance processes under `14-ai-development/adr/` prevail.
7. When a source record changes, this register must be updated through a separate change, preserving row order, identifiers, and status qualifications between the Chinese and English versions.

## 9. Current register conclusion

This register records navigation information for B-class decisions, the Fact/Claim identity record, C-class decisions, core architecture ADRs required by the blueprint but not yet created, and cross-partition ADRs. Each decision remains subject to its row-level qualifications.

All ten core architecture ADRs are currently `NOT_CREATED`: they have no ADR bodies and have not undergone Owner review. This register does not create, approve, or freeze them.

This register does not elevate the authority of candidates or recommendations, treat blocked matters as completed, or establish a new supersession relationship for any source record.

```

## 你要交付的内容（严格按顺序，不要寒暄）

### 1. 六问自检（逐条回答，附证据）
1) 解决了什么问题；2) 解决率是多少（分子/分母口径）；3) 实战与测试有没有进行（列出你实际运行的命令/读取的文件，或说明依据来源）；4) 引入了多少复杂度（新增行数、新增概念、新增交叉引用）；5) 复杂度如何解决、有没有可能有隐藏 bug（逐项列出风险与消除方式）；6) 是否所有新增逻辑都针对根因、具体明确且有具体价值。
若任何一问暴露异常，先给出异常处置，再做一轮复杂度降解，再进入定稿。

### 2. 逐条裁决
对 B-P1-01..04、C-P1-01..02 各给出：接受/部分接受/拒绝 + 一句理由 + 依据（源事实编号）。

### 3. 定稿补丁
只输出 `OLD` / `NEW` 代码块对（markdown 围栏），OLD 必须与我上面文件全文逐字一致（我会做精确字符串匹配，不一致就落不了盘）。中文、英文各一组。若你认为草稿已正确，就输出 `OLD` 与 `NEW` 完全相同的块并在裁决里说明「草稿可保留」。
要求：
- 不新增/删除表格行，不改变标识集合（37 个）与 `NOT_CREATED` 计数（19/19）；
- 不改变状态词集合；
- 不改 §5.2 之外的叙述段（除非裁决要求）；
- 不写「已运行/已合并」之类未发生的事。

### 4. 回归自检清单（定稿后应成立的不变量）
列出我会机械校验的项：标题 15/15 层级序列相等、标识集合相等、表格行 61/61、`NOT_CREATED` 19/19、双语章节数相等、无重复段落。
