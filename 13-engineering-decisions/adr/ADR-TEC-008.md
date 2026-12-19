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

# ADR-TEC-008：可观测性、审计与遥测接口栈

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`、`#3384`；登记表 §6 ; **双语对应文档**：[ADR-TEC-008.en.md](./ADR-TEC-008.en.md)（Shape-3 同目录 1:1 双向配对，与 `ADR-TEC-001..010` 一致；依据 `scripts/check_document_management.py` DM-12 强约束，`document_metadata.bilingual_counterpart.{en,zh-CN,mirrors}` 仅允许指向 `docs/en/` 或 `docs/zh-CN/` 路径，因此 frontmatter 必须保持 `null` 以通过 DM-12 门禁，直至设立 `docs/{en,zh-CN}/13-engineering-decisions/adr/` 镜像）

## Context

跨层读写、遗忘与异步编译需要端到端关联追踪。仅规定 OpenTelemetry 与日志导出协议不足以抵御四类高危安全攻击面：(1) **Observability Forget-Leakage（`RT-01`）**——已遗忘记忆正文、查询或异常上下文经 OTel Span Attributes/Baggage/Debug Log 侧漏至外部 APM 复活；(2) **特权账户静默截断或改写审计账本（`RT-02`）**；(3) **WORM 不可变留存与 GDPR Art. 17 擦除死锁（`RT-03`）**；(4) **纯文本 `APR-2026-*.yaml` 审批伪造（`RT-04`）**。

## Decision

统一采用 OpenTelemetry `traceparent`/`tracestate`/`baggage`（MCP SEP-414 `_meta` 透传）、Rust `tracing` + `metrics` 门面及 Prometheus/OTLP 导出，并在其之上确立以下三项安全与防篡改硬契约（与 `CM14-06` 故障分类及 `#3172` Layer-11 SLO 严格正交）：
### 4. 不可篡改 Merkle / Tiled-Log 审计账本与 GDPR Art. 17 解耦契约
- **RFC 9162 域分离 Merkle 树与 C2SP `tlog-tiles`**： ; 审计账本 MUST（必须）采用 RFC 9162 域分离哈希（叶节点 `0x00 || d_i`，内节点 `0x01 || L || R`）防止二次原像与树结构混淆； ; 存储 MUST（必须）按 C2SP `tlog-tiles` 规范以每 Tile `256` 哈希组织，支持在不破坏根哈希与包含证明的前提下执行前缀裁剪与归档。 ; **独立 KMS / Witness STH 与重启一致性校验**： ; MUST（必须）由独立于主写宿主的 KMS 或外部 Witness 签发 Signed Tree Head（STH）； ; 节点重启与定期审计 MUST（必须）执行 RFC 9162 `Consistency Proof` 校验，任何静默截断、历史改写或分叉 MUST（必须）被 `100%` 检出并 fail-closed 告警。 ; **On-Ledger Zero-PII 铁律（WORM × GDPR Art. 17 解耦）**： ; 账本叶节点 MUST NEVER（严禁）写入任何明文 PII、可逆密文 PII 或无盐静态哈希，仅允许记录 `actor_pseudonym`、`subject_commitment = HMAC(K_subject_epoch, canonical_subject_id)` 与带 `256-bit` 随机盐的 `payload_commitment`； ; 执行 Forget 时，链下明文载荷 MUST（必须）物理擦除，且对应 `K_subject_epoch` 与 `256-bit` 盐值 MUST（必须）按 NIST SP 800-88 Rev. 2 销毁 ，同时向账本追加 `FORGET_COMMIT` 叶节点，使 Merkle 链保持 `100%` 连续且彻底切断反推关联。
### 5. OTel 遥测零 Forget 泄漏双边界与禁载黑名单
- **纵深双边界防线**： ; **第一道防线（进程内源头白名单投影）**：Rust `tracing`/OTel SDK 层 MUST（必须）默认拒绝并仅允许白名单结构化键（不透明 ID、纪元、`error_code`、摘要、耗时分桶）进入 Span 与日志，未在白名单内的字段在源头直接丢弃； ; **第二道防线（内网受控 Collector 二次强门禁）**：所有外发 OTLP 流量 MUST（必须）经由内网受控 OTel Collector 的 `redactionprocessor` 并强制配置 `allow_all_keys: false`，对绕过源头白名单的属性实施二次剥离与告警。 ; **明确禁载黑名单（Span Name / Attributes / W3C Baggage / Exception & Debug Log）**： ; **W3C Baggage 全面禁载主体与记忆标识**：`baggage` 仅允许透传脱敏路由/预算/追踪元数据，MUST NEVER（严禁）携带任何主体 ID、记忆 ID、用户名或业务正文； ; **Span Name / Attributes / Exception / Debug Log 禁载清单**：MUST NEVER（严禁）出现 `memory.content`、`query.text`、`prompt.*`、原始 SQL 语句、实体名称、用户自由文本及未脱敏的解析异常载荷。
### 6. `APR-2026` v2 防篡改审批信封与存量冷封存契约
详细 Schema 规范见 `09-security-governance/approval-records/SCHEMA-v2.md`： - **存量记录零改写冷封存**：对既有 43 份纯文本审批记录 `APR-2026-0001..0043.yaml` MUST NOT（严禁）原地改写；由双人治理按字典序计算 RFC 9162 Merkle 根并签发 `APR-2026-LEGACY-SEAL.dsse.yaml` 冷封存锚点。 ; **`APR-2026-0044+` 强制 v2 多签信封**：自 `APR-2026-0044` 起 MUST（必须）采用 `aimba.approval.envelope/v2` DSSE PAE 多签信封，且 MUST（必须）强制 `required_signatures >= 2`、`distinct_roles_required: true`、`prev_apr_digest` 前序摘要链、`target_scope_digest` 目标绑定及外部 `transparency_anchor` 时间戳锚定。

## Considered Options

- **否决**：私有不可互通的关联头格式；含记忆正文或未脱敏敏感字段的遥测（违反上述防泄漏双边界规则）。 ; **否决**：仅依赖本地可写数据库或无 Witness 的普通哈希链作为审计账本（无法抵御特权账户静默截断与历史重算）。 ; **否决**：在 WORM 审计行内直接写入静态无盐哈希或加密 PII（违背 EDPB 02/2025 长期算法退化警示并引发 GDPR Art. 17 删改死锁）。 ; **否决**：原地改写历史 `APR-2026-0001..0043.yaml` 或允许单签/同角色双签审批（破坏历史不可抵赖性与职责分离）。

## Consequences

实现端到端延迟与故障归因可观测，同时建立可验证的审计防篡改、GDPR 擦除解耦与审批不可伪造防线；所有遥测与审计输出必须遵守防泄漏红线（仅记录不透明 ID、纪元、错误码与摘要）。

## Assumptions & Verification Gates

- OTLP/Prometheus 导出器为可插拔部署组件，离线 Local-First 模式可零外部依赖运行本地结构化日志与本地 RFC 9162 Merkle 账本（支持离线 STH 批同步）。 ; **可证伪红队安全验收门禁（`GATE-SEC-01..04`）**： ; `GATE-SEC-01`（OTel 零 Forget 泄漏）：注入金丝雀令牌 `CANARY_MEM_<uuid>` 并触发 Forget 与解析异常，扫描全链路 OTel Span/Attributes/W3C Baggage/Exception/Debug Log，断言泄漏命中数为 `0`。 ; `GATE-SEC-02`（审计账本防篡改）：模拟特权账户静默截断、改写叶节点与分叉链，断言 Witness STH + RFC 9162 `Consistency Proof` `100%` 检出。 ; `GATE-SEC-03`（WORM × GDPR 解耦）：执行 Forget 并销毁 `K_subject_epoch` 与 `256-bit` 盐值后，断言 Merkle `Consistency Proof` `100%` 有效且无法从账本叶节点反推关联主体。 ; `GATE-SEC-04`（`APR-2026` v2 防篡改）：注入载荷篡改、单签、同角色双签与跨目标重放四类样本，断言 `100%` 拒收。
## References
- [RFC 9162: Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/) ; [C2SP Tiled Transparency Logs (`tlog-tiles`)](https://c2sp.org/tlog-tiles) ; [NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final) & [NIST SP 800-53 Rev. 5 AU-9](https://csf.tools/reference/nist-sp-800-53/r5/au/au-9/) ; [OpenTelemetry Handling Sensitive Data](https://opentelemetry.io/docs/security/handling-sensitive-data/) & [OTel Collector Redaction Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/redactionprocessor/README.md) ; [EDPB Guidelines 02/2025 (v2)](https://www.edpb.europa.eu/system/files/2026-07/edpb_guidelines_202502_blockchain_v2_en.pdf) & [NIST SP 800-88 Rev. 2](https://csrc.nist.gov/pubs/sp/800/88/r2/final) ; [DSSE](https://github.com/secure-systems-lab/dsse) & [Sigstore Bundle](https://docs.sigstore.dev/about/bundle/)
