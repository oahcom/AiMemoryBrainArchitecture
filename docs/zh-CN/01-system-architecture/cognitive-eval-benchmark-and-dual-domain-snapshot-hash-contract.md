---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md"
    en: "docs/en/01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md"
    zh-CN: null
---

# 认知记忆六维评测基准门禁、双域快照哈希与质量权威规范收口契约（CM13-06）

- 源规范：[源规范原文](../../../01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md)
- Source revision: fcb0bca8ab3837355948c462e2386da86748d4bb
- 对应英文：[Cognitive Memory Six-Dimension Evaluation Benchmark, Dual-Domain Snapshot Hash, and Quality Authority Closure Contract](../../en/01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md)

- **范围与非声明**：针对 Issue `#3346`（`CM13-06`，基线 `release/2026-12-11`，归属 `01-system-architecture` 伞形议题 `#1865` 下的 Stage 1 独立契约）的候选纯架构规范（`Under-Review`）。覆盖认知记忆评测基准、双域快照哈希规范化及顶层质量/权威收口规则。原 Rust 实现与评测代码已迁移至 `oahcom/AiMemoryBrain#25`；本规范不得（MUST NOT）修改运行时代码目录或 CI 脚本，亦不宣称已获 Owner 批准。
- **权威 Owner 与不变量**：主责 `Owner A`（系统架构、质量属性与治理），协责 `Owner F`（六维评测 Runner）、`Owner G`（`AID-2027-067` V1 哈希与草案归档）及 `META_GOV`（双语与元数据）。锚定 `I-05`、`I-06`、`I-08`、`I-14`、`I-15`、`I-19`、`I-20`、`I-22`、`I-23` 与 `I-24`。与 `PG1-06`（`#3328`）和 `SR15-05`（`#3339`，交叉引用 `QA-02` 延迟 SLO）零重叠；消费 `[CM13-04]` 的 `AbstentionEnvelope` 作为拒答评测目标。

## 1. 外部一手基准与统计协议

- **外部基准**：对齐 LoCoMo（Maharana et al., ACL '24, `arXiv:2402.17753`，32–35 会话 / 5 类 QA，人类 F1 = 87.9）、LongMemEval（Wu et al., ICLR '25, `arXiv:2410.10813`，500 题含 30 题 `_abs` 拒答，S ~115K / M ~1.5M tokens）、MemoryAgentBench（Hu et al., 2025, `arXiv:2507.05257`，Selective Forgetting 与测试时修订）、MemBench（Tan et al., ACL '25 Findings, `arXiv:2506.21605`，有效性×效率×容量）、BEIR（`arXiv:2104.08663`）与 MTEB（`arXiv:2210.07316`，BM25 零样本基线与双语泛化）及 IETF RFC 8785（JSON Canonicalization Scheme, JCS）。
- **评测协议（收口 `QA-01/04/05/06`）**：每次发布评测必须（MUST）在 `QA-05` 的 12–16 GB VRAM 硬件包络（`HW-LOCAL-12G`、`HW-LOCAL-16G`、`HW-LOCAL-UMA-24G`）内，采用固定 Judge 模型与题项级配对百分位 Bootstrap 95% CI（$N \ge 200$ 题、$B \ge 1000$ 次重采样），在相同题集上运行四档强制对照（`no-memory` / `bm25-retrieval` / `brain-retrieval-only` / `brain-full-stack`）。有界 `[0, 1]` 指标的百分点退化定义为 $\Delta = (\mu_{\text{base}} - \mu_{\text{cand}}) \times 100$。为确保跨语言比特级精确的配对 Bootstrap 可复现性，实现必须（MUST）初始化 **RFC 8439 ChaCha20**（20 轮）流密码：32 字节密钥为 `SHA-256(UTF8(dataset_version || ":" || baseline_id || ":" || dimension))`（按 RFC 8439 §2.3 解释为 8 个 32 位小端字）、12 字节全零 Nonce（`0x00 * 12`）、初始 32 位块计数器 `0`，加密全零明文并将连续 64 字节密钥流块按无符号 32 位小端整数（`u32_le`）消费。对每次重采样 $b \in \{1,\dots,B\}$ 连续推进且不重置计数器，采用无偏拒绝采样（`limit = floor(2^32 / N) * N`；接受 `r < limit` 并输出 `r mod N`）从 $\{0,\dots,N-1\}$ 有放回均匀抽取 $N$ 个题项索引，在完全相同的抽样索引向量上同时评估基线与候选以计算 $\Delta_b$，并基于升序排列的 $\{\Delta_b\}_{b=1}^B$ 按 Hyndman & Fan Type 7 线性插值法（$h = p(B-1)$，$p \in \{0.025, 0.975\}$）计算 2.5% 与 97.5% 分位数作为 `[delta_pp_lower, delta_pp_upper]`。对四个受回归门禁约束维度（$m = 4$：`recall`、`temporal`、`knowledge_update`、`abstention`），计算中心化双侧 Bootstrap p 值 $p_i = (1 + \sum_{b=1}^{B} \mathbb{I}(|\Delta_b - \bar{\Delta}| \ge |\hat{\Delta}|)) / (B + 1)$（$\hat{\Delta}$ 为全量题集观测退化，$\bar{\Delta} = \frac{1}{B}\sum_{b=1}^B \Delta_b$），对其升序排列 $p_{(1)} \le \dots \le p_{(m)}$ 应用 Holm-Bonferroni 逐步下降校正（$p_{\text{adj},(k)} = \min(1, \max_{j \le k}((m - j + 1) \cdot p_{(j)}))$）并持久化 `holm_p_adj`。CI 硬退化失败严格由 `delta_pp_upper` 超过第 2 节非劣效上限（召回 `> 1.5`；时序/更新/拒答 `> 2.0`）触发，而 `holm_p_adj < 0.05` 且 $\hat{\Delta} > 0$ 仅触发诊断性显著退化告警。`benchmarks/cognitive-eval/` 的 Runner 与夹具实现由下游 `oahcom/AiMemoryBrain#25` 依据本契约承接。

## 2. 认知记忆六维评测矩阵

全部六个维度必须（MUST）完成评测并附带 `aimba-eval-snapshot/jcs-v1` 摘要。任一零容忍硬门禁违背（`> 0%`）或 95% CI 退化超阈值必须（MUST）使 CI 失败。

| # | 维度 | 基准 / 夹具 | 零容忍硬门禁 | 回归与发布目标 |
|---|---|---|---|---|
| 1 | **长期多会话召回** | LoCoMo + LongMemEval_S + BEIR | 无（须 `>= BM25`） | CI 退化 `<= 1.5%`；发布 `Recall@5 >= 0.85`、`NDCG@10 >= 0.78` |
| 2 | **时序推理** | LoCoMo + LongMemEval_S + 三时态夹具 | 三时态混淆率 `= 0%` | CI 退化 `<= 2.0%`；发布准确率 `>= 0.72` |
| 3 | **知识更新与冲突修正** | MemoryAgentBench + LongMemEval | 冲突静默覆盖率 `= 0%`；Plan 误升格 Fact 率（`D1-01`）`= 0%` | CI 退化 `<= 2.0%`；发布 `Update Acc >= 0.80` |
| 4 | **拒答与反幻觉** | LongMemEval_S `_abs` + LoCoMo adversarial（`AbstentionEnvelope`） | 无依据命题率 `= 0%` | CI 退化 `<= 2.0%`；发布 `Abstention Acc >= 0.85` |
| 5 | **遗忘彻底性** | MemoryAgentBench Selective Forgetting + `ForgetFence` | Post-Forget 泄露 `= 0%`；跨 Scope 泄露 `= 0%`；Context Remove 误改 Canonical `= 0` | 100% 零残留擦除 |
| 6 | **Token-精度帕累托效率** | LongMemEval_S/M + MemBench | 禁止压缩来源链保留率 `< 100%` | 同等或更优准确率下 Prompt Token `<= 25%` Full-Context |

- **硬门禁可操作定义**：(a) **三时态混淆率** = 时序夹具中在有效时间与事务时间查询间误判过去/现在/未来时态的题项占比（分母为全部时序夹具题项）；(b) **冲突静默覆盖率** = 冲突更新题项中未写入冲突或替代记录即直接改写既有 Fact 的占比（分母为全部冲突更新题项）；(c) **Plan 误升格 Fact 率（`D1-01`）** = Plan 类型或未验证意图夹具题项在缺乏显式确认/证据下被升格写入 Canonical Fact 存储的占比（分母为全部 Plan 类型或未验证意图夹具题项；硬门禁 `= 0%`，违背计数 `= 0`）；(d) **无依据命题率** = `_abs`/对抗题项中未输出 `AbstentionEnvelope` 而断言无检索证据支撑结论的占比（分母为全部 `_abs`/对抗题项）；(e) **零残留擦除** = 触发 `ForgetFence` 后在全部活跃索引、缓存与工作集中命中次数为 0（且跨 Scope 泄露与 Context Remove 误改 Canonical 存储计数均为 0；分母分别为全部遗忘后探针、跨 Scope 探针与 Context Remove 探针）；(f) **压缩来源链保留率** = 保留有效父记忆 ID 的压缩摘要占比（分母为全部产出压缩摘要）。

## 3. 双域分离快照哈希契约

- **域 1 — 内部上下文快照（`ContextSnapshotCanonicalization-V1`）**：由 `Owner G`（`06-memory-context`、`AID-2027-067`）负责的二进制 SHA-256 规范化。V1 字节布局必须（MUST）严格冻结且零破坏性变更（未来演进仅使用显式 V2 槽位）。草案文件 `06-memory-context/zz-draft-snapshot-hash-canonicalization.{en,zh-CN}.md` 划归正式归档/作废，任何规范性文档不得（MUST NOT）引用。
- **域 2 — 跨语言评测与符合性（`aimba-eval-snapshot/jcs-v1`）**：面向 Rust/Python/Node 的跨语言确定性 JSON 哈希及 `08-bmcp-protocol/tests/conformance/` 必须（MUST）采用 `RFC8785-JCS-1.0`（IETF RFC 8785 JCS + SHA-256）。每份评测快照产物必须（MUST）为封闭顶层 JSON 对象（顶层与所有嵌套对象均声明 `additionalProperties: false`；未知键及 IEEE 754 `NaN`/`Infinity` 必须（MUST）失败封闭拒绝），并严格声明以下九个带类型字段：
  - `schema_id`（`"aimba-eval-snapshot/jcs-v1"`）、`canonicalization`（`"RFC8785-JCS-1.0"`）、`hash_algorithm`（`"SHA-256"`）、`judge_model_id`（非空字符串）、`dataset_version`（非空字符串）、`baseline_id`（枚举 `"no-memory" | "bm25-retrieval" | "brain-retrieval-only" | "brain-full-stack"`）、`digest_hex`（匹配 `^[0-9a-f]{64}$` 的 64 位小写十六进制字符串）；
  - `metrics`：仅含三个封闭子对象的封闭对象：`scores`（`{ "recall_at_5": [0,1], "ndcg_at_10": [0,1], "temporal_acc": [0,1], "update_acc": [0,1], "abstention_acc": [0,1], "forgetting_erasure_rate": [0,1], "pareto_prompt_token_ratio": [0,1] }`，全为有限数值）、`hard_gate_violations`（`{ "tense_confusion_count", "silent_conflict_overwrite_count", "plan_to_fact_mispromotion_count", "ungrounded_claim_count", "post_forget_leak_count", "cross_scope_leak_count", "context_remove_canonical_mutation_count", "compression_provenance_loss_count" }`，全为 `>= 0` 整数）与 `hard_gate_denominators`（`{ "temporal_items_count", "conflicting_update_items_count", "plan_or_unverified_intent_items_count", "abs_or_adversarial_items_count", "post_forget_probe_count", "cross_scope_probe_count", "context_remove_probe_count", "compressed_summary_count" }`，全为 `>= 1` 整数）；
  - `ci_95_bounds`：将四个受回归门禁约束维度（`recall`、`temporal`、`knowledge_update`、`abstention`）分别映射至封闭对象 `{ "delta_pp_lower": [-100,100] 数值, "delta_pp_upper": [-100,100] 数值, "holm_p_adj": [0,1] 数值, "n_items": int >= 200, "resamples": int >= 1000 }` 且满足 `delta_pp_lower <= delta_pp_upper`（百分点退化 $\Delta$ 的 95% 配对 Bootstrap CI 及 Holm-Bonferroni 校正双侧 p 值）。
- **精确摘要原像构造**：`digest_hex` 必须（MUST）按 `lowercase_hex(SHA-256(JCS_UTF8(artifact_without_digest_hex)))` 计算，其中 `artifact_without_digest_hex` 是在执行 RFC 8785 JCS 规范化与 UTF-8 编码前移除 `digest_hex` 键后的封闭 JSON 对象。校验器必须（MUST）剥离 `digest_hex`，对剩余 8 字段规范负载重算 JCS SHA-256 摘要，并在任何失配时失败封闭。
- **严格双域隔离**：消费方与 CI 校验器不得（MUST NOT）将域 1 二进制哈希与域 2 JCS 摘要交叉混用；任何跨域失配或缺失 `aimba-eval-snapshot/jcs-v1` 摘要必须（MUST）失败封闭。

## 4. 顶层权威与双语对等收口规则

为在 Stage 1 保持与全部在途 PR 零文件重叠（并避免既有根文档行号引用漂移），本契约固化以下权威收口规则，于 Issue `#3346` 追踪的零冲突 Stage 2 提交中落地至对应根文档（验收标准为所列根文档全部以零冲突通过 `GOV-DOC-001`、`GOV-DOC-002` 及 `check_source_revision_pointers.py`）：
- **`01-system-architecture/system-quality-attributes.md`**：元数据 `authority` 必须（MUST）收敛为 `Canonical` + `Normative`（消除 `Non-Canonical` + `Normative` 矛盾），同步收口 `evidence_verification` 备注与 `Approved` 状态冲突并对齐 EN/zh-CN 镜像。
- **`01-system-architecture/system-overview.md`**：必须（MUST）合并尾部重复章节、移除 `docs/en` §4.1 重复段落并补回 `docs/zh-CN` §2 `Owner D/I` 分工。
- **`ARCHITECTURE_ROADMAP.md`**：中文部分必须（MUST）补齐 §1.4 `A1-1 Fail-closed authority rules (FC-1..FC-4)` 译文，与英文编号 1-to-1 对齐。
- **`00-governance/architecture-invariants.md` 与 `context-implementation-coverage.zh-CN.md`**：收口 `evidence_verification` 备注与 `Approved` 冲突、处置仅镜像 `AID-2026-014` 章节，并恢复非空 `bilingual_counterpart` 双向指针。

## 5. 可证伪 CI 门禁

1. **`Gate-CM13-06-A`（六维认知回归门禁）**：三时态混淆、冲突静默覆盖、Plan 误升格 Fact（`D1-01`）、无依据命题、Post-Forget/跨 Scope 泄露、Context Remove 误改 Canonical 存储或压缩来源链丢失任一项 `> 0%`（或违背计数 `> 0`），或主维度 95% CI 退化超过第 2 节上限（召回 `delta_pp_upper > 1.5`；时序/更新/拒答 `delta_pp_upper > 2.0`），或缺失/失配 `aimba-eval-snapshot/jcs-v1` 摘要，必须（MUST）使 CI 失败。
2. **`Gate-CM13-06-B`（双域哈希隔离门禁）**：规范引用 `zz-draft-*`、未经授权改动冻结的 V1 二进制布局、`aimba-eval-snapshot/jcs-v1` 出现未知字段或模式违背、或混用 V1 二进制 SHA-256 与 `RFC8785-JCS-1.0`，必须（MUST）使 CI 失败。
3. **`Gate-CM13-06-C`（权威与双语节对等门禁）**：根文件出现 `Non-Canonical + Normative` 冲突、双语章节编号不对等（如 `ROADMAP` 漏 §1.4）或镜像 `Source revision` 滞后，必须（MUST）使 CI 失败（`I-23`/`I-24`）。
