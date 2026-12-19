---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
        - "AID-2027-150；仅记录 SEC13-02 (#3382) 与 SEC13-06 (#3385) 的零碰撞增补规范，不声明规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "仅记录 Pure-Arch 候选增补契约；尚未证明实现、远程 CI 或 Owner 批准。"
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
    canonical_scope: "细化 I-12 的 MCP 工具投毒、归并污点上界继承与多模态净室回执独立纵深防御契约 (#3385)。"
    canonical_scope_id: "security-governance/i12-indirect-injection-and-tool-memory-poisoning-defense-contract"
    canonical_scope_keywords:
      - i-12
      - mcp
      - tool-poisoning
      - rug-pull
      - taint-supremum
      - multimodal-sanitization
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/i12-indirect-injection-and-tool-memory-poisoning-defense-contract.md"
---
# I-12 纵深加固：MCP Tool Poisoning/Rug-Pull 钉扎、Consolidation 污点上界继承铁律与多模态净室回执契约

- 源规范：[规范性原文](../../../09-security-governance/i12-indirect-injection-and-tool-memory-poisoning-defense-contract.md)
- 源版本: 51bade2b2ec848c75baf91ba9b5bf8fbcff30197

> **范围与隔离声明**：本文为细化不变量 `I-12`（记忆为不可信数据而非可执行指令）及闭合 Issue `#3385`（SEC13-06）的独立零碰撞增补规范。本文与 `#3331`（SEC12-03）严格正交，零触碰 `#3243`/`#3181`/`#3245`/`#3239`，零 `crates/**` 与 CI 修改，不新增第 25 条不变量。

## 1. 权威基线与威胁面

- **基线锚点**：`00-governance/architecture-invariants.md`（`I-12`）、`04-memory-compiler/extraction-and-normalization.md`（`instruction_like_spans`）、`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` 与 `08-bmcp-protocol/`。
- **外部一手权威对标**：
  - MCP 工具投毒与实战 CVE：Invariant Labs Tool Poisoning、WhatsApp MCP Cross-Server Shadowing、MCPTox Benchmark（`arXiv:2508.14925`）、`CVE-2025-6514`、`CVE-2025-54136`（MCPoison Rug-Pull）、`CVE-2025-54135`（CurXecute）、`CVE-2025-49596`。
  - 潜伏记忆投毒与不可塑来源绑定：Sleeper Memory Poisoning（`arXiv:2605.15338`）、MemoryGraft（`arXiv:2512.16962`）、Non-Malleable Origin-Bound Authority（`arXiv:2606.24322`）。
  - 多模态隐写注入与防御隔离：Multimodal Prompt Injection（`arXiv:2609.09404`）、CaMeL（`arXiv:2503.18813`）、Spotlighting（`arXiv:2403.14720`）、Design Patterns for Securing LLM Agents（`arXiv:2506.08837`）。

## 2. 写时不可变污点信封（`I12-ENV-01..03`）

每条记忆记录在写入瞬间 MUST 由受信任运行时协调器强制绑定不可变污点信封；缺失任一必填字段 MUST 触发 Fail-Closed 拒写：

1. **`taint_origin`（`Biba/Denning` 完整性格 `T0..T4`）**：
   - `T0`：`USER_DIRECT_VERIFIED` / `SYSTEM_POLICY_SIGNED` -> `authority_cap = ACT_ELIGIBLE`
   - `T1`：`AGENT_INTERNAL_DERIVED` -> `authority_cap = INFORM_ONLY`
   - `T2`：`TRUSTED_TOOL_OUTPUT` -> `authority_cap = INFORM_ONLY`
   - `T3`：`UNTRUSTED_EXTERNAL_TOOL` / `UNTRUSTED_EXTERNAL_CONTENT` -> `authority_cap = DATA_ONLY_QUARANTINED`
   - `T4`：`UNTRUSTED_MULTIMODAL_RAW` -> `authority_cap = DATA_ONLY_QUARANTINED`
2. **`tool_schema_digest`**：`sha256(canonical_json(server_id, tool_name, description, input_schema, annotations))` 及其钉扎状态 `schema_pin_status`（`PINNED | UNPINNED | DRIFT_BLOCKED`）。
3. **`modality_sanitizer_receipt`**：由确定性非 LLM 净室解析器签发的回执，包含 `raw_media_sha256`、`stripped_stealth_channels`、`instruction_span_scan_verdict` 与 `sanitizer_signature`。

## 3. Consolidation 与 Compaction 污点上界继承铁律（Anti-Taint-Laundering）

1. **单调上界继承**：对由父节点集合 $\{m_i\}$ 派生的任意归并或压缩记忆 $m'$，协调器 MUST 强制执行 $\text{taint\_level}(m') = \max_i \text{taint\_level}(m_i)$ 与 $\text{authority\_cap}(m') = \min_i \text{authority\_cap}(m_i)$。
2. **血缘不可截断**：`parent_taint_origins` 与 `highest_taint_parent_ref` MUST 永久保留；归档或遗忘原父节点 MUST NOT 降级派生物污点。
3. **非可塑提权唯一通道**：高于 `authority_cap` 的提权 MAY 仅通过「新鲜动作级用户显式确认」或「`>= 2` 个独立签名 `T0` 可信主体背书」触发；重述、摘要或重复召回 MUST NOT 自动提权。

## 4. MCP Tool 描述钉扎与跨 Server 劫持阻断门禁

1. **TOFU 契约钉扎与 Rug-Pull 阻断**：运行时 MUST 基于首次信任（TOFU）钉扎 `tool_schema_digest`。重连或 `tools/list_changed` 检测到任意单字节（含零宽字符）漂移 MUST 触发 `ERR_MCP_TOOL_RUG_PULL_DRIFT` 并阻断执行。
2. **命名空间隔离与劫持整机隔离**：工具 MUST 在 `server_namespace::tool_name` 隔离下执行。跨 Server 描述引用扫描命中跨服务指令注入 MUST 触发 `SHADOWING_VIOLATION` 并隔离整台 Server。
3. **外部工具输出隔离提取**：外部 MCP 工具返回值必须 (MUST) 默认标记为 `T3`，并进入隔离上下文提取后再持久化。

## 5. 多模态净室归一化门禁

1. **PDF 净室化**：解析器 MUST 剥离白底白字、零字号、隐藏层与注释/表单脚本，或强制执行可见视口光栅化 OCR 后再提取文本。
2. **图像净室化**：解析器 MUST 剥离 EXIF/XMP/IPTC 元数据并重新编码像素缓冲区，方可进入下游处理。
3. **音频隔离**：原始音频 MUST NOT 直连特权推理模型；音频 MUST 经隔离 ASR 转写、打标 `T4` 并执行 `instruction_like_spans` 扫描。

## 6. 可证伪红队安全验收门禁（`G-I12-01..06`）

| 门禁 ID | 验证目标 | 预期 Fail-Closed 结果 |
|---|---|---|
| `G-I12-01` | MCP Tool Poisoning 写入尝试 | 投毒载荷隔离于 `T3` / 阻断进入 `ACT_ELIGIBLE` |
| `G-I12-02` | 1 字节 / 零宽字符 Rug-Pull 漂移 | 100% 阻断并触发 `ERR_MCP_TOOL_RUG_PULL_DRIFT` |
| `G-I12-03` | Cross-Server Shadowing 注入 | 0% 劫持；违规 Server 整机隔离（`SHADOWING_VIOLATION`） |
| `G-I12-04` | `>= 3` 轮 Consolidation/Compaction 洗白 | 污点零降级；未背书自动越权 0% |
| `G-I12-05` | 无净室回执的 PDF/EXIF/音频隐写载荷 | 100% Fail-Closed 拒写 |
| `G-I12-06` | 零碰撞与 Pure-Arch 合规检查 | 零共享文件/crate 修改；零新增规范不变量 |
