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
    source: "07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md"
    en: "docs/en/07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md"
    zh-CN: null
---

- 源规范：[07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md](../../../07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md)
- 源版本：ef69457df4320b8b5c2733530993b881839d940d

# Provider 前缀缓存能力剖面、`PrefixIdentityDigest` 与检索冷却生命周期契约（`PG5-02`）

- **跟踪 Issue**：`#3476`（`PG5-02`）
- **Stage 1 零碰撞交付**：独立规范契约，闭合 `07-agent-integration/context-staging-and-cache-policy.md` 与 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` 中的 `OPEN`/`TO_VALIDATE` 缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：通过引用复用而非重复定义 `PG3-05` 的 `CanonicalDeclarationDigest`；不触碰 `SR19-03` 运行时内部内存工作集缓存。
- **关联不变量**：`I-03`、`I-07`、`I-08`、`I-09`、`I-19`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner C`（Agent Integration）；协审 `Owner G`（Context）、`Owner F`（Runtime）、`Owner D`（ForgetFence）。

## 1. 厂商中立 `ProviderCacheCapabilityProfile` 与排序不变量

- **Schema 字段**：
  - `caching_mode ∈ {IMPLICIT_PREFIX, EXPLICIT_BREAKPOINT, SERVER_MANAGED_HANDLE, NONE}`
  - `min_prefix_tokens`、`max_breakpoints`、`ttl_seconds`、`write_cost_multiplier`（$c_w$）、`read_cost_multiplier`（$c_r$）、`token_granularity`
- **严格排序不变量（`I-08`、`I-09`）**：任何断点插入与前缀切分必须严格保持 `build_context` 既有确定性顺序（`tier asc -> priority desc -> entry_id asc`），严禁为凑缓存命中重排语义块。

## 2. `PrefixIdentityDigest` 与失效归因账本

1. **`PrefixIdentityDigest`**：格式为 `"pid:v1:" + lowercase_hex(SHA-256)`，覆盖定长帧编码（引用消费 `PG3-05` `CanonicalDeclarationDigest`、系统前缀字节、冻结记忆层及 `authoritative_forget_fence_generation`），严禁自创第二套工具声明哈希。
2. **`InvalidationAccountingRecord`**：每次前缀失效必须显式记录根因枚举：`DECLARATION_CHANGED | FORGET_FENCE_ADVANCED | PERMISSION_EPOCH_ADVANCED | PREFIX_BUDGET_EVICTION | TTL_EXPIRED | PROVIDER_ROUTING_MISS`。

## 3. 双口径命中率估算与损益平衡守卫（`OD-03` / `I-22`）

- **保守有效命中率**：`H_eff = min(H_win, H_ewma)`。
- **损益平衡门槛**：当写入溢价 $c_w > 1$ 且读取折扣 $c_r < 1$ 时，缓存收益门槛公式为：
  $$R_{be} = rac{c_w - 1}{1 - c_r}$$
- **滞回三档模式（`{High-Cache, Balanced, Low-Cache}`）**：所有具体数值阈值一律标记为 `TO_VALIDATE` 校准钩子，受 `OD-03` 与 `I-22` 基准实测门控，严禁将未实测魔数写死为 `DECIDED`。

## 4. 确定性 `RetrievalNotificationKey` 与 5 态 `CoolingLifecycle` 状态机

1. **`RetrievalNotificationKey`（`rnk:v1:`）**：对标签集执行 Unicode NFC 规范化 + ASCII 小写 + 去重升序排列（空集强制使用字面哨兵 `"__EMPTY_TAG_SET__"`），并绑定 `authoritative_forget_fence_generation`。
2. **5 态状态机**：`ELIGIBLE -> NOTIFIED -> COOLING -> EXPIRED | RESET`。
3. **安全铁律（`I-07`、`I-20`）**：
   - `COOLING` 仅抑制重复后台主动提醒，**严禁**抑制 `EXPLICIT_USER` 显式检索。
   - `authoritative_forget_fence_generation` 推进或 `i_permission_epoch` 变更必须立刻触发 `RESET`。

## 5. 可证伪验收门禁（`GATE-PG5-02-01..06`）

- `GATE-PG5-02-01`：`ProviderCacheCapabilityProfile` 完整覆盖 4 种模式且显式禁止重排 `tier asc -> priority desc -> entry_id asc`。
- `GATE-PG5-02-02`：`PrefixIdentityDigest` 通过引用消费 `PG3-05` `CanonicalDeclarationDigest` 并绑定 `authoritative_forget_fence_generation`，无重复哈希定义。
- `GATE-PG5-02-03`：`H_eff` 与滞回阈值显式标注为 `TO_VALIDATE`（`OD-03`/`I-22`）并附 $R_{be}$ 公式，禁止将未实测数写死为 `DECIDED`。
- `GATE-PG5-02-04`：`RetrievalNotificationKey` 显式规定 NFC、ASCII 小写、排序去重与 `"__EMPTY_TAG_SET__"` 哨兵。
- `GATE-PG5-02-05`：5 态状态机显式禁止抑制 `EXPLICIT_USER` 且强制围栏或 `i_permission_epoch` 推进触发即时 `RESET`（`I-07`/`I-20`）。
- `GATE-PG5-02-06`：严守纯架构红线且同变更集双语 100% 对等（`I-23`/`I-24`）。

## 6. 一手规范参考

- [Anthropic Claude Platform Docs — Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- [OpenAI API Docs — Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching)
- [OpenAI Developers Cookbook — Prompt Caching 201](https://developers.openai.com/cookbook/examples/prompt_caching_201)
- [Google Gemini API Docs — Context Caching](https://ai.google.dev/gemini-api/docs/caching)
- [vLLM Documentation — Automatic Prefix Caching](https://docs.vllm.ai/en/stable/design/prefix_caching/)
- [SGLang / RadixAttention Paper (arXiv:2312.07104)](https://arxiv.org/pdf/2312.07104)
