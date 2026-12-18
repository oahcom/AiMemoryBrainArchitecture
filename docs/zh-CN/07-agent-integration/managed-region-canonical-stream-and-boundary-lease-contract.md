---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md"
    en: "docs/en/07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md"
    zh-CN: null
---

- 源规范：[07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md](../../../07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md)
- 源版本：43a643bda35c481b80e55aace789af97fa071774

# 托管区域规范字节流（`v2-jcs-framed+sha-256`）、抗定界符逃逸隔离与边界租约契约（`PG4-03`）

- **跟踪 Issue**：`#3425`（`PG4-03`）
- **SSOT-2 Profile 裁决（`Issue #4243`）**：**CANDIDATE（Stage 1 / V2-JCS-Framed）**。本契约此前对 `agent-integration/managed-region/v1+sha-256` 的复用已被 **SUPERSEDED（取代）**；`07-agent-integration/applied-evidence-contract.md` §AE-02-01A 保留对 `agent-integration/managed-region/v1+sha-256` 的唯一排他性规范所有权。本 JCS 帧化候选 Profile 使用独立的 Profile ID `agent-integration/managed-region/v2-jcs-framed+sha-256`；跨 Profile 替换必须（MUST）Fail-Closed 拒绝（`UnknownProfile` / `REJECTED`）。
- **Stage 1 零碰撞交付**：独立规范契约，闭合 `07-agent-integration/inference-boundary-model.md` 的推理边界空洞（Stage 2 最小反链待重叠在途 PR 合入后补齐）。
- **关联不变量**：`I-07`、`I-12`、`I-13`、`I-16`、`I-23`、`I-24`。
- **责任人**：主责 `Owner C`（Agent Integration）；协审 `Owner I`（Security & Isolation）、`Owner H`（BMCP Protocol）。

## 1. 规范字节流（`agent-integration/managed-region/v2-jcs-framed+sha-256`）

1. **定长前缀二进制帧**：摘要计算阶段不依赖脆弱文本分隔符：
   `S = MAGIC_PREFIX("AIMBA-MR-V1\n", 12B) || HEADER_LEN_BE32 || HEADER_JCS_UTF8(RFC 8785) || CHUNK_COUNT_BE32 || CHUNK_FRAME[0..N-1]`。
2. **Header 必填字段（RFC 8785 JCS）**：
   - `schema_profile`：固定 `"agent-integration/managed-region/v2-jcs-framed+sha-256"`（此前 `"agent-integration/managed-region/v1+sha-256"` 字面量已按 Issue `#4243` **SUPERSEDED**）
   - `context_id`、`monotonic_context_version`（`uint64 >= 1`）、`scope`（`SESSION|TURN|TASK|SUBAGENT`）、`scope_id`
   - `content_classification`：**强制固定 `"DATA_ONLY"`**
   - `coverage`：`COMPLETE | PARTIAL_TRUNCATED`
   - `isolation_profile`：`STRUCTURED_SLOT | NONCE_FENCED_ESCAPED | DATAMARKED_ESCAPED`
3. **Chunk 帧**：按 `(chunk_order, chunk_id)` 升序排列，每帧编码为 `CHUNK_ID_LEN_BE32 || CHUNK_ID || SOURCE_REF_LEN_BE32 || SOURCE_REF || MEDIA_TYPE_LEN_BE32 || MEDIA_TYPE || PAYLOAD_LEN_BE32 || PAYLOAD_UTF8_BYTES`，禁止隐式换行符改写或隐式 Unicode 规范化（`NFC`/`NFD`/`NFKC`/`NFKD`，依据 Issue `#4243`）。
4. **摘要与 `Full Applied` 充要条件**：`managed_region_sha256 = "sha256:" || lowercase_hex(SHA-256(S))`；仅当摘要一致、版本号匹配且 `coverage == "COMPLETE"` 时方允许判定 `Full Applied`。
5. **跨 Provider 最小权限槽位映射**：

| Provider / 协议 | 允许写入的托管区域槽位 | 严禁写入的高权槽位（`I-12`） |
| :--- | :--- | :--- |
| OpenAI | 独立 `user` 或 `tool` 消息 | `system`、`developer` |
| Anthropic | 独立 `user` 内容块（`cache_control: ephemeral`） | 顶层 `system` |
| Gemini | 独立 `user` Part | `system_instruction` |
| MCP Sampling | 独立 `user` 消息 | `systemPrompt` |

## 2. 三层抗定界符逃逸与缓存友好隔离（`I-12`）

1. **入口硬门禁**：`content_classification != "DATA_ONLY"` 一律 Fail-Closed 拒收；静态指令层级固定为 `System > Developer > User > Managed-Region(DATA_ONLY)`。
2. **投影解耦隔离**：
   - 优先使用 `STRUCTURED_SLOT`。
   - 文本回退 `NONCE_FENCED_ESCAPED` 使用 `>= 128 bit` CSPRNG `boundary_nonce`（**不进入** `managed_region_sha256` 以防击穿前缀缓存），并在投影前确定性转义闭合标签、Nonce 子串及保留角色控制符（如 `<|system|>`）。
   - 高敏外部来源支持 `DATAMARKED_ESCAPED`（Spotlighting）。
3. **出口工具权限兜底**：任何高风险工具调用或状态写入严禁仅凭托管区域文本授权。

## 3. 边界租约与超时对账状态机（`I-16`）

- **租约记录**：包含 `delivery_id`、`context_id`、`monotonic_context_version`、`managed_region_sha256`、`issued_at_ms`、`delivery_lease_ttl_ms`（`> 0` 且有上界）、`lease_expires_at_ms` 及 `boundary_state ∈ {PENDING_INFLIGHT, PENDING_UNKNOWN, APPLIED_VERIFIED, REJECTED_EXPLICIT, SUPERSEDED, EXPIRED_UNAPPLIED}`。
- **三条状态机铁律**：
  1. 传输超时或断连**只能**迁移至 `PENDING_UNKNOWN`，严禁直接判定为 `APPLIED_VERIFIED` 或 `REJECTED_EXPLICIT`。
  2. 同 `context_id` 签发更高版本 `v_new > v_old` 时，所有 `v_old` 的 `PENDING_*` 自动原子迁移为 `SUPERSEDED`；`v_ack < high_watermark_version` 的迟到回执必须（MUST）被 Fencing 隔离，禁止修改当前 head、`Applied` 投影或更新尝试状态，必须（MUST）先作为不可变原始审计记录追加留存（严禁静默丢弃），且仅当经认证的事件时间/序列与权威因果顺序证明其发生于失效之前时方可认定为有效历史 `Applied` 证据（否则按 `context-versioning.md` §14.2 `CV-47` 必须保留 `Unknown`）。
  3. `PENDING_UNKNOWN` 按 `(delivery_id, context_id, monotonic_context_version, managed_region_sha256)` 幂等对账，超过 `lease_expires_at_ms` 必收敛至 `{APPLIED_VERIFIED, SUPERSEDED, EXPIRED_UNAPPLIED}` 之一。

## 4. 可证伪验收门禁（`GATE-INT-INF-01..06`）

- `GATE-INT-INF-01`：不同 JSON 键序与不同 Provider Adapter 生成的 `S` 及 `managed_region_sha256` 逐 bit 一致；`coverage != COMPLETE` 禁止判定 `Full Applied`。
- `GATE-INT-INF-02`：槽位映射矩阵严禁任意 Provider 写入 `system`/`developer`/`system_instruction`/`systemPrompt` 或放行非 `DATA_ONLY` 分类（`I-12`）。
- `GATE-INT-INF-03`：注入闭合标签、`boundary_nonce` 与 `<|system|>` 对抗样例时，100% 确定性转义或 Fail-Closed 拒收（`I-12`）。
- `GATE-INT-INF-04`：轮换传输层 `boundary_nonce` 不改变 `managed_region_sha256`。
- `GATE-INT-INF-05`：模拟超时/断连 100% 进入 `PENDING_UNKNOWN`，且超期必收敛至三态终局之一。
- `GATE-INT-INF-06`：`v_new > v_old` 签发后旧 `PENDING_*` 自动 `SUPERSEDED` 且零迟到覆盖（`I-16`）；同变更集双语 100% 对等（`I-23`/`I-24`）。

## 5. 一手规范参考

- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [The Instruction Hierarchy (arXiv:2404.13208)](https://arxiv.org/html/2404.13208v1)
- [Spotlighting: Defending Against Indirect Prompt Injection (arXiv:2403.14720)](https://arxiv.org/abs/2403.14720)
- [OWASP LLM01:2025 — Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [Model Context Protocol (MCP) — Sampling Specification](https://modelcontextprotocol.io/specification/draft/client/sampling)
- [Martin Kleppmann — How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
