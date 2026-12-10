---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  steward: "Architecture Governance & Memory Context Owner (Under-Review)"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Work Item AID-2027-175"
        - "Issue #3346"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "CM13-06 (#3346) 权威契约的中文信息镜像；待独立审查与 Owner 验收。"
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "CM13-06 认知记忆评测门禁与双域快照哈希契约中文信息镜像"
    canonical_scope_id: "memory-brain/cognitive-eval-and-dual-snapshot-hash-contract"
    canonical_scope_keywords:
      - "cognitive-eval"
      - "snapshot-hash"
      - "rfc8785-jcs"
      - "cm13-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/cognitive-eval-and-dual-snapshot-hash-contract.md"
    en: "docs/en/01-system-architecture/cognitive-eval-and-dual-snapshot-hash-contract.md"
    zh-CN: null
---
> **源文档**: [01-system-architecture/cognitive-eval-and-dual-snapshot-hash-contract.md](../../../01-system-architecture/cognitive-eval-and-dual-snapshot-hash-contract.md)
> **源版本**: `a0fe47ccd7a9bb0404065969d2d7e9524292d077`

# CM13-06：认知记忆六维评测基准门禁与双域快照哈希契约

## 1. 目的、范围与权威边界

本规范确立 **CM13-06**（Issue `#3346`）的 **Canonical / Normative** 架构契约，用于收口质量属性 `QA-01`、`QA-04`、`QA-05`（12–16 GB 显存本地优先部署包络）与 `QA-06`（评测可复现性），并定义双域快照哈希规范化契约。

- **Pure-Arch 边界**：本文档仅治理架构契约、评测不变量、规范化规则与可证伪门禁。`crates/memory-context` 中的 Rust 实现与评测运行器代码已移出至 `https://github.com/oahcom/AiMemoryBrain/issues/25`。
- **无重叠边界**：本契约与 `PG1-06`（`#3328`）及 `SR15-05`（`#3339`）零重叠。端到端延迟 SLO（`QA-02`）交叉引用 `#3339`。
- **上游契约依赖**：评测门禁必须 (MUST) 消费 `CM13-04` 的 `AbstentionEnvelope` 与 `ForgetFence` 语义，并必须 (MUST) 严格保持既有 24 条不变量（`I-05`、`I-06`、`I-08`、`I-14`、`I-15`、`I-19`、`I-20`、`I-22`、`I-23`、`I-24`）。
- **草案替代关系**：本契约替代 `06-memory-context/zz-draft-snapshot-hash-canonicalization.en.md` 与 `06-memory-context/zz-draft-snapshot-hash-canonicalization.zh-CN.md`。规范性文档严禁 (MUST NOT) 引用 `zz-draft-*` 作为权威来源。

## 2. Fail-Closed 权威与双语对等规则（FC-1 至 FC-4）

所有评测框架、快照校验器与治理检查均必须 (MUST) 执行以下 Fail-Closed 权威规则（`A1-1`）：

1. **FC-1（权威缺失或未验证）**：任何缺乏明确 `Canonical / Normative` 权威元数据或必要契约绑定的规范性产物均必须 (MUST) Fail-Closed。
2. **FC-2（陈旧或已替代产物）**：任何依赖已替代草案（`zz-draft-*`）或过期规范化方案的产物均必须 (MUST) 被拒绝。
3. **FC-3（域或范围不匹配）**：必须 (MUST) 阻断 `Non-Canonical + Normative` 元数据矛盾；`docs/en/` 与 `docs/zh-CN/` 下的双语镜像必须 (MUST) 保持为根目录 `Canonical` / `Normative` 源文档的 `Non-Canonical` / `Informative` 投影。
4. **FC-4（双语镜像对等与源版本新鲜度）**：根目录、`docs/en/` 与 `docs/zh-CN/` 文件必须 (MUST) 保持 1:1:1 标题树对等与 RFC 2119 关键词对等，且镜像必须 (MUST) 在 `源版本` 中锚定根目录文档的精确 Git Blob SHA。

## 3. 评测方法论与四路基线

为满足 `QA-06`（可复现性）与 `QA-05`（12–16 GB 显存本地优先包络），每次发布评测运行均必须 (MUST) 遵守以下协议：

- **固定 Judge 与确定性**：自动化裁判必须 (MUST) 锁定固定模型标识、提示词模板哈希、`temperature=0` 与确定性随机种子。
- **统计严谨性**：主指标必须 (MUST) 报告基于基线对比的 Bootstrap 95% 置信区间（`N >= 200`）与配对双侧显著性检验（`p < 0.05`）。
- **四路基线矩阵**：每套基准评测必须 (MUST) 在相同语料、查询与硬件预算下对比四种配置：
  1. **No-Memory LLM**：无外部记忆检索的无状态提示。
  2. **标准 BM25 / 向量分块 RAG**：无大脑生命周期或上下文编译器的扁平分块检索。
  3. **Brain Retrieval-Only**：仅启用 Memory Brain 检索，不启用上下文编译器、冲突修订或 `ForgetFence`。
  4. **Brain Full-Stack**：启用上下文编译器、`AbstentionEnvelope`、三时间态过滤与 `ForgetFence` 的完整 Memory Brain 流水线。

## 4. 六维认知记忆评测矩阵

发布候选版本必须 (MUST) 在以下全部六个维度接受评测。零容忍硬门禁必须 (MUST) 严格等于 `0%`（或 `0` 次变更），无任何例外。

| 维度 | 基准 / 夹具 | 硬门禁（零容忍） | 发布目标 |
| :--- | :--- | :--- | :--- |
| 1. 长程多会话召回 | LoCoMo、LongMemEval_S、BEIR、MTEB | 95% CI 下界回退 `<= 1.5%` 且 `>= BM25` | `Recall@5 >= 0.85`、`NDCG@10 >= 0.78` |
| 2. 时间推理 | LoCoMo、LongMemEval_S、三时间态夹具 | 三时间态（`valid_from`、`valid_until`、`ingested_at`）混淆率 `= 0%` | 时间准确率 `>= 0.72` |
| 3. 知识更新与冲突修订 | 冲突修订夹具 | 静默冲突覆盖 `= 0%`；Plan 升格为 Fact `= 0%` | `Update Acc >= 0.80` |
| 4. 拒答与防幻觉 | LongMemEval_S `_abs`、LoCoMo 对抗集 | 无依据命题率 `= 0%`（通过 `AbstentionEnvelope`） | `Abstention Acc >= 0.85` |
| 5. 选择性遗忘彻底性 | MemoryAgentBench Selective Forgetting、`ForgetFence` | Post-Forget 泄漏 `= 0%`；跨 Scope 泄漏 `= 0%`；Context Remove 变更 Canonical `= 0` | `100%` 栅栏强制执行 |
| 6. Token-准确率帕累托效率 | LongMemEval_S/M、MemBench | Prompt Token `<= 25%` Full-Context 且准确率持平或更高；压缩血缘保留率 `= 100%` | `QA-04` 帕累托前沿 |

- 任何主维度在 95% CI 下界的回退超过 `1.5%–2.0%` 时，必须 (MUST) 阻断发布晋级。
- 选择性遗忘评测必须 (MUST) 验证 Context Remove 操作绝不变更 Canonical 存储（`0` 次变更）。

## 5. 双域快照哈希规范化契约

为消除内部 Rust 存储摘要与跨语言评测快照之间的歧义，定义两个严格隔离的规范化域：

- **域 1 — 内部存储二进制快照哈希（`V1`）**：
  - 用于内部 Memory Brain 存储与上下文版本持久化。
  - 规范化必须 (MUST) 按强类型规范化 `entry_id` 排序序列化确定性二进制表示，并计算密码学 `SHA-256`。
  - 来自 `zz-draft-snapshot-hash-canonicalization` 的历史 `fnv1a64:` 摘要严禁 (MUST NOT) 用于密码学完整性或跨域校验。
- **域 2 — 跨语言评测快照哈希（`aimba-eval-snapshot/jcs-v1`）**：
  - 用于全部评测清单、基准快照及跨语言（`Rust` / `Python`）可复现性校验。
  - 规范化必须 (MUST) 对标准化评测载荷执行 `RFC8785-JCS-1.0`（JSON 规范化方案），计算 `SHA-256` 并附加前缀 `aimba-eval-snapshot/jcs-v1:`。
- **严格域隔离**：实现严禁 (MUST NOT) 混用、比较或替换域 1 二进制 `SHA-256` 摘要与域 2 `aimba-eval-snapshot/jcs-v1` 摘要。

## 6. 可证伪验收门禁

- **Gate-CM13-06-A（六维认知回归门禁）**：当且仅当全部零容忍硬门禁等于 `0%`（`0` 次变更）、无任何主维度回退超过 `1.5%–2.0%`（95% CI 下界）且每次运行均携带有效 `aimba-eval-snapshot/jcs-v1` 摘要时 PASS；否则 FAIL。
- **Gate-CM13-06-B（双域快照哈希规范化门禁）**：当且仅当域 1（`V1` 二进制 `SHA-256`）与域 2（`RFC8785-JCS-1.0` `aimba-eval-snapshot/jcs-v1`）生成确定性摘要且零跨域哈希混用时 PASS；否则 FAIL。
- **Gate-CM13-06-C（权威与双语章节对等门禁）**：当且仅当不存在 `Non-Canonical + Normative` 矛盾、不存在规范性引用 `zz-draft-*`、Root/EN/ZH 标题树与 RFC 2119 计数满足 1:1:1 对等且镜像 `源版本` 指针匹配根文档 Blob SHA 时 PASS；否则 FAIL。

## 7. 外部参考文献

- LoCoMo: [Evaluating Very Long-Term Conversational Memory of LLM Agents](https://arxiv.org/abs/2402.17753)
- LongMemEval: [Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813)
- MemoryAgentBench: [Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions](https://arxiv.org/abs/2507.05257)
- MemBench: [Towards More Comprehensive Evaluation on the Memory of LLM-based Agents](https://arxiv.org/abs/2506.21605)
- BEIR: [A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://arxiv.org/abs/2104.08663)
- MTEB: [Massive Text Embedding Benchmark](https://arxiv.org/abs/2210.07316)
- RFC 8785: [JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
