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

# ADR-TEC-006：本地生成与结构化抽取推理选型

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

记忆编译阶段的结构化抽取（实体/声明/证据）要求严格符合 Schema 约束，同时端侧显存受限于 12–16GB VRAM。

## Decision

端侧（12–16GB VRAM）采用 llama.cpp + GBNF：Qwen3-8B（Q4）可在 12GB+ VRAM 全 GPU 常驻；Qwen3-14B 仅在 16GB+ VRAM、Q4 量化且 KV cache 有界时可全 GPU 常驻。Qwen3-30B-A3B 不适用于 12–16GB 全 GPU 常驻，须 CPU/RAM 混合卸载（增加主机 RAM 与延迟）或 >=24GB VRAM；云端采用 vLLM + XGrammar/llguidance。

## Considered Options

- **否决**：无约束自由文本解析（高解析失败率与幻觉字段注入风险）；要求 >24GB VRAM 作为端侧最低门槛。

## Consequences

抽取结果始终是未验证候选，不得绕过编译域校验或权限门禁；运行时推理统一经 ADR-TEC-009 定义的 `ModelProvider` 端口。

## Assumptions

端侧可行性 MUST 在目标硬件上验证模型权重、KV cache 与运行时开销的总内存占用并完成延迟基准测试；两者均为 Owner 批准前置条件。
