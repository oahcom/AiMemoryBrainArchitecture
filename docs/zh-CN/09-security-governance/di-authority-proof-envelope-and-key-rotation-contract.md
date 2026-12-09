---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选安全契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-105；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选架构契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "D/I 权威证明信封与密钥轮换候选契约"
    canonical_scope_id: "security-governance/di-authority-proof-envelope-and-key-rotation-contract"
    canonical_scope_keywords:
      - "issuer"
      - "jcs"
      - "key-rotation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md"
---

# D/I 权威证明信封与密钥轮换契约

> **契约状态：** 候选架构规范；`Draft`、`Unverified`、`Non-Canonical`、`Informative`。尚待 Owner D/I 批准。本文件定义目标要求，不代表密码学功能已经部署。

- 源规范：[规范原文](../../../09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md)
- 源版本：8ff92efe35e0b63fd9b30661dbde140e0ff14f74

## 1. 目的与已核验实现基线

Issue #3220 A1 定义 D Fence 权威与 I 授权权威之间的跨进程证明边界。以下源码指针已在当前 `release/2026-12-09` 检出版本（`3bb398e6f0df16377dda100061e5544ecfb274d5`）核验：

| 源码指针 | 已核验的当前形态 | 契约缺口 / 解释 |
|---|---|---|
| `crates/memory-storage-sqlite/src/authority.rs:220-246` | SQLite 本地 commit cursor 从 `canonical_commit_authority` 递增并读取 | 游标变更属于存储行为，不是 D 签名的跨进程权威证明 |
| `crates/memory-storage-sqlite/src/authority.rs:307-325` | 注释将本地 `MAX+1` D generation 标为 `LEGACY`；读取当前水位并 `checked_add(1)` 后插入 fence | 必须废除本地 `MAX+1` 自签发；Storage 必须消费经过认证的 D 签发 generation |
| `crates/memory-storage-sqlite/src/authoritative_fence.rs:58-68` | 从本地规范表读取 D fence 与 I permission 水位 | 本地读取不是 issuer 签名、独立新鲜度证明，也不授权签发任一数值 |
| `crates/memory-authorization/src/issuer_trust.rs:13-26,42-45,71-109` | 内存 issuer registry 保存 issuer、tenant、audience、credential type 与 key window；验证 `not_before` / `not_after` | 这些行未建立持久化 trust-root version、撤销流或跨进程签名 registry snapshot |
| `crates/memory-authorization/src/evidence.rs:55-96` | `AuthorizationEvidence` 字段私有、无公开 unchecked 构造或反序列化，展示 crate-private `mint` | 此本地不可序列化证据不是跨进程签名信封 |
| `crates/memory-storage-sqlite/src/restore_gate.rs:70-90` | `AnchorAuthKey` 与 `AntiRollbackAnchor` 包含三个独立水位 | HMAC anchor 校验不能替代 D/I issuer 签名或独立信任根 |

这些指针是基线观察，不代表已实现上述缺口，也不声称其他源码没有额外行为。本契约不引用 `forget_domains.rs` 或 `forget_exception_authority_binding`；它们不是此处认可的源码锚点。

## 2. 跨进程签名证明信封

线缆证明 MUST 复用 `principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope` 已标识的签名 payload framing：

```text
AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload
```

`hdr` 与 `payload` 是 UTF-8 RFC 8785 JSON Canonicalization Scheme（JCS）字节串。RFC 8785 JCS（包括对象成员名按 UTF-16 code unit 字典序排序）是 `IssuerTrustRegistry` snapshot 与 `AuthorizationEvidence` 信封签名/验签的唯一规范化算法。实现 MUST NOT 使用 locale 排序、Unicode scalar-value 排序、插入顺序、缺少 UTF-16 语义的通用 `sort_keys` 或保留空白的 JSON 序列化。这与 Issue #3146 的 JCS 收敛请求一致。

验证器 MUST 校验精确 framing 长度、domain separator、header 算法/密钥标识、规范 payload 字节、签名算法、签名者信任、audience、principal、tenant、action、scope digest、nonce、时间边界和全部三个权威维度。影响授权的未知字段必须拒绝，除非版本化 schema 明确定义其语义。

### 2.1 双权威独立签名线协议组合

Owner D（Memory Brain，负责 `d_fence_generation` 与 `d_commit_cursor` 权威）与 Owner I（Security Governance，负责 `i_permission_epoch` 权威）MUST 各自持有独立且互不重叠的签发者身份（`d_issuer_id != i_issuer_id`）及独立签名密钥（`d_kid`、`i_kid`）。单一合并签发者 MUST NOT 同时背书两个权威域。

外层线协议信封将双方独立签名绑定至完全同一份规范 JCS `payload` 字节：

```json
{
  "payload": "<canonical JCS payload object>",
  "signatures": {
    "owner_d": { "protected": { "authority_domain": "owner_d", "issuer_id": "issuer-owner-d", "kid": "d-key-1", "alg": "Ed25519", "endorsed_fields": ["d_fence_generation", "d_commit_cursor"] }, "signature": "<base64url>" },
    "owner_i": { "protected": { "authority_domain": "owner_i", "issuer_id": "issuer-owner-i", "kid": "i-key-1", "alg": "Ed25519", "endorsed_fields": ["i_permission_epoch"] }, "signature": "<base64url>" }
  }
}
```

两份签名 MUST 各自独立对 `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload` 计算（其中 `hdr` 为各自 JCS 规范化的 `protected` 头，`payload` 为共享规范载荷字节）。验证器 MUST 同时独立校验 `signatures.owner_d` 与 `signatures.owner_i` 对同一 `payload` 的签名、各自 `IssuerTrustRegistry` 信任根、撤销状态、`authority_domain`/`endorsed_fields` 域绑定及请求上下文。任一签名缺失、过期、已撤销、跨权威替换（`d_issuer_id == i_issuer_id` 或 `authority_domain` 不匹配）或验签失败，验证器 MUST fail-closed 拒绝（`AUTHORIZATION_INDETERMINATE`）。

### 2.2 JCS 的 uint64 精确线缆表示

三个权威单调计数器 `d_fence_generation`、`i_permission_epoch` 与 `d_commit_cursor` 在 Rust 中均为 `u64`，在线缆 JSON 中 MUST 编码为**包含规范无符号十进制文本的 JSON 字符串**，绝不得编码为 JSON 数字。解码值必须处于包含两端的范围 `0..=18446744073709551615`（`0..=u64::MAX`）。唯一接受的词法形式为 ASCII 正则 `^(0|[1-9][0-9]*)$`；解析器 MUST 执行带溢出检查的十进制 `u64` 转换。

对上述任一字段，实现 MUST 拒绝原始 JSON 数字（包括本身仍属安全整数范围的数字）。还 MUST 拒绝除单独字符串 `"0"` 外的前导零、正负号、空字符串、字符串内任意空白、非 ASCII 数字、小数、指数形式，以及大于 `18446744073709551615` 的值。严禁浮点转换或有损数值强制转换。将这些 uint64 值保持为字符串，可避免 RFC 8785 §3.1 的可互操作 JSON 数值精度边界（`2^53 - 1`，`9007199254740991`）改变签名字节或权威数值。

## 3. 确定性 JCS 向量

### 3.1 UTF-16 排序判别向量

输入对象成员为 U+E000（BMP 私用字符）与 U+1F600（GRINNING FACE）。Emoji 的 UTF-16 表示为代理对 `D83D DE00`；首个 code unit `0xD83D` 小于 `0xE000`。因此 JCS 成员顺序是先 U+1F600，再 U+E000。按 Unicode scalar-value 排序会得到相反顺序，不符合规范。

```json
{"😀":2,"":1}
```

预期 UTF-16 code-unit 键顺序：`U+1F600 (D83D DE00)`，然后 `U+E000 (E000)`。跨语言运行时测试状态：`NOT RUN`；这是确定性架构向量。

### 3.2 D/I 证明规范 JSON 向量

以下 payload 是基准摘要向量使用的完整规范 JSON 对象。JSON 文本为 UTF-8、无 BOM、无无意义空白，键按 JCS 顺序排列；三个 uint64 计数器均表示为十进制字符串。值为示例测试夹具，不是生产凭证。

```json
{"audience":"memory.write","d_commit_cursor":"73","d_fence_generation":"12","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

以上精确 UTF-8 字节（不包括 Markdown 代码围栏及其换行）通过 Python `hashlib.sha256` 实算的 SHA-256 摘要为 `86051430b9a17bf3ce4762658c7ab2022f9ec358698f31e8d51430910d931cb8`。独立实现 MUST 在验收前重新计算。

### 3.3 uint64 十进制字符串边界向量

每个向量均将三个 uint64 计数器设为所列边界值，以便在每个边界分别覆盖全部字段。以下每一行 JSON 均为待哈希的精确 UTF-8 JCS 字节串；哈希 payload 不包含尾随换行。

**2^53 - 1**（`9007199254740991`）：

```json
{"audience":"memory.write","d_commit_cursor":"9007199254740991","d_fence_generation":"9007199254740991","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9007199254740991","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

SHA-256：`41348e842748e72f1ac184b5472988ddbb97cc84858143be43e8b816964017d5`。

**2^53**（`9007199254740992`）：

```json
{"audience":"memory.write","d_commit_cursor":"9007199254740992","d_fence_generation":"9007199254740992","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9007199254740992","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

SHA-256：`d5c06d6d5dabfe75879fa530e8991f45d5c8088cb50bd784acafb56a53c2524e`。

**u64::MAX**（`18446744073709551615`）：

```json
{"audience":"memory.write","d_commit_cursor":"18446744073709551615","d_fence_generation":"18446744073709551615","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"18446744073709551615","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

SHA-256：`49d0407b6e0dad58888f7d824a088f5724d32b61c902b849ad4b688d450954ac`。

## 4. 三类独立单调维度

| 维度 | 权威 / 含义 | 允许比较 | 禁止替代 |
|---|---|---|---|
| `d_fence_generation` | D 所有的 Forget Fence generation | 仅与相同 ledger/namespace/target lineage 的 D 权威 generation 比较 | MUST NOT 由 Storage `MAX+1` 推断、由 permission epoch 替代或视为 commit cursor |
| `i_permission_epoch` | I 所有的权限/撤销 epoch | 仅与相同 principal/tenant policy domain 的当前 I 权威比较 | MUST NOT 从 D generation 或 D commit cursor 派生 |
| `d_commit_cursor` | D 所有的有序提交位置 | 仅在 D ledger/cursor domain 与 snapshot 语义内比较 | MUST NOT 作为 Forget generation 或 permission epoch |

三个字段均为 uint64 计数器，MUST 使用 §2.2 规定的精确十进制字符串线缆表示与溢出检查解析规则。证明分别绑定全部三个具名字段。MUST NOT 合并为通用 `epoch`、一起递增或相互进行数值比较。字段缺失、跨域、歧义或来自不同权威均须 fail-closed。

## 5. 持久化 nonce 防重放

持久化去重键是精确元组 `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)`。每个组件均须类型化，并在存储键编码中采用长度前缀；禁止无长度前缀拼接。Nonce 接受必须在受保护 commit 或 disclosure 线性化点之前原子且持久化。去重保留截止时间为以验证器可信时间基准计算的 `nonce_retain_until = proof.not_after + max_clock_skew`；在 `trusted_now >= nonce_retain_until` 之前严禁清理持久化 nonce 记录。重放命中、nonce 冲突、持久化失败、持久化存储不可用或提交顺序不确定均须拒绝请求（`AUTHORIZATION_INDETERMINATE`）。仅内存重放跟踪不足以满足契约。

## 6. 密钥轮换与宽限期裁决

**Phase 1 候选裁决：** 轮换重叠窗口内，尚未撤销的旧密钥 MAY 严格仅用于历史归档或恢复链路回放验真。本裁决明确区分三类操作边界：
1. **历史归档 / 恢复链验真**：允许未撤销旧密钥仅在有限重叠窗口内执行，且不授予任何实时权威。
2. **面向新请求的当前有效凭证验签**：严禁使用旧密钥；允许历史归档验真绝不得被解释为允许接受旧密钥签署的新实时受保护请求。
3. **新实时受保护请求的签名、签发与授权**：严禁使用旧密钥；每个新的实时受保护操作都必须使用当前 active key 与当前 `i_permission_epoch`。

撤销优先级严格高于轮换宽限。已撤销密钥必须立即拒绝，包括历史回放；除非另有独立治理的归档验真例外明确授权该特定工件，且该独立例外绝不得恢复任何实时签名或授权能力。宽限 MUST NOT 延长已撤销密钥权限、续期 `i_permission_epoch` 或绕过当前 I epoch。任何宽限期决策都不得将陈旧或缺失 I epoch 转换为 allow。

### 6.1 跨文档冲突显式披露与过渡期最严 Fail-Closed 优先级

现行 `Canonical` 安全治理文档中仍保留较宽松的历史重叠/宽限措辞，与本 Phase 1 裁决存在明确跨文档冲突：

| 冲突的 Canonical 锚点 | 当前 `release/2026-12-09` 中的遗留措辞 | 同步前过渡期最严 Fail-Closed 优先级 |
|---|---|---|
| `09-security-governance/scope-and-revocation-policy.md` §16（`299-301` 行） | 允许未撤销退役密钥在有限重叠窗口内验证自身仍在有效期内的凭证 | 严禁用于授权新的实时受保护请求；旧密钥严格限于历史归档/恢复链验真 |
| `09-security-governance/scope-and-revocation-policy.md` §17（`315` 行） | 仅将超出注册重叠/宽限边界的退役密钥列为拒绝条件 | 即使仍在重叠宽限窗口内，由退役密钥签署的新实时受保护请求亦须拒绝（见案例 V6） |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4.2、§8 及 Phase 3 定向修复（`267-278` 行） | 将 `bounded old-key grace/revocation` 声明为 Phase 1 `DECIDED` 要求，未将旧密钥限定为仅历史归档验真 | 严禁解释为允许在重叠期内以旧密钥签发或放行实时受保护请求 |

本候选契约（`Non-Canonical`、`Informative`）不修改任何既有 `Canonical` 文件。在下述阻断性同步完成前，凡遗留重叠措辞与本契约发生冲突时，均须按**最严 Fail-Closed 口径**执行：旧密钥仅限历史归档/恢复链验真，严禁签发、颁布或授权任何新实时受保护请求。

### 6.2 前序 PR 合入后的必要同步与 Owner 批准阻断门禁

| 前序项 | 合并后的精确锚点 | 必需最小同步 |
|---|---|---|
| #3237 | `09-security-governance/scope-and-revocation-policy.md` §16（`299-301` 行）与 §17（`315` 行） | 将重叠宽限严格限定为历史归档/恢复链验真；要求所有新实时受保护请求使用 active key 与当前 `i_permission_epoch`，并同步修订 §17 对抗拒绝表项 |
| #3054 | `09-security-governance/principal-actor-and-authorization-contract.md` §4.2、§8 及 Phase 3 定向修复（`267-278` 行） | 使 trusted-key 轮换、撤销优先级、签发资格与证明验证器行为与本 Phase 1 裁决完全对齐（严禁旧密钥用于新实时请求） |

**Owner 批准阻断门禁（Blocking Synchronization Gate）：** 本 PR 刻意不编辑前序占用的既有文件。在 `#3237` 与 `#3054` 合入并由后续获授权 PR 完成上述全部锚点同步（在合入提交上重新解析行号）之前，本契约**禁止**从 `Draft` / `Non-Canonical` 升格为 Owner 批准的 `Canonical` / `Normative` 状态。

## 7. 时间边界、离线撤销与信任根防回滚

每个证明携带 `not_before` 与 `not_after`，且 `not_before < not_after`。验证器使用配置化且有限的 `max_clock_skew`；缺失、非有限、负值或超出容忍上界的配置均无效。仅可在配置范围内容忍边界时钟偏移；超界、可信时间丢失或观察到不可信回滚 MUST fail-closed。墙上时钟校正 MUST NOT 延长密钥窗口或 nonce 保留期限。

断网时，验证器 MUST NOT 使用陈旧撤销状态、缓存决策或轮换宽限密钥授权新的受保护请求。撤销更新必须经过认证、按序应用并单调推进。分区恢复后，验证器须收到并验证当前撤销 high-water mark 与所有中间更新，然后证明其与 I 权威连续对齐，方可恢复受保护请求。序列缺失、间隙、回滚、更新不可验证或检查点陈旧，均保持拒绝（`POLICY_UNAVAILABLE`）。

`IssuerTrustRegistry` MUST 携带单调递增的 `trust_root_version`，由当前可信根签名并绑定 registry digest。消费者 MUST 拒绝较低版本、相同版本不同摘要分叉、未签名的版本跳跃或缺少认证连续性证明的根切换。恢复旧 registry snapshot MUST NOT 使信任根回滚。

## 8. 机检状态与负向边界矩阵

| 案例 | 输入 / 前置条件 | 必需迁移 | 预期 fail-closed 结果 |
|---|---|---|---|
| V1 | 针对同一规范 JCS 载荷的独立 `signatures.owner_d` 与 `signatures.owner_i` 均有效、三个维度精确、双信任根当前、scope 与时间有效 | `UNBOUND -> VERIFIED` | 仅接受当前绑定请求 |
| V2 | 签名伪造或无效 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| V3 | Storage 试图用本地 `MAX+1` 签发 D generation | `UNBOUND -> REJECTED` | 拒绝本地自签权威；要求 D 签名 generation |
| V4 | `d_fence_generation`、`i_permission_epoch`、`d_commit_cursor` 被互换或合并 | `UNBOUND -> REJECTED` | 类型化维度不匹配；禁止数值强制转换 |
| V5 | 同一 nonce 元组再次出现 | `UNBOUND -> REJECTED` | 拒绝重放；不提交、不披露 |
| V6 | 旧密钥未撤销且仍在宽限窗口，但请求为新的实时受保护操作 | `UNBOUND -> REJECTED` | 宽限密钥不得授权新实时请求 |
| V7 | 旧密钥未撤销；工件属于历史归档/恢复回放 | `UNBOUND -> VERIFIED`，仅用于回放验真 | 不授予实时授权或新签发 |
| V8 | 旧密钥在重叠宽限期间已撤销 | `UNBOUND -> REJECTED` | 撤销优先；宽限不得覆盖撤销 |
| V9 | `not_before` / `not_after` 缺失、倒置或时钟偏移超界 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| V10 | 离线撤销流存在间隙或 high-water mark 陈旧 | `UNBOUND -> REJECTED` | 连续对齐前 `POLICY_UNAVAILABLE` |
| V11 | `trust_root_version` 降低或相同版本摘要分叉 | `UNBOUND -> REJECTED` | 拒绝信任根回滚/分叉 |
| V12 | 线性化前持久化 nonce store 不可用 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；无受保护副作用 |
| V13 | 双权威信封缺失 `signatures.owner_d` 或 `signatures.owner_i` 之一 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；D 与 I 双独立签名均为强制项 |
| V14 | 跨权威替换（Owner D 背书 `i_permission_epoch`、Owner I 背书 D 字段，或 `d_issuer_id == i_issuer_id`） | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；严禁跨权威代签 |

## 9. 验证边界

| 验证项 | 所需证据 | 状态 |
|---|---|---|
| JCS UTF-16 排序与 D/I 摘要 | VM 计算字节与 SHA-256，以及独立语言实现 | `NOT RUN` 跨语言符合性 |
| 签名、密钥轮换、信任根连续性 | V1–V14 正反验证向量 | `NOT RUN` — `rust-impl-out-of-scope` |
| 持久化 nonce 原子性与保留 | V5/V12 崩溃/重放故障注入记录 | `NOT RUN` — 仅架构规范 |
| 离线撤销收敛 | 分区、间隙、重放和 high-water reconciliation 证据 | `NOT RUN` — 不作运行时声明 |

本文不声称 Rust 实现、持久化 registry、签名服务、nonce store 或实时密钥轮换执行已经存在。
