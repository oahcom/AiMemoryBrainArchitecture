---
document_metadata:
  domain: "protocol"
  role: "design-specification"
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
        - "Issue #3630 (PG6-03)：CanonicalDeclarationJcsProfileV1、IdempotencyKeyProfileAndReceiptCryptoV1 与 SinglePathReplayDispositionAdjudicationV1 中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3630（PG6-03）的规范契约中文镜像；跨语言生产运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "RFC 7493 I-JSON / RFC 8785 JCS 规范化、128-bit CSPRNG 幂等键熵下限、Ed25519 域分离回执与 C/H 单路径重放裁决"
    canonical_scope_id: "protocol/canonical-declaration-jcs-receipt-crypto-profile"
    canonical_scope_keywords:
      - "jcs-canonicalization"
      - "idempotency-entropy"
      - "ed25519-receipt"
      - "single-path-replay"
      - "pg6-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    en: "docs/en/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner C、Owner D、Owner G、Owner I"
---

# Canonical Declaration JCS/I-JSON 规范化、128-bit 幂等键熵值与 Ed25519 域分离回执契约（`PG6-03`）

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- 源文件版本：e263cfeb02a64861e6f49984c4fd81dfdf89472b
- 英文对应：[Canonical Declaration JCS/I-JSON Profile, 128-Bit Idempotency Entropy, and Ed25519 Domain-Separated Receipt Contract](../../en/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- 状态：`Under-Review` / `Unverified`（符合 `I-22` `[TO_VALIDATE]`；面向 Issue `#3630` / `PG6-03` 的 Stage-1 纯架构规范契约；Owner H 主责，Owner A/C/D/G/I 联合会签；绑定 `I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，零 `crates/**` 修改）。

## 1. 范围、边界与不变量绑定

### 1.1 Stage-1 交付与延后 Stage-2 反链
- **Stage 1（本 PR，零碰撞）**：新增根级规范契约、1:1 `docs/en/` 与 `docs/zh-CN/` 双语镜像以及一致性参考模型测试套件。
- **延后 Stage 2（既有重叠 PR 合入后最小反链）**：
  - `07-agent-integration/delivery-replay-and-currentness.md`（L59、L67–71；注：Issue `#3630` 原文写作 `08-bmcp-protocol/delivery-replay-and-currentness.md`，仓库实际路径为 `07-agent-integration/delivery-replay-and-currentness.md`）。
  - `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`（L115、L178、L250）。
  - `07-agent-integration/adapter-capability-tiers.md`（L218–225）。

### 1.2 非重叠委托边界
- **6D `HIdempotencyIdentity`（`PG4-02`）**：权威六维元组 `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（Owner 裁决 `#3324`，废除旧 5D/8D 元组）及其无歧义定长规范编码继续由 `PG4-02`（§3.5）归属。本契约仅消费 `identity_6d_digest = hex_lower(SHA-256(PG4_02_CANONICAL_TUPLE_BYTES))`（64 位小写十六进制）。严禁将 Agent 身份或 Session 身份作为隐式身份维度。
- **Compiler `CandidateEnvelope`（`CM17-04`）**：委托 `CM17-04`，本契约不重复定义。
- **ForgetFence 与 `Applied` 权威边界**：Owner D 归属 ForgetFence（`I-20`），Owner I 归属权限复核（`I-13`），Owner G 归属 `Applied`（`I-10`）。合法的 H 层 Ed25519 回执仅证明 H 层回执真实性，绝不可替代 I 鉴权、D ForgetFence 时效性或 G `Applied` 确认。

### 1.3 不变量绑定
| 不变量 | 在 `PG6-03` 中的约束 |
|---|---|
| `I-10` | H 准入/重放回执严禁提升为 `Applied`；必须具备显式 Adapter ACK。 |
| `I-13` | `tenant_or_scope_ref` 参与规范摘要与 `identity_6d_digest`；跨 Scope 回执重放一律 fail-closed。 |
| `I-16` | 确定性 JCS 摘要 + 128-bit CSPRNG 幂等键 + 单路径 `NEW \| DUPLICATE \| CONFLICT` 保障重试幂等性。 |
| `I-20` | `target_set_binding` 及可选 `forget_fence_binding` 参与规范摘要；重放披露前必须复核 D ForgetFence。 |
| `I-22` | 跨运行时一致性与生产就绪显式保持 `[TO_VALIDATE]` / `Unverified`，直至毕业门禁全部闭环。 |
| `I-23` / `I-24` | 1:1 英文与中文镜像锁定根文档 Git blob SHA，Schema、错误码与黄金向量 100% 对齐。 |

---

## 2. `CanonicalDeclarationJcsProfileV1`

**配置标识**：`aimba-canon-decl-jcs-v1`。

### 2.1 严格 I-JSON / JCS 入站校验（Fail-Closed）
1. **无 BOM UTF-8（RFC 8259 §8.1）**：必须为合法 UTF-8 且不含前置 BOM（`0xEF 0xBB 0xBF`），否则触发 `ERR_CANON_REPLAY_UNICODE_INVALID`。
2. **词法级重复键拒绝（RFC 7493 §2.3）**：任意嵌套层级内同一对象出现重复键（含 `\uXXXX` 转义等价如 `"a"` 与 `"\u0061"`）必须直接拒绝 -> `ERR_CANON_REPLAY_DUPLICATE_KEY`。严禁后写覆盖或静默去重。
3. **强制 Unicode NFC 与孤立代理项拒绝**：任意键或字符串值包含孤立代理项（`U+D800..U+DFFF`）或非 NFC 规范形式（如 `"cafe\u0301"`）必须直接拒绝 -> `ERR_CANON_REPLAY_UNICODE_INVALID`，严禁入站静默重规范化。
4. **严格 IEEE-754 数值约束（RFC 7493 §2.2、RFC 8785 §3.2.2.3）**：拒绝 `NaN`、`±Infinity`、负零（`-0`、`-0.0`、`-0e0`）以及超出 IEEE-754 安全整数范围 `[-(2^53 - 1), +(2^53 - 1)]`（`[-9007199254740991, +9007199254740991]`）的整数 -> `ERR_CANON_REPLAY_NUMBER_INVALID`。
5. **RFC 8785 JCS UTF-16 码元键排序**：每层对象键按 UTF-16BE 码元字典序排序（例如 `U+1F600` 排在 `U+E000` 之前）。
6. **紧凑规范序列化**：无多余空白，遵循 RFC 8785 §3.2.2.2 最短字符串转义，输出 UTF-8 字节序列（`JCS_BYTES`）。

### 2.2 显式白名单与强制排除集
| 分类 | 字段集合 | 摘要参与规则 |
|---|---|---|
| **必填白名单** | `schema_version`, `authority_ref`, `tenant_or_scope_ref`, `operation_kind`, `target_set_binding`, `effect_payload` | 原样 **纳入** 投影对象 |
| **可选白名单** | `forget_fence_binding` | 存在时 **纳入**，缺省时省略 |
| **强制排除集** | `["correlation_id", "traceparent", "message_id", "attempt_number", "transport_sent_at", "receipt"]` | JCS 序列化前 **剔除**（仍须通过 §2.1 词法/Unicode/数值校验） |

未声明顶层字段或缺失必填白名单字段一律 fail-closed，返回 `ERR_CANON_REPLAY_SCHEMA_VIOLATION`。

### 2.3 域分离摘要算法（NIST FIPS 180-4）
```text
DOMAIN_PREFIX = ASCII("AIMBA:CANON_DECL:V1") || 0x00   (20 bytes)
canonical_declaration_digest = hex_lower(SHA-256(DOMAIN_PREFIX || JCS_BYTES))   (64 lowercase hex chars)
```

---

## 3. `IdempotencyKeyProfileAndReceiptCryptoV1`

### 3.1 128-bit CSPRNG 熵值下限与键配置
- **`min_csprng_entropy_bits`**：`128`。
- **强制拒绝（`ERR_CANON_REPLAY_KEY_ENTROPY_LOW`）**：原始 UUIDv4（仅 122-bit 随机位）、原始 UUIDv7（RFC 9562 最多 74-bit 随机位）、任意连字符 UUID、任意 UUID `key_profile`，或随机熵低于 16 字节（128-bit）的键。
- **允许的封闭 `key_profile` 枚举**：
  - `b64url_csprng_128_plus`：`^[A-Za-z0-9_-]{22,86}$`（无填充规范 Base64url，解码长度 `16..64` 字节）。
  - `hex_csprng_128_plus`：`^[0-9a-f]{32,128}$`（偶数长度小写十六进制，`16..64` 字节）。
  - `time_ordered_prefixed_csprng`：`^t[0-9a-f]{12}_[A-Za-z0-9_-]{22,64}$`（48-bit Unix 毫秒十六进制前缀 + `16..48` 字节 CSPRNG 后缀）。
- **键与消息 ID 隔离**：当 `idempotency_key == message_id` 时必须 fail-closed，返回 `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`。

### 3.2 Ed25519 域分离回执签名（RFC 8032）
- **支持配置**：`ed25519-domsep-v1`（必选基线：`SIGNING_INPUT = ASCII("AIMBA:ED25519_DOMSEP:V1") || 0x00 || uint8(len(ctx_bytes)) || ctx_bytes || uint32_be(len(receipt_jcs_bytes)) || receipt_jcs_bytes`）以及可选 `ed25519ctx-v1`。
- **域分离上下文**：`AIMBA:BMCP:RECEIPT:V1|<env_id>|<identity_6d_digest>|<operation_kind>`（严格 `<= 255` UTF-8 字节；组件非空可打印 ASCII 且不含 `|`；`<identity_6d_digest>` 匹配 `^[0-9a-f]{64}$`）。
- **Fail-Closed 验签**：验证方必须基于本地权威状态（`local_env_id`、`local_identity_6d_digest`、`local_operation_kind`）重建 `domain_separation_context`，严禁信任回执自报上下文。任意验签失败、跨上下文重放、未知/已吊销密钥或 `len(ctx) > 255` 一律返回 `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`。

---

## 4. `SinglePathReplayDispositionAdjudicationV1`

- **`forbid_h_side_bypass_branch`**：`true`。C 与 H 必须在完成 §2.1 + §3.1 + §2.2/§2.3 前置校验后共享唯一权威 `NEW | DUPLICATE | CONFLICT` 裁决管线，严禁任何 H 侧旁路分支。

| 6D 台账已有记录 | 摘要比对 | 存储生命周期状态 | 权威裁决结果 | 必选动作与错误码 |
|---|---|---|---|---|
| 无 | N/A | N/A | **`NEW`** | 持久化预留 6D 元组与摘要；准入逻辑操作；签发域分离 Ed25519 回执。 |
| 存在 | 相等（`d_in == d_stored`） | `SUCCEEDED` 或 `FAILED` | **`DUPLICATE`** | 校验回执签名（§3.2）；披露前复核当前 I 鉴权与 D ForgetFence；返回原不可变回执；零二次副作用。 |
| 存在 | 相等（`d_in == d_stored`） | `PENDING`（在途） | **`DUPLICATE`（在途）** | 严禁启动二次逻辑执行；返回 `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE`。 |
| 存在 | 不等（`d_in != d_stored`） | 任意状态 | **`CONFLICT`** | fail-closed 返回 `ERR_CANON_REPLAY_DIGEST_CONFLICT`；保留双方声明证据；严禁覆写原绑定。 |
| 不同 6D 元组（相同 `message_id` / `correlation_id`） | N/A | N/A | 按各自 6D 元组独立裁决 | 跨不同 6D 元组复用 `message_id` 或 `correlation_id` 本身不构成冲突（仍须满足 `idempotency_key != message_id`）。 |

---

## 5. 标准 Fail-Closed 错误码目录

| 错误码 | 触发条件 | 是否可重试 | 台账副作用 |
|---|---|---|---|
| `ERR_CANON_REPLAY_DUPLICATE_KEY` | 任意深度出现 JSON 对象重复键（RFC 7493 §2.3） | 否 | 无 |
| `ERR_CANON_REPLAY_UNICODE_INVALID` | 非法 UTF-8、BOM、孤立代理项（`U+D800..U+DFFF`）或非 NFC 字符串 | 否 | 无 |
| `ERR_CANON_REPLAY_NUMBER_INVALID` | `-0.0`/`-0`、`NaN`/`±Infinity` 或超出 `±(2^53 - 1)` 的整数 | 否 | 无 |
| `ERR_CANON_REPLAY_SCHEMA_VIOLATION` | 缺失必填白名单字段、出现未声明顶层字段或类型/枚举非法 | 否 | 无 |
| `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` | CSPRNG 熵 `< 128` 位、原始 UUIDv4（122-bit）、原始 UUIDv7（`<= 74`-bit）或语法非法 | 否 | 无 |
| `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY` | `idempotency_key == message_id` | 否 | 无 |
| `ERR_CANON_REPLAY_DIGEST_CONFLICT` | 同一 6D `HIdempotencyIdentity` 绑定了不同的 `canonical_declaration_digest` | 否 | 仅记录冲突审计 |
| `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE` | 同一 6D 元组与相同摘要命中 `PENDING` 在途操作 | 是（需新 `message_id`/`attempt_number`） | 无 |
| `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID` | Ed25519 验签失败、跨上下文重放、未知/已吊销密钥或 `len(ctx) > 255` | 否 | 无 |

---

## 6. 机器可读 Draft 2020-12 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://aimba.oahcom.dev/schemas/protocol/canonical-declaration-jcs-receipt-crypto-v1.schema.json",
  "title": "PG6-03 CanonicalDeclarationJcsProfileV1 Envelope",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "authority_ref",
    "tenant_or_scope_ref",
    "operation_kind",
    "target_set_binding",
    "effect_payload"
  ],
  "properties": {
    "schema_version": { "type": "string", "minLength": 1, "maxLength": 32 },
    "authority_ref": { "type": "string", "minLength": 1, "maxLength": 128 },
    "tenant_or_scope_ref": { "type": "string", "minLength": 1, "maxLength": 256 },
    "operation_kind": { "type": "string", "pattern": "^[A-Za-z0-9._:-]{1,64}$" },
    "target_set_binding": {
      "type": "object",
      "additionalProperties": false,
      "required": ["target_set_digest"],
      "properties": {
        "target_set_digest": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
      }
    },
    "effect_payload": { "type": "object" },
    "forget_fence_binding": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "forget_fence_namespace_ref",
        "forget_fence_generation_high_water",
        "forget_fence_currentness_proof_ref",
        "forget_fence_currentness_proof_digest"
      ],
      "properties": {
        "forget_fence_namespace_ref": { "type": "string", "minLength": 1 },
        "forget_fence_generation_high_water": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "forget_fence_currentness_proof_ref": { "type": "string", "minLength": 1 },
        "forget_fence_currentness_proof_digest": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
      }
    },
    "correlation_id": { "type": "string" },
    "traceparent": { "type": "string" },
    "message_id": { "type": "string" },
    "attempt_number": { "type": "integer", "minimum": 1, "maximum": 9007199254740991 },
    "transport_sent_at": { "type": "string" },
    "receipt": { "type": "object" }
  }
}
```

---

## 7. 黄金测试向量

| 向量 ID | 场景 | 期望结果 / 精确摘要或错误码 |
|---|---|---|
| `GV-PG6-03-01` | 基线白名单（`schema_version="1.2.17"`、`authority_ref="auth.h.prod"`、`tenant_or_scope_ref="scope:tenant-alpha/ns-01"`、`operation_kind="memory.commit"`、`target_set_digest="a"*64`、`effect_payload={"op":"upsert","priority":1,"z":true,"a":"café"}`） | `canonical_declaration_digest = 278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a` |
| `GV-PG6-03-02` | 排除集不变性：在 `GV-PG6-03-01` 上增改全部 6 个排除字段 | 逐字节相同摘要 `278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a` |
| `GV-PG6-03-03` | UTF-16 码元排序（`effect_payload={"\uE000":2,"\U0001F600":1}`、`target_set_digest="b"*64`） | `\U0001F600` 排在 `\uE000` 之前；摘要 `7109e14041bb35a3ca69cff70b31999ecc061a299febc2bb5e8d4d441bd69f61` |
| `GV-PG6-03-04` | 白名单载荷变更（`GV-PG6-03-01` 中 `effect_payload.priority` `1 -> 2`） | 不同摘要 `1c959260f0b26e37325318b778d7a8a05e762c0519c8437102a6961e342821b5` -> 同 6D 键触发 `ERR_CANON_REPLAY_DIGEST_CONFLICT` |
| `GV-PG6-03-05` | 恶意 I-JSON：重复键、非 NFC（`"cafe\u0301"`）、孤立代理项（`"\uD800"`）、`-0.0`、`9007199254740992`（`2^53`） | `ERR_CANON_REPLAY_DUPLICATE_KEY` / `ERR_CANON_REPLAY_UNICODE_INVALID` / `ERR_CANON_REPLAY_NUMBER_INVALID` |
| `GV-PG6-03-06` | 熵值与键隔离：原始 UUIDv4、原始 UUIDv7 或 `idempotency_key == message_id` | `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY` |
| `GV-PG6-03-07` | Ed25519 `ed25519-domsep-v1`（种子 `00..1f`、公钥 `03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8`、`env_id="prod-jp-1"`、`id6d=a4fe4fca5d83e23de8fa063ede45cb1e032dda52f3a0d740f702746deab8bbf8`、`ctx_len=110`） | 合法签名 `1d0709592d0443a7d1f77ecd71640efa132d5e4b941f59b3047bec20a9dfea8324c4e18cff1445d6df40e8564e798a6052a23bcb3fbc455870148403df611a00`；跨上下文或 `len(ctx) > 255` -> `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID` |

---

## 8. 可证伪验收门禁（`GATE-PG6-03-01`..`06`）与毕业条件

| 门禁 ID | 可证伪校验要求 | 当前状态 |
|---|---|---|
| `GATE-PG6-03-01` | 注入重复键、非 NFC、孤立代理项、`-0.0` 与 `2^53` 越界整数，必须触发 `ERR_CANON_REPLAY_DUPLICATE_KEY` / `ERR_CANON_REPLAY_UNICODE_INVALID` / `ERR_CANON_REPLAY_NUMBER_INVALID`。 | 参考模型已测（生产运行时 `OPEN`） |
| `GATE-PG6-03-02` | 仅变更 6 个排除字段时 `SHA-256` 逐字节不变；变更任一白名单字段触发 `ERR_CANON_REPLAY_DIGEST_CONFLICT`。 | 参考模型已测（生产运行时 `OPEN`） |
| `GATE-PG6-03-03` | 原始 UUIDv4 / UUIDv7 或 `idempotency_key == message_id` 触发 `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`。 | 参考模型已测（生产运行时 `OPEN`） |
| `GATE-PG6-03-04` | 跨 `env_id` / `identity_6d_digest` 重放合法回执签名或域上下文 `> 255` 字节触发 `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`。 | 参考模型已测（生产运行时 `OPEN`） |
| `GATE-PG6-03-05` | 静态与模型检查确认 C 与 H 共享 `SinglePathReplayDispositionAdjudicationV1`（`forbid_h_side_bypass_branch: true`），无 H 侧旁路。 | 参考模型已测（生产运行时 `OPEN`） |
| `GATE-PG6-03-06` | `docs/en/` 与 `docs/zh-CN/` 镜像在 Schema、9 项错误码、7 项黄金向量与 `GATE-PG6-03-01..06` 上 100% 一致（`I-23`/`I-24`）。 | 自动化 CI 已验证 |

**毕业前置条件（`[TO_VALIDATE]`，`I-22`）**：生产毕业需满足（1）至少 2 套独立运行时对全部黄金向量逐字节一致，（2）Stage-2 最小反链合入，（3）Owner H 及联合会签方 Owner A/C/D/G/I 正式签核。

---

## 9. 一手外部标准参考
- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 7493 — The I-JSON Message Format](https://www.rfc-editor.org/info/rfc7493/)
- [RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/)
- [NIST FIPS 180-4 — Secure Hash Standard (SHS)](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)
- [IETF draft-ietf-httpapi-idempotency-key-header](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- [RFC 9562 — Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/info/rfc9562/)
