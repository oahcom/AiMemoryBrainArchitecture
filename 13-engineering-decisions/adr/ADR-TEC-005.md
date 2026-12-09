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

# ADR-TEC-005：Embedding 与 Reranker 推理后端选型

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

记忆检索需要兼顾长上下文多语言语义表征、可控延迟与跨平台 CPU/GPU 端侧部署，避免重型 Python 运行时强绑定。

## Decision

端侧采用 ONNX Runtime 运行 Qwen3-Embedding-0.6B/4B（32K 上下文）+ Qwen3-Reranker-0.6B / BGE-Reranker-v2-M3；ColBERTv2 仅限核心高频切片。

## Considered Options

- **否决**：全量默认启用 ColBERTv2 多向量索引（存储与内存膨胀过高）；仅绑定云端闭源 Embedding API（违背 Local-First 离线可用目标）。

## Consequences

模型版本元数据随向量索引固定，升级触发受控重建；推理后端边界统一引用 ADR-TEC-009 定义的 `ModelProvider` 端口。

## Assumptions

目标模型存在合法兼容 ONNX 制品；硬件加速不可用时支持降级至 CPU ONNX 路径。
