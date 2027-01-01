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
        - "14-ai-development/work-items/AID-2027-466/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 Issue #3769 的中文镜像（锁定 Root blob SHA 36dddee9fd94f2a3e1dd2c3db0c6ba6924cc61c9）；待 Owner 裁决与运行时核验。"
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
    canonical_status: Candidate
    canonical_scope: "phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract"
    canonical_scope_id: "security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract"
    canonical_scope_keywords:
      - "sec20-02"
      - "trusted-key"
      - "algorithm-allowlist"
      - "fail-closed-verifier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    en: "docs/en/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
---
# Phase 1 TrustedKey 不可变生命周期、算法白名单与 Fail-Closed 验签器契约
- 源规范：[规范性原文](../../../09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md) | 源版本: 36dddee9fd94f2a3e1dd2c3db0c6ba6924cc61c9 | 责任人：Owner I（主责，Security/Auth/Isolation）；Owner A/D/H（跨域联审） | 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3769`（`SEC20-02`）；关联不变量 `I-13`、`I-22`、`I-23`、`I-24`。 | 基线锚点：`09-security-governance/threat-model-and-adversarial-test-plan.md`、`09-security-governance/audit-and-exception-governance.md`。
## 1. 范围、非重叠边界与基线锚点
本 Stage 1 纯架构契约收口 Issue `#3769`（`SEC20-02`，源自基线 `origin/release/2026-12-10 @ acf223d17` 并对齐至目标分支 `origin/release/2026-12-11`；关联不变量 `I-13`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。
- **严格非重叠边界**：不重复 SEC12-05（KeyDestructionReceipt 密码学擦除）或 SEC20-06（JCS UTF-16 规范化），专攻 Phase 1 `TrustedKey` 复合主键不可变性、严格非对称算法白名单、生命周期状态迁移（含紧急即时吊销）、`LIVE_CREDENTIAL` 与 `HISTORICAL_AUDIT` 验证分离（继承 `audit-and-exception-governance.md` §1.1–§1.2），以及 `UNKNOWN -> FAIL_CLOSED_DENY` 验签器裁决语义。
### 1.1 精确基线缺口锚点
- `09-security-governance/threat-model-and-adversarial-test-plan.md`（L25、L40 `TM-04`、L46–60 Phase 1 `TrustedKey` 结构、L75–77 `ADV-05..07` `NOT RUN`、L90 `OPEN` 阻塞 `MO-2`）。
- `09-security-governance/audit-and-exception-governance.md`（§1.1 经 Witness 锚定的退役前历史审计连续性、§1.2 `AUDIT_UNAVAILABLE` 场景下的紧急吊销墓碑持久化、§3 密钥生命周期治理）。
- 现有文档仅勾勒基础字段，尚未在独立规范契约中定义不可变 `(key_id, key_version)` 与强算法白名单、显式生命周期状态机转换表、`LIVE_CREDENTIAL` 与 `HISTORICAL_AUDIT` 验证边界，以及 `UNKNOWN -> FAIL_CLOSED_DENY` 强制裁决边界。
## 2. 防范的生产故障模式
1. **FM-01（算法混淆 / `alg: none` / 弱哈希绕过）**：验签器在非对称验签路径接受 `alg: none`、SHA-1 或对称 `HS*` 算法（对照 RFC 8725、GHSA-c7hr-j4mj-j2w6）。
2. **FM-02（已吊销密钥在 `not_after` 前仍被放行或受 `GRACE` 延迟）**：仅检查过期时间窗而未强制即时不可逆 `REVOKED` 终态（违背 `I-13`）。
3. **FM-03（原地覆写 `(key_id, key_version)` 公钥材料）**：复用或篡改公钥材料破坏审计归因并引入密钥替换风险。
4. **FM-04（未知/畸形输入或倒签历史记录下验签器 Fail-Open）**：未知密钥 ID、畸形签名、吊销源不可达或倒签的退役后记录退化为模糊布尔放行，而非 Fail-Closed（`DENY_VERIFIER_UNKNOWN` / `DENY_AUDIT_CONTINUITY_VIOLATION`）。
## 3. 字段级规范契约
### 3.1 `Phase1TrustedKeyRecordV1`
复合主键 `(key_id, key_version)` 必须 (MUST) 全局不可变，严禁 (MUST NOT) 原地覆写公钥材料或算法参数（`ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT`）。
`algorithm_allowlist` 必须 (MUST) 严格限定为 `{Ed25519, ECDSA-P256-SHA256}`（默认 `Ed25519`；依 Issue `#4243` SSOT-2 仲裁确立为 Phase 1 唯一白名单，废止非规范别名 `EdDSA`、`ES256`、`EcdsaP256Fixed`）；必须 (MUST) 显式禁止 `PS256`、`RS256`、`none`、MD5、SHA-1、`RSA-PKCS1v15-SHA1` 及一切对称 `HS*` 算法混入非对称验签路径（`ERR_SEC20_02_ALGORITHM_FORBIDDEN` / 上游 `DENY_INVALID_ALGORITHM`；对照 RFC 8725 与 CVE-2022-21449）。
| 字段 | 规范约束 | Fail-Closed 错误码 |
|---|---|---|
| `(key_id, key_version)` | 全局唯一、不可变的签发者命名空间 `key_id`，配对同一签发者谱系内严格正整数单调递增 `key_version` | `ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT` |
| `public_key_material` | 与声明算法匹配的显式原始/SPKI 公钥字节；非空且不可变 | `DENY_VERIFIER_UNKNOWN` / `DENY_UNTRUSTED_KEY` |
| `algorithm_allowlist` | 严格限定 `{Ed25519, ECDSA-P256-SHA256}`；禁止 `PS256`、`RS256`、`none`、MD5、SHA-1、`RSA-PKCS1v15-SHA1`、`HS*` 及非规范别名（`#4243`） | `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM` |
| `not_before` / `not_after` | 显式 UTC 有效时间窗（`not_before < not_after`），使用本地校验器配置的 `max_clock_skew_sec` 并受硬上限 `0 < max_clock_skew_sec <= 300` 秒约束（暂定默认基线 `30s` `[TO_VALIDATE]`），按 checked `uint64` 算术校验 | `DENY_VERIFIER_UNKNOWN` |
| `rotation_grace_window` | 仅限未撤销旧密钥离线历史归档/恢复重放验签（`GRACE_HISTORICAL_REPLAY` / `OFFLINE_HISTORICAL_REPLAY`，`#4243` SSOT-2 仲裁 + `#3220` A1 / `V7`：处于宽限边界内、具备经认证且完整性绑定的历史时间戳、凭据 `not_before`/`not_after` 覆盖该时间戳）；默认时长标注 `[TO_VALIDATE]`（`I-22`）；`GRACE` 期间禁止新签发与实时受保护请求（`LIVE_CREDENTIAL`） | `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` |
| `revocation_status` | Phase 1 唯一枚举 `{ACTIVE, GRACE, RETIRED, REVOKED}`（`#4243`，废止 `GRACE_VERIFY_ONLY`/`EMERGENCY_REVOKED`），附带 `retired_at`（`RETIRED`）或 `revoked_at` + `revocation_reason`（`REVOKED`）元数据 | `ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED` |
### 3.2 `TrustedKeyLifecycleTransitionContractV1`
正常轮换必须 (MUST) 遵循 `ACTIVE -> GRACE -> RETIRED`，紧急泄露吊销必须 (MUST) 允许直接从 `ACTIVE`、`GRACE` 或 `RETIRED` 即时迁移至终态 `REVOKED`。终态 `REVOKED` 必须 (MUST) 不可逆且必须 (MUST) 无条件覆盖未来 `not_after` 时间戳。紧急 `REVOKED` 迁移即使在审计账本不可用时也必须 (MUST) 立即在独立持久化 `TrustedKey` 安全控制权威中写入单调吊销墓碑（`audit-and-exception-governance.md` §1.2）。
| 当前状态 | 触发事件 | 要求下一状态 | 规范规则与失败结果 |
|---|---|---|---|
| `ACTIVE` | 正常密钥轮换 | `GRACE` | 新签发切换至最新 `ACTIVE` 密钥；旧密钥进入仅限离线历史归档/恢复重放的有限 `GRACE` 窗口（`#4243`；禁止用于新签发且 `LIVE_CREDENTIAL` 必须拒绝）；须完成持久化审计与 Witness 检查点锚定（失败返回 `AUDIT_UNAVAILABLE`）。 |
| `ACTIVE` | 紧急泄露 / 吊销 | `REVOKED` | 跳过 `GRACE` 直接即时吊销；即使在 `AUDIT_UNAVAILABLE` 下也在独立权威中持久化单调吊销墓碑。 |
| `GRACE` | 宽限期正常届满 | `RETIRED` | 锚定经认证的退役前 Witness 检查点（`retired_at <= not_after`、`retired_at_checkpoint_seq`、`retired_at_ledger_sequence = covered_ledger_sequence`）。 |
| `GRACE` | 紧急泄露 / 吊销 | `REVOKED` | 即时吊销并覆盖 `not_after`；在独立权威中持久化单调吊销墓碑。 |
| `RETIRED` | 退役后泄露 / 吊销 | `REVOKED` | 即时不可逆吊销，按 `audit-and-exception-governance.md` §1.1–§1.2 吊销受影响时间线。 |
| `RETIRED` | 尝试恢复至 `ACTIVE` / `GRACE` | `DENY` | 非法迁移（`ERR_SEC20_02_LIFECYCLE_VIOLATION`）。 |
| `REVOKED` | 任何迁移或恢复尝试 | `DENY` | 不可逆终态（`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`）；无条件覆盖未来 `not_after`。 |
必须 (MUST) 显式分离三种验签用途：
- `LIVE_CREDENTIAL`：**SSOT-2 仲裁（`Issue #4243`）** — 必须 (MUST) **仅接受 `ACTIVE` 密钥**（新签发与实时受保护请求必须 (MUST) 使用最新 `ACTIVE` 密钥及当前 `i_permission_epoch`）；必须 (MUST) 拒绝 `GRACE`（`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `AUTHORIZATION_INDETERMINATE` / `V6`；此前实时 `GRACE` 放行条款已标记为 **SUPERSEDED**）、`RETIRED`（`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`）与 `REVOKED`（`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`）。
- `GRACE_HISTORICAL_REPLAY`（`OFFLINE_HISTORICAL_REPLAY` / `GRACE` 边界）：严格限用于未撤销 `GRACE` 旧密钥的离线只读历史归档/恢复重放验签（`scope-and-revocation-policy.md` §16–§17、`di-authority-proof-envelope-and-key-rotation-contract.md` §5 `V7`、`#3220` A1）。仅当以下全部四项条件同时成立时方可通过验证：（1）验证发生于已注册的 `rotation_grace_window` 起止边界内；（2）历史操作时间戳签入归档记录或证明信封载荷内部，并与该归档记录密码学完整性绑定（严禁由调用方传入）；（3）凭据自身签名包含的 `not_before`/`not_after` 区间覆盖该经认证历史时间戳（且落于 `[not_before, grace_entered_at_utc)` 内）；且（4）具备独立见证 `pre-GRACE` 存在性证明（`audit-and-exception-governance.md` §1.1），证明该记录已包含于 `ACTIVE -> GRACE` 时锚定的经认证 `pre-GRACE` Witness 检查点（`checkpoint_seq <= grace_entered_at_checkpoint_seq`、`sequence_number <= grace_entered_at_ledger_sequence`，防止未吊销 `GRACE` 密钥倒签历史记录）。任何将 `GRACE` 密钥用于新签发或 `LIVE_CREDENTIAL` 验签、超出已注册宽限边界、缺少经认证且完整性绑定的历史时间戳、缺少或超切点的独立见证 `pre-GRACE` 存在性证明（含倒签 `GRACE` 密钥记录）、凭据时间窗未覆盖该时间戳，或已迁移至 `REVOKED`（`REVOKED` 严格覆盖 `GRACE`）的情况均必须 (MUST) Fail-Closed 拒绝（`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `ERR_SEC20_02_KEY_REVOKED` / `DENY_VERIFIER_UNKNOWN`）。
- `HISTORICAL_AUDIT`：显式继承 `09-security-governance/audit-and-exception-governance.md` §1.1 作为权威验证契约。正常 `RETIRED` 密钥允许 (MAY) 仅用于校验：（a）`recorded_at_utc` 落于 `[not_before, retired_at)` 且 `sequence_number <= retired_at_ledger_sequence` 并经独立证明包含于认证退役前 Witness 检查点（`checkpoint_seq <= retired_at_checkpoint_seq`）的历史审计记录；以及（b）连续 Witness 链中 `signed_at_utc` 落于 `[not_before, retired_at)` 且 `checkpoint_seq <= retired_at_checkpoint_seq`（`covered_ledger_sequence <= retired_at_ledger_sequence`）的历史 Witness 检查点。任何 `RETIRED` 密钥对切换后或倒签记录（`sequence_number > retired_at_ledger_sequence`）、切换后检查点（`checkpoint_seq > retired_at_checkpoint_seq` 或 `covered_ledger_sequence > retired_at_ledger_sequence`）、超窗时间戳、`REVOKED` 或未知签发者，以及非单调/歧义分叉检查点重放的签名均必须 (MUST) Fail-Closed 拒绝（`DENY_AUDIT_CONTINUITY_VIOLATION` / `ERR_SEC20_02_KEY_REVOKED` / `DENY_VERIFIER_UNKNOWN`）。
未标定的默认 `rotation_grace_window` 时长与暂定 `clock_skew_tolerance` 基线（`scope-and-revocation-policy.md` §16 硬上限 `0 < max_clock_skew_sec <= 300` 秒内的默认 `30s`）必须 (MUST) 标注 `[TO_VALIDATE]`（`I-22`）。
### 3.3 `FailClosedVerifierOutcomeContractV1`
禁用或不匹配的算法必须 (MUST) Fail-Closed 返回 `ERR_SEC20_02_ALGORITHM_FORBIDDEN`（`DENY_INVALID_ALGORITHM`），而任何密钥缺失/不可信、签名编码畸形、时间窗越界或吊销源不可达均必须 (MUST) 映射到 `UNKNOWN -> FAIL_CLOSED_DENY`（P0 规范错误码 `DENY_VERIFIER_UNKNOWN`，兼容 `DENY_UNTRUSTED_KEY`）。
严禁 (MUST NOT) 静默降级、跳过验签或返回模糊布尔值。
## 4. Fail-Closed 错误码、上游兼容性与可证伪验收门禁
| SEC20-02 规范错误码 | 上游基线错误码（`threat-model` / `audit-and-exception`） | 规范触发条件 |
|---|---|---|
| `DENY_VERIFIER_UNKNOWN` | `UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_UNTRUSTED_KEY`（`ADV-05`、`ADV-07`） | 密钥或材料缺失、签名编码畸形、时间窗越界，或吊销/验签元数据不可达 |
| `ERR_SEC20_02_ALGORITHM_FORBIDDEN` | `DENY_INVALID_ALGORITHM`（`ADV-05`） | `alg: none`、MD5、SHA-1、`RSA-PKCS1v15-SHA1`、对称 `HS*` 或未列入白名单/不匹配的算法 |
| `ERR_SEC20_02_KEY_REVOKED` | `DENY_KEY_REVOKED`（`ADV-06`、`audit-and-exception-governance.md` §1.2） | 密钥处于不可逆 `REVOKED` 状态（覆盖 `not_after` 与 `AUDIT_UNAVAILABLE`） |
| `ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT` | `DENY`（`threat-model` §3 `key_version` 冲突） | 对既有 `(key_id, key_version)` 重复写入或原地篡改公钥/算法参数 |
| `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` | `REJECTED`（`V6` / `AUTHORIZATION_INDETERMINATE`，`#4243`） | `GRACE` 密钥被用于新签发或在线 `LIVE_CREDENTIAL` 验签 |
| `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` | `DENY`（`threat-model` §3 `RETIRED` 实时拒绝） | `RETIRED` 密钥被用于新签发或 `LIVE_CREDENTIAL` 验签 |
| `ERR_SEC20_02_LIFECYCLE_VIOLATION` | `DENY`（`audit-and-exception-governance.md` §3） | 非法状态迁移（如将 `RETIRED` 恢复至 `ACTIVE`/`GRACE`） |
| `DENY_AUDIT_CONTINUITY_VIOLATION` | 原样继承（`audit-and-exception-governance.md` §1.1） | 历史审计序列/检查点截断越界、倒签、非单调 Witness 更新或分叉歧义 |
1. **`GATE-SEC20-02-01`**：验证非法算法（`alg: none`、SHA-1、`HS256` 混淆）在进入验签核心前 100% 拒绝并返回 `ERR_SEC20_02_ALGORITHM_FORBIDDEN`（`DENY_INVALID_ALGORITHM`；对应 `ADV-05`）。
2. **`GATE-SEC20-02-02`**：验证紧急直接 `ACTIVE -> REVOKED`、`GRACE -> REVOKED` 与 `RETIRED -> REVOKED` 迁移即使在 `AUDIT_UNAVAILABLE` 下仍持久化单调墓碑，并对后续 `LIVE_CREDENTIAL` 与 `HISTORICAL_AUDIT` 验签 100% 拒绝且返回 `ERR_SEC20_02_KEY_REVOKED`（`DENY_KEY_REVOKED`），即使 `now < not_after`（对应 `ADV-06`）。
3. **`GATE-SEC20-02-03`**：验证 `GRACE` 密钥在 `LIVE_CREDENTIAL` 被拒（`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`，`#4243`）且仅在满足全部四项 `V7` 条件（含 `audit-and-exception-governance.md` §1.1 独立见证 `pre-GRACE` 存在性证明）的离线历史归档/恢复重放中放行；验证 `RETIRED` 密钥在 `LIVE_CREDENTIAL` 被拒（`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`），在 `HISTORICAL_AUDIT` 仅对经认证退役前 Witness 检查点锚定的记录（`sequence_number <= retired_at_ledger_sequence`、`[not_before, retired_at)`）与检查点（`checkpoint_seq <= retired_at_checkpoint_seq` 且 `covered_ledger_sequence <= retired_at_ledger_sequence`、`[not_before, retired_at)`）放行，并拒绝 `covered_ledger_sequence > retired_at_ledger_sequence` 的检查点、倒签切换后记录/检查点、非单调 Witness 更新、`covered_ledger_sequence` 回退、同 `checkpoint_seq` 冲突根分叉歧义、`REVOKED`/未知签发者与检查点重放（`DENY_AUDIT_CONTINUITY_VIOLATION`）。
4. **`GATE-SEC20-02-04`**：验证验签器遭遇未知 `key_id`、畸形签名或元数据不可达时严格输出 `DENY_VERIFIER_UNKNOWN`（对应 `ADV-07`）。
5. **`GATE-SEC20-02-05`**：验证同一 `(key_id, key_version)` 的重复写入或公钥篡改尝试被契约判定为非法冲突（`ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT`）。
6. **`GATE-SEC20-02-06`**：验证 Root、EN 与 zh-CN 规范字段、状态机转换表、错误码兼容性表、RFC 2119 动词与 `[TO_VALIDATE]` 标注 100% 对等（`I-23`/`I-24`）。
## 5. 外部权威参考
- [RFC 8725: JSON Web Token Best Current Practices](https://www.rfc-editor.org/info/rfc8725/) | [RFC 8032: Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/) | [NIST SP 800-57 Part 1 Rev. 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final) | [The Update Framework (TUF) Specification](https://theupdateframework.github.io/specification/latest/) | [NVD CVE-2022-21449: Java ECDSA Psychic Signatures](https://nvd.nist.gov/vuln/detail/cve-2022-21449) | [GHSA-c7hr-j4mj-j2w6: PyJWT Algorithm Confusion](https://github.com/advisories/GHSA-c7hr-j4mj-j2w6)
