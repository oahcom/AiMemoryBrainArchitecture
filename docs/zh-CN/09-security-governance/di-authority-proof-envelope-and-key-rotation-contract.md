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
        - "Issue #3220 A1: D/I 权威证明信封与密钥轮换契约（自 PR #3243 原子拆包）"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "候选纯架构 #3220 A1 契约的非规范中文镜像；零物理实现绑定。"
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
    canonical_scope: "security-governance/di-authority-proof-envelope-and-key-rotation-contract bilingual mirror"
    canonical_scope_id: "security-governance/di-authority-proof-envelope-and-key-rotation-contract"
    canonical_scope_keywords:
      - issuer
      - jcs
      - key-rotation
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md"
---

# D/I 权威证明信封与密钥轮换契约（#3220 A1）

- 源规范：[根目录 D/I 权威证明信封与密钥轮换契约](../../../09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md)
- 源版本： 24e79e474c6ab1aa1a7679d00c8db26fc6f7c387

> **契约状态：** 候选纯架构规范（`Draft`、`Unverified`、`Non-Canonical`、`Informative`）；待 Owner D/I 批准。外部运行时实现与跨语言验证不在本仓范围（`NOT RUN`）。

## 1. 目标与逻辑契约缺口边界

Issue `#3220` A1 定义 Owner D（`d_fence_generation`、`d_commit_cursor`）与 Owner I（`i_permission_epoch`）之间的跨进程密码学权威证明边界。存储本地游标递增、本地 `MAX+1` 自签发 D 代际、本地水位读取、纯内存签发者注册表、不可序列化的本地授权凭证及本地 HMAC 恢复锚点均不足以作为跨进程权威证明。本地 `MAX+1` 自签发必须（MUST）废除；Storage 必须（MUST）消费经认证的 D 签发代际与 I 签发权限纪元。

## 2. 跨进程签名证明信封与双权威独立签名

线缆证明必须（MUST）复用既有签名载荷帧格式（`principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`）：
`AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload`

- **SSOT-2 分层信封与规范化仲裁（`Issue #4243`）：** `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload` 为所有 Layer A `AIMBA-TRUST-CHAIN`（`v: 1`）信封（D/I 权威证明、`SEC20-06` 特权写入准入——取代 `0x2E` 点分隔帧——以及 `SEC12-02` `GlobalCompletionEnvelope_v2`）的唯一规范签名输入帧，与 Layer B DSSE PAE + in-toto `Statement/v1` 遗忘互证（`SEC13-04`）严格正交隔离；跨信封替换必须（MUST）Fail-Closed 拒绝。所有签名输入严禁隐式 Unicode 规范化（NFC/NFD/NFKC/NFKD），必须（MUST）原样保留无 BOM 的 UTF-8 原始码点。
- **规范化：** `hdr` 与 `payload` 为采用 UTF-16 码元字典序键排序的 UTF-8 **RFC 8785（JCS）** 字节串（对齐 `#3146`）。实现不得（MUST NOT）以区域排序、Unicode 标量值排序或保留空白的 JSON 替代。
- **组合线缆信封结构（规范信封双权威特化）：** 本契约定义 `principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`（第 6 项）的规范双签特化形态。外层 JSON 对象必须（MUST）严格仅含 `{"payload": <base64url_no_pad(payload_bytes)>, "signatures": {"owner_d": {"protected": <base64url_no_pad(hdr_d)>, "signature": <base64url_no_pad(sig_d)>}, "owner_i": {"protected": <base64url_no_pad(hdr_i)>, "signature": <base64url_no_pad(sig_i)>}}}`。其中 `payload` 必须（MUST）为规范 UTF-8 RFC 8785 JCS 字节串 `payload_bytes` 的无填充规范 base64url 编码；每个嵌套签名对象（`owner_d`、`owner_i`）必须（MUST）严格仅含 `protected`（各自规范 UTF-8 JCS 保护头 `hdr_d` / `hdr_i` 的无填充规范 base64url 编码）与 `signature`（原始签名字节的无填充规范 base64url 编码），不得（MUST NOT）重复携带各自 `payload` 或任何额外/未知字段。校验器必须（MUST）直接解码精确 base64url 字节而不得重新序列化 JSON，对非规范 base64url、重复键或未知顶层/嵌套字段一律必须（MUST）fail-closed（`AUTHORIZATION_INDETERMINATE`）。
- **双权威独立性与域绑定：** Owner D（`d_fence_generation`、`d_commit_cursor`）与 Owner I（`i_permission_epoch`）必须（MUST）持有互异签发者身份（`d_issuer_id != i_issuer_id`）及独立密钥（`d_kid`、`i_kid`）；单一签发者不得（MUST NOT）同时背书两域。`signatures.owner_d` 必须（MUST）经 `IssuerTrustRegistry` 解析至 `payload.d_issuer_id`（`authority_domain = "owner_d"`、`hdr_d.kid = d_kid`）并规范背书 `d_fence_generation` 与 `d_commit_cursor`；`signatures.owner_i` 必须（MUST）经 `IssuerTrustRegistry` 解析至 `payload.i_issuer_id`（`authority_domain = "owner_i"`、`hdr_i.kid = i_kid`）并规范背书 `i_permission_epoch`。`signatures.owner_d` 与 `signatures.owner_i` 必须（MUST）各自使用 `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr_x)) || hdr_x || u64_be(len(payload)) || payload` 与严格仅含 `alg`、`kid`、`typ`（`"AIMBA-TRUST-CHAIN"`）和 `v`（`1`）的独立 JCS `protected` 头（对齐 `principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`）对完全相同的规范 JCS `payload` 字节独立签名。任一签名缺失、过期、被撤销或跨域替代均必须（MUST）fail-closed（`AUTHORIZATION_INDETERMINATE`）。
- **精确 `uint64` 线缆编码与必填签名时间边界：** `d_fence_generation`、`i_permission_epoch`、`d_commit_cursor` 以及位于规范 JCS `payload` 内的必填签名时间有效边界字段 `not_before` 与 `not_after`（`uint64` UTC Unix 秒，且满足 `not_before < not_after`；`max_clock_skew` 与 `trusted_now` 为校验器本地配置/可信参数，严禁作为调用方线缆字段传入）必须（MUST）编码为匹配 `^(0|[1-9][0-9]*)$` 且范围在 `0..=18446744073709551615` 的 JSON 字符串（受检十进制转换，避免 RFC 8785 §3.1 `2^53 - 1` 精度损失）。缺失或格式非法的 `not_before`/`not_after`、原始 JSON 数字、除 `"0"` 外的前导零、正负号、空白、小数、指数、溢出或未知授权影响字段一律必须（MUST）fail-closed（`AUTHORIZATION_INDETERMINATE`）。

## 3. 确定性 JCS 向量与双签测试夹具（跨语言 `NOT RUN`）

- **UTF-16 排序判别向量：** `{"😀":2,"":1}` —— `U+1F600`（`0xD83D 0xDE00`）排在 `U+E000`（`0xE000`）之前；标量值排序不符合规范。
- **双签输入构造：** 给定解码后的 `payload_bytes = base64url_no_pad_decode(envelope.payload)` 及双方各自的解码保护头 `hdr_d = base64url_no_pad_decode(envelope.signatures.owner_d.protected)` 与 `hdr_i = base64url_no_pad_decode(envelope.signatures.owner_i.protected)`（均校验为无尾换行的精确规范 UTF-8 RFC 8785 JCS 字节串，且保护头严格仅含 `{alg, kid, typ: "AIMBA-TRUST-CHAIN", v: 1}`），两份独立签名输入分别为：
  - `signing_input_d = AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr_d)) || hdr_d || u64_be(len(payload_bytes)) || payload_bytes`
  - `signing_input_i = AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr_i)) || hdr_i || u64_be(len(payload_bytes)) || payload_bytes`
- **规范 D/I 证明载荷（精确 UTF-8 JCS `payload_bytes`，无尾换行）与已核验 SHA-256：**
  - 基线（`73 / 12 / 9`，`not_before: "1797030000"`，`not_after: "1797033600"`，415 字节）：`{"audience":"memory.write","d_commit_cursor":"73","d_fence_generation":"12","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9","nonce":"nonce-0000000000000001","not_after":"1797033600","not_before":"1797030000","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}` -> `7a2a51cf184a34594c50d8d43f36c1f80d26aba95be5a3f55c5cbf55fd2af02e`
  - `2^53 - 1`（三计数器均为 `9007199254740991`，相同 `not_before`/`not_after`）：`0b59c24391f4522fa5ee4428bfe864d4282b9591b582b588086d9f9738b78661`
  - `2^53`（三计数器均为 `9007199254740992`，相同 `not_before`/`not_after`）：`bebff64a52aa23dd86a82807edfd820a1d0232084ba92c9b5ea9895dc677cd8e`
  - `2^64 - 1`（三计数器均为 `18446744073709551615`，相同 `not_before`/`not_after`）：`b1dd153ee9e3f6efaefd9d4118be41e14e6335b4745ffb3a2cf7e8673d8d7c4c`
- **确定性 Ed25519 双签复合信封夹具（`V1` 参考夹具；Python `cryptography` 实算验签通过，跨语言 `NOT RUN`）：** 使用非生产 RFC 8032 §7.1 测试专用 Ed25519 种子（`owner_d` Test 1 种子 `9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60`；`owner_i` Test 2 种子 `4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb`）对上述基线（`73 / 12 / 9`）`payload_bytes` 签名：
  - `owner_d` 测试公钥（`d-key-2026-01`，32 字节）：hex `d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a`（`base64url_no_pad`：`11qYAYKxCrfVS_7TyWQHOg7hcvPapiMlrwIaaPcHURo`）
  - `owner_i` 测试公钥（`i-key-2026-01`，32 字节）：hex `3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c`（`base64url_no_pad`：`PUAXw-hDiVqStwqnTRt-vJyYLM8uxJaMwM1V8Sr0Zgw`）
  - `hdr_d`（71 字节 JCS）：`{"alg":"Ed25519","kid":"d-key-2026-01","typ":"AIMBA-TRUST-CHAIN","v":1}` -> `protected`：`eyJhbGciOiJFZDI1NTE5Iiwia2lkIjoiZC1rZXktMjAyNi0wMSIsInR5cCI6IkFJTUJBLVRSVVNULUNIQUlOIiwidiI6MX0`
  - `hdr_i`（71 字节 JCS）：`{"alg":"Ed25519","kid":"i-key-2026-01","typ":"AIMBA-TRUST-CHAIN","v":1}` -> `protected`：`eyJhbGciOiJFZDI1NTE5Iiwia2lkIjoiaS1rZXktMjAyNi0wMSIsInR5cCI6IkFJTUJBLVRSVVNULUNIQUlOIiwidiI6MX0`
  - `envelope.payload`（`base64url_no_pad(payload_bytes)`）：`eyJhdWRpZW5jZSI6Im1lbW9yeS53cml0ZSIsImRfY29tbWl0X2N1cnNvciI6IjczIiwiZF9mZW5jZV9nZW5lcmF0aW9uIjoiMTIiLCJkX2lzc3Vlcl9pZCI6Imlzc3Vlci1vd25lci1kIiwiaV9pc3N1ZXJfaWQiOiJpc3N1ZXItb3duZXItaSIsImlfcGVybWlzc2lvbl9lcG9jaCI6IjkiLCJub25jZSI6Im5vbmNlLTAwMDAwMDAwMDAwMDAwMDEiLCJub3RfYWZ0ZXIiOiIxNzk3MDMzNjAwIiwibm90X2JlZm9yZSI6IjE3OTcwMzAwMDAiLCJwcmluY2lwYWxfaWQiOiJwcmluY2lwYWwtNDIiLCJzY29wZV9kaWdlc3QiOiJzaGEyNTY6YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYSIsInN1YmplY3QiOiJBSU1CQS1ESS1BVVRIT1JJVFktUFJPT0YiLCJ2ZXJzaW9uIjoxfQ`
  - `signing_input_d`（519 字节）SHA-256：`ef6f1d7e9e0e5aa9b12e91eb05bfeb9ba781f07c46a173fcb91d7afd70c34baa` -> `signatures.owner_d.signature`：`WJZcmsV0zIYF2--RLgKTvfc8oV7mgHNUdWNiflQivXGBIMSIjyjJ0oI_30hjOPQSb7AmD-Jyy86RGk6pEzh3Cw`
  - `signing_input_i`（519 字节）SHA-256：`4d4089c1216f64acabafac13ebbe83725fba3f6aa271abea43c1468915328491` -> `signatures.owner_i.signature`：`5a2tasuom9vKJ5toOsjyG3ifwn-YTBbAmLUsvYfGGfETH7dw9FvHETMIQmDC-terBNqKGDNt2mOZ92whm_JGCA`
  - 预期验签结果：双 Ed25519 签名均验签通过（`V1`：`UNBOUND -> VERIFIED`）；跨密钥验签（`owner_d` 公钥验 `sig_i` 或 `owner_i` 公钥验 `sig_d`）以及对 `payload`、`protected`、`signature` 的任意单字节篡改均必须失败（`V2`/`V14`：`REJECTED` / `AUTHORIZATION_INDETERMINATE`）。

## 4. 三项独立单调维度与持久 Nonce 防重放

- **正交维度：** `d_fence_generation`（D Forget 栅栏）、`i_permission_epoch`（I 权限/撤销纪元）与 `d_commit_cursor`（D 提交顺序）不得（MUST NOT）合并为泛化 `epoch`、联动递增或跨域比较。
- **持久 Nonce 去重：** 去重键按 `0x01 || u8(tag) || u32_be(len(val)) || val_utf8`（tag `1..6`）编码 `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)`，其中 `action` 必须（MUST）绑定自已签名 JCS `payload`（`payload.action`，或在受众作用域下为 `payload.audience`；严禁采信未认证调用方声明）。时间戳（`not_before`、`not_after`、`max_clock_skew`、`trusted_now`）为 `uint64` UTC Unix 秒；接收记录必须（MUST）在提交/披露线性化前原子持久化，并保留至 `trusted_now >= proof.not_after.checked_add(max_clock_skew)`（算术溢出必须（MUST）失败封闭为 `AUTHORIZATION_INDETERMINATE`）；记录不得（MUST NOT）提前清除。重放命中、持久化失败或顺序不确定均必须（MUST）fail-closed（`AUTHORIZATION_INDETERMINATE`）。

## 5. 密钥轮换宽限期裁定、时间边界、离线撤销与信任根防回滚

- **Phase 1 密钥宽限期裁定（在线实时鉴权与离线历史重放严格分离）：**
  - **SSOT-2 Phase 1 仲裁锚点（`Issue #4243`）：** 本节冻结 `09-security-governance` 唯一的 Phase 1 `GRACE` 策略、算法白名单与密钥状态枚举：（a）在线实时受保护请求（`LIVE_CREDENTIAL`）必须（MUST）仅接受 `ACTIVE` 密钥（及当前 `i_permission_epoch`）且必须（MUST）拒绝 `GRACE`（`V6` / `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`）、`RETIRED` 与 `REVOKED`——`SEC20-02` 与 `SEC14-01` 此前允许实时请求使用 `GRACE` 的条款已标记为 **SUPERSEDED**；（b）Phase 1 唯一非对称算法白名单严格为 `{Ed25519, ECDSA-P256-SHA256}`（默认 `Ed25519`；非规范别名 `{EdDSA, ES256, EcdsaP256Fixed}` 以及 `PS256`/`RS256`/`none`/`MD5`/`SHA-1`/`RSA-PKCS1v15-SHA1`/`HS*` 一律禁用/废止）；（c）Phase 1 唯一密钥状态枚举严格为 `{ACTIVE, GRACE, RETIRED, REVOKED}`（废止 `GRACE_VERIFY_ONLY` 与 `EMERGENCY_REVOKED`）。
  - **在线实时鉴权**必须（MUST）严格遵循 `principal-actor-and-authorization-contract.md`（要素 4）：校验器必须（MUST）强制要求活跃密钥与当前 `i_permission_epoch`，并相对当前 `trusted_now` 拒绝任何已过期或尚未生效的凭证；旧密钥/宽限密钥不得（MUST NOT）签发、颁发或授权新的实时受保护请求。
  - **离线只读归档/恢复回放**与实时鉴权严格分离：任何轮换重叠窗口均必须（MUST）具备已注册的起止宽限边界，密钥进入 `GRACE` 时必须（MUST）按 `audit-and-exception-governance.md` §1.1 同步锚定经认证的防回滚 `pre-GRACE` 独立 Witness 检查点（显式绑定 `grace_entered_at_checkpoint_seq == checkpoint_payload.checkpoint_seq`、`grace_entered_at_ledger_sequence == checkpoint_payload.covered_ledger_sequence` 与 `grace_entered_at_utc == checkpoint_payload.signed_at_utc` 且 `<= not_after`），未撤销旧密钥仅在同时满足以下全部四项条件时可（MAY）用于历史归档/恢复链重放验证：（1）验证落在已注册轮换重叠起止宽限边界内；（2）历史操作时间戳签入归档记录或证明信封载荷内，并与该归档记录具备密码学完整性绑定（严禁采信未认证调用方提供的时间戳）；（3）凭证签名的 `not_before`/`not_after` 有效窗口覆盖该已认证历史操作时间戳（且落于 `[not_before, grace_entered_at_utc)` 内）；（4）具备独立见证 `pre-GRACE` 存在性证明（`audit-and-exception-governance.md` §1.1）：该归档记录或证明信封经独立证明包含于上述经认证 `pre-GRACE` Witness 检查点（或更早连续 Witness 检查点，`checkpoint_seq <= grace_entered_at_checkpoint_seq` 且 `sequence_number <= grace_entered_at_ledger_sequence`、时间不晚于 `grace_entered_at_utc`），防止未吊销 `GRACE` 密钥倒签新的历史记录。缺少或未认证的历史时间戳绑定、缺少或超切点的独立见证 `pre-GRACE` 存在性证明（含倒签 `GRACE` 密钥记录）、相对绑定历史时间戳已过期/尚未生效的凭证，或超出已注册宽限边界的验证，一律必须（MUST）fail-closed 拒绝（`AUTHORIZATION_INDETERMINATE`）。
  - **撤销优先与前向对齐范围：** 撤销严格优先于宽限期：已撤销密钥必须（MUST）立即拒绝，宽限期不得（MUST NOT）延长撤销密钥权限或绕过过期 `i_permission_epoch`。规范前向对齐说明：本契约作为候选规范冻结上述实时鉴权与离线重放区分、已认证历史时间戳绑定及宽限边界规则；基线文档 `scope-and-revocation-policy.md`（§16–§17）与 `principal-actor-and-authorization-contract.md`（要素 3–4）的对应同步已在后续收敛 PR（`#4212`）中对齐。
- **时间边界与离线撤销：** 要求采用 `uint64` UTC Unix 秒、`not_before < not_after`、满足硬上限 `0 < max_clock_skew <= 300` 秒（`300s` 硬上限；暂定默认基线 `30s` `[TO_VALIDATE]`）的有限 `max_clock_skew` 及受检 `uint64` 时间算术（`max_clock_skew == 0`、`> 300` 或溢出必须失败封闭为 `AUTHORIZATION_INDETERMINATE`）；超界偏差或不可信时钟回退必须（MUST）fail-closed，时钟校正不得（MUST NOT）延长密钥或 Nonce 保留窗口。断网校验器不得（MUST NOT）凭过期撤销态或宽限密钥授权新实时请求；恢复须经认证连续撤销高水位对齐（断序/回退返回 `POLICY_UNAVAILABLE`）。
- **信任根防回滚：** `IssuerTrustRegistry` 必须（MUST）携带与注册表摘要绑定的签名单调递增 `trust_root_version`；消费方必须（MUST）拒绝更低版本、同版本摘要分叉或无签名版本跃迁。消费方必须（MUST）在严格独立于被还原状态回滚域之外的抗回滚权威存储/独立信任边界中维护最高已认证的 `(trust_root_version, registry_digest)` 高水位锚点（防止快照与本地高水位一并回滚），并在启动、故障恢复及状态还原（restore）后执行经认证的高水位对账，通过后方可接受任何权威证明；独立高水位锚点缺失、损坏、不可读、未认证、低版本或同版本分叉均必须（MUST）fail-closed（`POLICY_UNAVAILABLE`）。

## 6. 可机检边界矩阵（`V1`–`V14`，跨语言状态：`NOT RUN`）

| 用例 | 前提条件 / 触发条件 | 预期 Fail-Closed 结果 |
|---|---|---|
| `V1` | 共享 JCS `payload` 的有效 D+I Ed25519 双签且 `protected` 头严格仅含 `{alg,kid,typ,v}`（锚定 §3 确定性 Ed25519 双签复合信封夹具） | `UNBOUND -> VERIFIED`（仅单次绑定请求） |
| `V2` | 伪造或篡改 `owner_d` 或 `owner_i` 签名 | `REJECTED`（`AUTHORIZATION_INDETERMINATE`） |
| `V3` | Storage 尝试本地 `MAX+1` 自签发 `d_fence_generation` | `REJECTED`（强制 D 签名代际） |
| `V4` | 互换、合并或跨维度比较 `d_fence_generation` / `i_permission_epoch` / `d_commit_cursor` | `REJECTED`（禁止跨维度数值强转） |
| `V5` | 重放 `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)` 元组 | `REJECTED`（`AUTHORIZATION_INDETERMINATE`） |
| `V6` | 未撤销宽限密钥用于新的实时受保护请求 | `REJECTED`（强制活跃密钥与当前 `i_permission_epoch`） |
| `V7` | 离线只读历史归档/恢复链重放中的未撤销宽限密钥：（a）处于已注册轮换重叠起止宽限边界内、归档/信封载荷内含已签名且密码学完整性绑定的历史操作时间戳、受签名 `not_before`/`not_after` 覆盖且落于 `[not_before, grace_entered_at_utc)` 内，**且**具备独立见证 `pre-GRACE` 存在性证明（`audit-and-exception-governance.md` §1.1，`checkpoint_seq <= grace_entered_at_checkpoint_seq`、`sequence_number <= grace_entered_at_ledger_sequence`）；对比 （b）缺少/未认证历史时间戳绑定、缺少或超切点的独立见证 `pre-GRACE` 存在性证明（含倒签 `GRACE` 密钥记录）、相对绑定时间戳已过期/尚未生效、超出已注册宽限边界或用于在线实时鉴权 | （a）`VERIFIED`（仅限离线历史重放）；（b）`REJECTED`（`AUTHORIZATION_INDETERMINATE`） |
| `V8` | 仍处于轮换宽限期内的已撤销密钥 | `REJECTED`（撤销严格优先于宽限期） |
| `V9` | 非法时间边界（`not_before >= not_after`）、超界 `max_clock_skew` 或 `uint64` 溢出 | `REJECTED`（`AUTHORIZATION_INDETERMINATE`） |
| `V10` | 断网校验器持过期或断序撤销状态处理实时请求 | `REJECTED`（`POLICY_UNAVAILABLE`） |
| `V11` | `trust_root_version` 回退、同版本摘要分叉、无签名跃迁、跨重启/恢复/还原或快照与本地状态联合回滚（相对还原回滚域外的独立抗回滚高水位权威），或独立高水位锚点缺失/损坏/不可读/未认证 | `REJECTED`（`POLICY_UNAVAILABLE`；拒绝信任根回滚） |
| `V12` | 线性化前持久 Nonce 存储不可用 | `REJECTED`（`AUTHORIZATION_INDETERMINATE`；零受保护副作用） |
| `V13` | 缺失 `owner_d` 或 `owner_i` 签名 | `REJECTED`（`AUTHORIZATION_INDETERMINATE`；双签缺一不可） |
| `V14` | 跨域替代（`d_issuer_id == i_issuer_id` 或共用密钥） | `REJECTED`（`AUTHORIZATION_INDETERMINATE`） |
