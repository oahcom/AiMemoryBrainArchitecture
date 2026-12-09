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

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

记忆编译阶段的结构化抽取（实体/声明/证据）要求严格符合 Schema 约束，同时端侧显存受限于 12–16GB VRAM。

## Decision

端侧（12–16GB VRAM）采用 llama.cpp（GBNF 语法约束）：Qwen3-8B 可作为 12GB+ VRAM 全 GPU 常驻配置；Qwen3-14B 仅在 16GB+ VRAM、Q4 量化且 KV cache 有界时作为全 GPU 常驻配置。Qwen3-30B-A3B 不属于 12–16GB 全 GPU 常驻配置，须使用 CPU/RAM 混合卸载（承担更高主机 RAM 占用与延迟权衡）或 >=24GB VRAM 档位；云端锁定 vLLM（XGrammar / llguidance）。

## Considered Options

- **已选（端侧）**：`llama.cpp` + GBNF 语法约束 + `Qwen3-14B` / `Qwen3-30B-A3B` / `Qwen3-8B (Q4)`。
- **已选（云端）**：`vLLM` + `XGrammar` / `llguidance` 约束解码。
- **否决**：无约束自由文本解析（高解析失败率与幻觉字段注入风险）；要求 >24GB VRAM 作为端侧最低门槛。

## Consequences

语法约束显著降低结构化抽取格式错误，但抽取结果仍属待校验候选，绝不绕过编译域校验与权限门禁。

## Assumptions

端侧可行性 MUST 在目标硬件上验证：测量模型权重、KV cache 与运行时开销的总内存占用，并完成延迟基准测试；两者均为 Owner 批准前置条件。云端 vLLM 与端侧 llama.cpp 共享同一 `ModelProvider` 抽象。
