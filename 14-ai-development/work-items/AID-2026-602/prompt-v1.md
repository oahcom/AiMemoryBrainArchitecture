---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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

# M03-B 裁定请求：`crates/memory-compiler/src/publication_authority.rs`

## 背景（硬约束）

- 仓库 `oahcom/AiMemoryBrainArchitecture`，base `origin/main` = `017cc3a90`。
- 我独占**一个文件**：`src/publication_authority.rs`（651 行，其中 1–142 是生产代码，144–651 是 `#[cfg(test)]`）。
  允许新增/修改的测试：该文件内 `mod tests`，或 `crates/memory-compiler/tests/` 下我自己的新文件。
- **不许**改 `admission.rs`（M03-A）、`evidence.rs` / `lib.rs`（M03-C）、`Cargo.toml`、`brain-cli` 等其它 crate。
- 单 PR ≤ 400 行。基线测试：`cargo test -p memory-compiler` = **154 passed / 0 failed**（120+5+1+24+4）。
- 生产代码当前形态（`obtain_proof`）：读 `producer_request`(work) → `is_producer_registered` →
  `dependencies_complete(artifact_ref, artifact_version)` → `storage.publication_state(...)==PreparedHidden` →
  `canonical_commit_confirmed()`（D-OWNER-DECISION-CANONICAL-COMMIT-001 §4.3，`validate_canonical_commit`）→
  填 `PublicationProof`，最后两个字段**硬编码 false**。

## 实测事实（探针真实输出，已跑通）

```
FOREIGN: unscoped_complete=true scoped_entries=Err(ReceiptMismatch) proof.dependency_closure_complete=true
CONTENT: proof.dependency_closure_complete=true staged.dependency_ids=[Identity("event-1")]
SCOPE: proof.dependency_closure_complete=true
ECHO: lease.generation=99 proof.generation=99
FENCE: gen 0 -> 1, identical_proof=true fields=(true,true,true,false)
```

即：① 依赖边由**别的 work item** 登记时仍算「闭合完整」；② 登记边 `source_ref=event-9` 而 staged 闭包是 `event-1` 仍 true；
③ 登记边 scope 是 `scope-2` 而请求 scope 是 `scope-1` 仍 true；④ `proof.generation` 直接回显调用方 lease；
⑤ admit 之后安装新 fence（0→1），`obtain_proof` 返回值**逐字段不变**。

## 分歧表（每条都有原文依据）

| ID | 规范原文（文件:行） | 代码现状（文件:行） | 判定 | 实测 |
|---|---|---|---|---|
| D1 | `phase-3.6-joint-producer-publication-decision.md:82`「Register the complete dependency set with D/Storage as one durable completeness unit. Partial registration is never publishable.」；`phase-3.8-e-...contract.md:84`「Submit the entire direct + transitive dependency set as one immutable ... operation. Do not publish partial sets.」；同文件 `:107-112`（完整集合含「every direct source/parent edge」「Scope and provenance」「complete-set digest」；「A partial set, stale source revision ... or changed Scope yields INCOMPLETE/CONFLICT and no publication capability」）；`module-baseline-and-redlines.md:157` 红线5「Dependency registration must complete before visibility; partial registration is non-publishable」；`phase-3.6-producer-publication-conformance.md:80` E36-08 | `publication_authority.rs:101-104` 只调 `dependencies_complete(artifact_ref, artifact_version)`：按 artifact 计数，**不按 producer work item 过滤、不比对边集合内容、不比对 scope**。同 crate 已有正确 API `admission.rs:741 dependency_entries_for(..., work_item_id)`（跨 work item 返回 `ReceiptMismatch`）未被使用 | 硬性不合规（可见性判定建立在他人的依赖登记上） | FOREIGN / CONTENT / SCOPE 三行 |
| D2 | `module-baseline-and-redlines.md:145`「Revalidate D ForgetFence ... immediately before visibility」；`:133`「Before final gate, E revalidates ... current D ForgetFence for every source ancestor and target」；`:156` 红线4「Every retry/replay/recompile rechecks current I PermissionEpoch and D ForgetFence」；`phase-3.6-producer-publication-conformance.md:81` E36-09「Fence advances after staging, before publish → Final gate rejects/quarantines」；`:64` 不变式7 | `publication_authority.rs:77-142` 全流程**从不调用** `admission.observe_fence()`；`producer_request.observed_fence_cursor`（`admission.rs:172`）在编译器中**零处被读**（全仓 grep 仅声明处） | 硬性不合规 | FENCE 行：fence 0→1 后 proof 逐字段不变 |
| D3 | `phase-3.6-joint-producer-publication-decision.md:63`「LeaseEpoch ... stale epochs cannot stage, publish or terminalize」；`phase-3.6-...conformance.md:77` E36-05「Lease expiry while old worker resumes → Old attempt cannot publish or terminalize」；`module-baseline-and-redlines.md:133`「current work/attempt/lease fencing」；`phase-3.8-e-...contract.md:119`「Old attempts cannot ... publish ... or terminalize work.」 | `publication_authority.rs:128` `generation: lease.generation` —— 把调用方的 lease generation 原样写进 proof；`lib.rs:635` 的 `proof.generation != lease.generation` 因此**恒等**，是空检查 | 硬性不合规（闸门自证） | ECHO 行：99→99 |
| D4 | `module-baseline-and-redlines.md:69`「Enforcement that D registration, dependency registration, current I authorization/PermissionEpoch, current D ForgetFence and Storage final visibility gate are prerequisites to publication」；`:161` 红线9；`phase-3.8-e-...contract.md:87-89`（步骤 11 D 接纳 PublicationParticipantRef、12 I 消费 CommitAuthorization、13 Storage 最终可见性事务） | `publication_authority.rs:138-139` `publication_participant_admitted: false`、`protected_visibility_authorized: false`，注释称「no authoritative issuer exists」（D3）。但 `admission.rs` 现已有 `issue_authorization_decision`(1241) / `validate_authorization_decision`(1350) / `authorization_decision_kind`(1405) 与 `publication_receipt`(1076) / `is_artifact_visible`(1053)。**缺口**：`ProducerRegistrationRequest` 无 I 决策引用字段，`PublicationProof` 无「期望 subject digest」定义；`module-baseline-and-redlines.md:229` 记 I InventorySeal 权威/签名仍 OPEN | 未实现（注释已部分过期），但**绑定口径未定**，贸然接会「发明 subject」 | — |
| D5 | `module-baseline-and-redlines.md:133`「current work/attempt/lease fencing」；`phase-3.6-...conformance.md:77/78` E36-05/E36-06 | adapter 只读 `producer_request` + 类注册表，从不读 durable work state；`admission.rs:578 transition_work_state` 存在但**没有只读 getter**（`state_json` 仅内部读写），`publication_authority.rs` 无法取到 Leased/Pending/Suppressed/Terminal | 未实现，**需改 `admission.rs`**（越界） | — |
| D6 | 同 D2/D3/D4 | `lib.rs` 声明了 `CompilerError::StaleWorker` / `MissingPreparedHiddenTuple` / `MissingPublicationAdmission`，全仓各出现 **1 次**＝只有声明、永不构造；这三个状态恰好就是 D2/D3/D4 的语义 | 死变体 | grep 计数 |

## 可用 API（均为只读，可自由调用）

`AdmissionStore::{producer_request, producer_receipt, is_producer_registered, dependencies_complete,
dependency_entries_for, observe_fence, publication_receipt, is_artifact_visible, validate_canonical_commit,
validate_authorization_decision, authorization_decision_kind, validate_attestor}`；
`MemoryStorage::publication_state(publication_id, scope) -> Result<Option<PublicationState>, _>`（无 generation 访问器）。
`CompilerError` 已有：`IncompleteDependencyClosure`、`MissingProducerAdmission`、`MissingPreparedHiddenTuple`、
`MissingPublicationAdmission`、`StaleWorker`、`AdmissionStoreFailure`、`InvalidIdentity`。

## 我需要的裁定（逐条回答，不要泛泛而谈）

1. **400 行以内做哪几条**（D1–D6 中选子集；写明放弃哪些、为什么）。若你认为某条「该改规范不该改代码」，直接判它出局。
2. 每条选中项的**函数级改法**：改哪个函数、签名是否变、用到哪些已有 API、返回值语义（`proof 字段=false` 还是 `Err(哪个变体)`）、注释要随之修正的原文。
   - **硬约束**：`AdmissionPublicationAuthority::new(admission, storage, work_item_id)` 这个 3 参签名不许变（`brain-cli/src/main.rs` 在另一个 crate 调用它，我无权改）。如需额外输入，请用不破坏该签名的方式（例如结构体字段 + 可选 setter，默认 fail-closed），并说明默认值语义。
3. 每条选中项配**哪个测试**（测试名 + 它断言什么 + 在旧代码上为什么先红）。测试用 `AdmissionPublicationAuthority` 走真实 `AdmissionStore::in_memory()` + `SqliteMemoryStorage::in_memory()`。
4. D4 的定性：现在就把 I 决策接到 `protected_visibility_authorized`，还是保留 false 并只把注释改成「记录写入器已存在、绑定口径 OPEN」？
5. 是否有我没列出的、**同文件内**、优先级更高的违规（给出规范文件:行 + 代码文件:行）。

回答请按 `1..5` 编号，可直接落地的伪代码/补丁片段优先。
