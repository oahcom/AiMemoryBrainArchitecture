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
        - "14-ai-development/work-items/AID-2027-128/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3404 的 Stage 1 候选安全契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "phase1-key-algorithm-versioning-and-grace-revocation-contract"
    canonical_scope_id: "security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract"
    canonical_scope_keywords:
      - "signing-key-registry"
      - "algorithm-binding"
      - "grace-revocation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md"
    en: "docs/en/09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md"
---

# Phase 1 静态签名密钥注册表、算法绑定、7 步验签前序与不可逆宽限吊销契约

- 源规范：[规范性原文](../../../09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md)
- 源版本：7d116c24d7def59e716fd1b316931420f17fba07
- 责任人：Owner I（主责）；Owner H（BMCP 认证头联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3404`（`SEC14-01`）；同域政策前伞单 `#1872`；不变量 `I-13`、`I-16`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/principal-actor-and-authorization-contract.md`（第 58、274、343、353 行）。

## 1. 范围与 Phase 1 边界

本契约定义 Phase 1 静态签名密钥注册、单算法绑定、确定性验签前序、有界宽限验签与不可逆吊销的规范边界。本契约不冻结运行时 Rust 类型、存储引擎或 Phase 2 自动 KMS/JWKS 轮换编排（`rust-impl-out-of-scope`）。

## 2. `Phase1KeyAlgorithmRegistry` 字段契约

每个 Phase 1 验签器必须（MUST）加载显式本地静态 `Phase1KeyAlgorithmRegistry`，严禁（MUST NOT）执行隐式远程 JWKS 拉取或动态网络信任发现。

| 字段 | 契约与 Fail-Closed 规则 |
|---|---|
| `phase_scope` | 固定枚举 `"PHASE_1_LOCAL_STATIC"`；任何其他取值必须（MUST）Fail-Closed 拒绝。 |
| `registry_version` | 跨注册表更新原子传播的权威单调递增无符号整数（`u64`）序列号；验签器在信任本地 `key_state` 前必须（MUST）校验序列连续性与权威吊销新鲜度，任何回滚（`incoming_version < active_version`）、序列不匹配或过期/未校验的注册表快照必须（MUST）Fail-Closed 拒绝。 |
| `min_key_version` | 全局最低可接受密钥版本（`u64`）；跨注册表更新必须（MUST）严格单调非递减（`incoming_min_key_version >= active_min_key_version`）以防止密钥版本降级，任何降级尝试或 `key_version < min_key_version` 的密钥必须（MUST）Fail-Closed 拒绝。 |
| `max_grace_window_seconds` | 硬上限 `<= 604800`（7 天）；严禁（MUST NOT）接受无界或超限宽限窗口。 |
| `keys[].kid` | 严格正则 `^[A-Za-z0-9_-]{8,64}$`；严禁（MUST NOT）允许 `/`、`..`、`?`、`#`、空白符或控制字符。 |
| `keys[].key_version` | 与 `kid` 1:1 绑定的权威注册表条目 `u64` 密钥版本（绝不取自不可信令牌声明）；缺失、畸形或 `< min_key_version` 的条目必须（MUST）Fail-Closed 拒绝。 |
| `keys[].bound_alg` | 严格 `1 key = 1 bound_alg`；Phase 1 唯一白名单仅允许 `{Ed25519, ECDSA-P256-SHA256}`（默认 `Ed25519`；原 `EdDSA`/`ES256`/`PS256` 列表依 Issue `#4243` SSOT-2 仲裁标记为 **SUPERSEDED**）。严禁（MUST NOT）允许 `PS256`、`RS256`、`none`、`MD5`、`SHA-1`、`RSA-PKCS1v15-SHA1` 与 `HS256`/`HS384`/`HS512`。 |
| `keys[].forbidden_header_params` | 任何携带 `jwk`、`jku`、`x5u`、`x5c` 或未识别 `crit` 扩展的令牌必须（MUST）立即拒绝。 |
| `keys[].key_state` | Phase 1 唯一单向状态机枚举 `{ACTIVE, GRACE, RETIRED, REVOKED}`（`ACTIVE -> GRACE -> RETIRED \| REVOKED` 及直接 `ACTIVE -> REVOKED`；原别名 `GRACE_VERIFY_ONLY` 与 `EMERGENCY_REVOKED` 依 Issue `#4243` SSOT-2 仲裁标记为 **SUPERSEDED**）。紧急泄露吊销立即生效，无需等待宽限期；终态严禁（MUST NOT）逆向迁移。 |
| `keys[].originator_cutoff_utc` | 进入 `GRACE` 时冻结作为离线历史重放宽限起算基准并配对 `grace_window_seconds <= max_grace_window_seconds`；在线实时受保护请求必须（MUST）Fail-Closed 拒绝 `GRACE`（`#4243` / `V6`），离线历史重放令牌中任何 `iat > originator_cutoff_utc` 或 `now_utc > originator_cutoff_utc + grace_window_seconds` 必须（MUST）立即拒绝。 |

## 3. 不可逆宽限吊销状态机

1. `ACTIVE` 在满足 `key_version >= min_key_version` 时可（MAY）签发新令牌并验签在线实时令牌（`LIVE_CREDENTIAL`），并可（MAY）迁移至 `GRACE`（计划轮换）或直接迁移至 `REVOKED`（紧急泄露立即吊销，对齐 `principal-actor-and-authorization-contract.md`：吊销立即优先）。
2. `GRACE`（依 Issue `#4243` 取代 `GRACE_VERIFY_ONLY`）冻结 `originator_cutoff_utc`（宽限起算基准）并满足 `0 < grace_window_seconds <= max_grace_window_seconds <= 604800`，进入 `GRACE` 时必须（MUST）按 `audit-and-exception-governance.md` §1.1 同步锚定经认证的防回滚 `pre-GRACE` 独立 Witness 检查点，显式绑定 `grace_entered_at_utc == checkpoint_payload.signed_at_utc`（`<= not_after`）、`grace_entered_at_checkpoint_seq == checkpoint_payload.checkpoint_seq` 与 `grace_entered_at_ledger_sequence == checkpoint_payload.covered_ledger_sequence`，严禁（MUST NOT）签发新令牌，且**严禁（MUST NOT）验签在线实时受保护请求**（`LIVE_CREDENTIAL` 必须依据 `di-authority-proof-envelope-and-key-rotation-contract.md` §5 `V6` Fail-Closed 拒绝 `GRACE`；原实时 `GRACE` 放行条款已标记为 **SUPERSEDED**）。`GRACE` 仅可（MAY）验签同时满足全部四项 `V7` 条件的离线只读历史归档/恢复重放：(1) 处于已注册宽限边界内（`iat <= originator_cutoff_utc` 且 `now_utc <= originator_cutoff_utc + grace_window_seconds`）；(2) 历史操作时间戳签入归档记录或证明信封载荷内并受密码学完整性绑定（绝不由调用方提供）；(3) 凭证签名的 `not_before`/`not_after` 区间覆盖该已认证历史时间戳且落于 `[not_before, grace_entered_at_utc)` 内；(4) 具备独立见证 `pre-GRACE` 存在性证明（`audit-and-exception-governance.md` §1.1：`checkpoint_seq <= grace_entered_at_checkpoint_seq` 且 `sequence_number <= grace_entered_at_ledger_sequence`、时间不晚于 `grace_entered_at_utc`，防止未吊销 `GRACE` 密钥倒签历史记录）；时间戳缺失、可信时钟不可用或缺少/超切点的独立见证 `pre-GRACE` 存在性证明（含倒签 `GRACE` 密钥记录）必须（MUST）Fail-Closed 拒绝。
3. `RETIRED` 与 `REVOKED`（依 Issue `#4243` 取代 `EMERGENCY_REVOKED`）为不可逆终态（经由 `GRACE -> RETIRED | REVOKED` 或直接 `ACTIVE -> REVOKED` 进入）；任何重新激活、回滚 `registry_version` 或降低 `min_key_version` 的尝试必须（MUST）Fail-Closed 拒绝。吊销状态迁移必须（MUST）随严格递增的权威 `registry_version` 序列原子传播；验签器严禁（MUST NOT）依赖未经校验的本地 `key_state`，且对过期或未核验的注册表快照必须（MUST）Fail-Closed 拒绝。对已吊销密钥的重复吊销更新必须（MUST）保持幂等（`I-16`）。

## 4. 严格 7 步验签前序

验签器在信任任何凭证前必须（MUST）按以下严格顺序执行：

1. **结构与头长度边界校验**：在解析载荷声明前拒绝畸形令牌编码或超长头部。
2. **禁令头参数扫描**：立即拒绝包含 `jwk`、`jku`、`x5u`、`x5c`、未识别 `crit`、`alg == "none"`、`HS*`、`RS256`、`PS256`、`MD5`、`SHA-1`、`RSA-PKCS1v15-SHA1` 或任何 `{Ed25519, ECDSA-P256-SHA256}` 之外算法的令牌（`#4243`）。
3. **静态 `kid` 正则与纯内存查表**：按 `^[A-Za-z0-9_-]{8,64}$` 校验 `kid`，仅在内存中查询 `Phase1KeyAlgorithmRegistry`，零外部网络 I/O 且零文件路径拼接。
4. **状态机与算法绑定前置校验**：首先校验权威吊销新鲜度与 `registry_version` 序列有效性（对任何过期或未经校验的本地注册表快照均 Fail-Closed 拒绝，而非依赖未校验的本地 `key_state`），随后验证 `header.alg === key.bound_alg`（限定于 `{Ed25519, ECDSA-P256-SHA256}`）与 `keys[].key_version >= min_key_version`。对于在线实时受保护请求（`LIVE_CREDENTIAL`），必须严格要求 `key_state == ACTIVE` 并对 `GRACE`、`RETIRED` 与 `REVOKED` 执行 Fail-Closed 拒绝（`#4243` / `V6`）。仅限离线只读历史归档/恢复重放路径，当且仅当同时满足全部四项 `V7` 条件时 `key_state == GRACE` 方可继续：(1) `0 < grace_window_seconds <= max_grace_window_seconds <= 604800`、`iat <= originator_cutoff_utc` 且 `now_utc <= originator_cutoff_utc + grace_window_seconds`；(2) 历史操作时间戳签入归档记录或证明信封载荷并受密码学完整性绑定；(3) 该已认证历史时间戳落于签名 `not_before`/`not_after` 及 `[not_before, grace_entered_at_utc)` 内；(4) 通过进入 `GRACE` 时锚定的独立见证 `pre-GRACE` 存在性证明校验（`audit-and-exception-governance.md` §1.1：`checkpoint_seq <= grace_entered_at_checkpoint_seq` 且 `sequence_number <= grace_entered_at_ledger_sequence`、时间不晚于 `grace_entered_at_utc`）；任一时间戳、可信时钟或独立见证 `pre-GRACE` 存在性证明缺失、无效或超切点（含倒签 `GRACE` 密钥记录）均必须 Fail-Closed 拒绝。
5. **密码学验签**：仅当步骤 1–4 全部通过后方可执行密码学签名校验。
6. **声明时间窗口与受众校验**：按可信时钟与作用域边界校验 `exp`、`nbf`、`iss`、`aud`（`I-13`）。
7. **防预言机统一对外错误**：步骤 1–6 的任何失败必须（MUST）对外返回统一 `401 AUTH_REJECTED`；细粒度失败原因严禁（MUST NOT）向外泄露，仅可（MAY）写入受控内部审计日志。

## 5. 红队可证伪验收门禁（`GATE-SEC-KEY-01..06`）

| 门禁编号 | 可证伪断言 |
|---|---|
| `GATE-SEC-KEY-01` | 算法混淆（`alg: "none"`、公钥充当 `HS256`、`PS256`/`RS256`/非规范别名，或 `ECDSA-P256-SHA256` 密钥配 `Ed25519` 头）在步骤 2/4 被 100% 拦截并返回 `401 AUTH_REJECTED`。 |
| `GATE-SEC-KEY-02` | 头部注入（`jwk`/`jku`/`x5u`/`x5c`）与路径穿越 `kid`（`../../admin?x=1`）在步骤 2/3 被 100% 拒绝且零网络/文件系统访问。 |
| `GATE-SEC-KEY-03` | 处于 `GRACE` 时，所有在线实时受保护请求（`LIVE_CREDENTIAL`）被 100% 拒绝（`#4243` / `V6`）；在离线历史归档/恢复重放中，`iat = originator_cutoff_utc + 1s`、`now_utc = originator_cutoff_utc + grace_window_seconds + 1s`、缺失已认证历史时间戳、缺失时钟，或缺失/超切点的独立见证 `pre-GRACE` 存在性证明（`checkpoint_seq > grace_entered_at_checkpoint_seq`、`sequence_number > grace_entered_at_ledger_sequence` 或倒签 `GRACE` 密钥记录）被 100% Fail-Closed 拒绝，而满足全部四项 `V7` 条件（含已验证 `pre-GRACE` Witness 存在性证明）的记录通过。 |
| `GATE-SEC-KEY-04` | `REVOKED`/`RETIRED` -> `ACTIVE` 重激活、`registry_version` 回滚、`min_key_version` 降级或过期/未校验注册表快照被 100% Fail-Closed 拒绝。 |
| `GATE-SEC-KEY-05` | 无效 `kid`、错误 `alg`、过期令牌与已吊销密钥对外返回字节级一致的 `401 AUTH_REJECTED`。 |
| `GATE-SEC-KEY-06` | `docs/en` 与 `docs/zh-CN` 镜像在枚举、正则、7 步顺序、RFC 2119 动词与门禁编号上保持 100% 对齐（`I-23`/`I-24`）。 |

## 6. 权威参考与验证边界

参考文献：[RFC 8725](https://datatracker.ietf.org/doc/html/rfc8725)、[draft-ietf-oauth-rfc8725bis](https://datatracker.ietf.org/doc/draft-ietf-oauth-rfc8725bis/)、[RFC 7515](https://www.rfc-editor.org/info/rfc7515/)、[RFC 7518](https://datatracker.ietf.org/doc/html/rfc7518)、[NIST SP 800-57 Pt 1 Rev 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)、[CVE-2026-81829](https://access.redhat.com/security/cve/cve-2026-81829)、[CVE-2024-54150](https://nvd.nist.gov/vuln/detail/cve-2024-54150)、[CVE-2024-33663](https://nvd.nist.gov/vuln/detail/cve-2024-33663)、[CVE-2022-23540](https://nvd.nist.gov/vuln/detail/cve-2022-23540)、[CVE-2022-29217](https://nvd.nist.gov/vuln/detail/cve-2022-29217)、[CVE-2018-0114](https://nvd.nist.gov/vuln/detail/cve-2018-0114)、[CVE-2016-10555](https://nvd.nist.gov/vuln/detail/cve-2016-10555)。运行时强制验证测试：`NOT RUN`（`rust-impl-out-of-scope`）。
