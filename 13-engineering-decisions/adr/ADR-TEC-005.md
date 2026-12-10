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

# ADR-TEC-005：Embedding、Reranker 与多模态双轨推理后端选型

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3345`（CM13-05）、`#3142`、`#1865`；登记表 §6（L224）
- **English Counterpart**：[ADR-TEC-005: Embedding, Reranker, and Multimodal Dual-Track Inference Backend Selection](ADR-TEC-005.en.md)

## Context

记忆检索需要兼顾长上下文多语言语义表征、图像与复杂视觉文档（PDF/图表）的跨模态检索、可控延迟以及 12–16 GB VRAM 端侧与本地生成模型（`ADR-TEC-006`）共存时的显存隔离。ONNX Runtime CUDA EP 默认 `gpu_mem_limit = SIZE_MAX` 且采用倍增扩容策略（`kNextPowerOfTwo`），若无显式限额将与 `llama.cpp` 争抢显存并触发必然 OOM；同时真实文档评测（UniDoc-Bench）证伪了「单一万能多模态向量空间」假设。

## Decision

建立三级本地嵌入/重排推理后端、显式显存隔离契约与文本+图像（T+I）双轨多模态路由架构，同时将 Reranker 显式登记为原蓝图之外的增补验收范围。

### 1. 三级推理后端与显存隔离硬契约（`Gate-CM13-05-B`）

| 档位 | 推理后端 | 平台探测序与硬性配置约束 | 适用定位 |
|---|---|---|---|
| **Tier 1（默认首选）** | **ONNX Runtime** | 按平台 EP 探测序初始化（CUDA → CoreML / DirectML → CPU）；**MUST** 显式设置 `gpu_mem_limit <= 2.5 GB`（12 GB VRAM 档收紧至 `<= 2.0 GB`，16 GB VRAM 档 `<= 2.5 GB`，严禁保留默认 `SIZE_MAX`）；**MUST** 设置 `arena_extend_strategy = kSameAsRequested`（禁用 `kNextPowerOfTwo`）；DirectML 路径限定 `opset <= 20` | 端侧主嵌入与轻量视觉编码、重排 |
| **Tier 2（纯 Rust 备选）** | **HuggingFace Candle** | 纯 Rust 嵌入式推理，零 C++ 运行时依赖，受同一 `ModelProvider` 内存与超时预算约束 | 无 C++ 运行时或受限构建环境下的受控降级 |
| **Tier 3（共享运行时回退）** | **`llama.cpp --embedding`** | 复用 `ADR-TEC-006` 隔离的 `inference-worker` 进程与显存预算，禁止绕过 VRAM 上限 | ONNX/Candle 均不可用时的最后兜底路径 |

### 2. 多模态 T+I 双轨路由架构（证伪单一万能向量空间）

依据 UniDoc-Bench（70,000 页真实 PDF 评测，T+I 双路融合 `68.4%` 优于单一统一多模态空间 `64.1%` 与纯文本 `65.3%`），采用显式分离的文本+图像（T+I）双轨路由：

1. **文本主索引轨**：默认运行 `Qwen3-Embedding-0.6B/4B`（32K 上下文），所有文本与受控派生转写/摘要向量独立绑定 `EmbeddingSpaceDescriptor`（详见 SR15-03 `#3337`）。
2. **图像跨模态旁路轨（SigLIP）**：采用轻量成对 Sigmoid 双塔编码器 **SigLIP**（ONNX 端侧运行）构建图像与图文跨模态旁路索引，不与纯文本主索引混算内积。
3. **复杂视觉文档按需轨（ColPali，强制 `>= 3x` Token Pooling）**：对富含排版/表格/图表的 PDF 文档按需启用 **ColPali** 晚交互多向量检索，**MUST 强制启用 `>= 3x` token pooling**（将原始每页 257.5 KB 体积削减 `66.7%` 并保留 `97.8%` 精度），严禁全量无池化落盘；ColBERTv2 仅限核心高频切片。

### 3. Reranker 增补验收范围登记（对齐 `decision-register.md` L224）

- 原技术蓝图未覆盖独立 Reranker 组件；本 ADR 将 `Qwen3-Reranker-0.6B` / `BGE-Reranker-v2-M3` 显式登记为**增补验收范围（Additive Scope）**。
- 在 Owner 冻结签批前，MUST 补齐目标硬件上的 **NDCG@10 实测收益与延迟开销报告**（`decision-register.md` L224 同步更新后置于 PR `#3379` 合并后执行，确保零碰撞）。

## Considered Options

- **否决**：单一万能多模态向量空间（UniDoc-Bench 实证精度低于 T+I 双轨融合，且跨模态维度/归一化耦合脆弱）。
- **否决**：保留 ONNX CUDA EP 默认 `gpu_mem_limit = SIZE_MAX` 与 `kNextPowerOfTwo`（与 `llama.cpp` 共存必触发 OOM）。
- **否决**：全量默认启用未池化 ColPali 或全量 ColBERTv2 多向量索引（存储与内存膨胀不可接受）。
- **否决**：仅绑定云端闭源 Embedding API（违背 Local-First 离线可用与 `I-13` 隐私边界）。

## Consequences

- 模型版本、维度与归一化元数据随向量索引固定，升级触发受控双空间迁移（SR15-03）；推理后端边界统一引用 `ADR-TEC-009` 定义的 `ModelProvider` 端口，严格遵守 `I-03`（模型无关）。
- 所有多模态原始 Blob 与派生文本/视觉嵌入均受 `I-12`（不可信数据）与 `I-20`（级联遗忘，零逻辑暴露窗口 B4）约束（详见 `02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md` §3.5.1/§3.6.1）。
- 严格遵守既有 24 条不变量（`I-01`–`I-24`），不新增任何新不变量。

## Assumptions

- 目标模型存在合法兼容 ONNX 制品，并在 CI 静态检查中校验 ONNX EP 显存限额非默认 `SIZE_MAX`（`Gate-CM13-05-B`）。
- 硬件加速不可用时支持受控降级至 CPU ONNX、Tier 2 Candle 或 Tier 3 `llama.cpp --embedding`。

## References

- [ONNX Runtime Execution Providers & CUDA EP Docs](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)
- [HuggingFace Candle](https://github.com/huggingface/candle)
- [Faysse et al. (2024), ColPali (arXiv:2407.01449)](https://arxiv.org/html/2407.01449v5)
- [Zhai et al. (ICCV '23 Oral), SigLIP (arXiv:2303.15343)](https://arxiv.org/abs/2303.15343)
- [UniDoc-Bench (arXiv:2510.03663)](https://arxiv.org/html/2510.03663v2)
- `13-engineering-decisions/adr/ADR-TEC-006.md`（12–16 GB VRAM 协同显存预算）
- `02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md`（§3.5.1/§3.6.1 多模态封装与 `I-20` 级联遗忘）
