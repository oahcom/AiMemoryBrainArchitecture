# AID-2026-963 prompt snapshot — v2 delegation epoch staleness recheck

Executed prompt, reproduced verbatim as dispatched to the authoring ChatGPT
session on 2026-12-02. The repository source it embeds is `main@9df3268874`.

```text
任务：修一个已合入 main 的正确性缺陷。你是唯一的代码作者，我负责落盘、编译、验证。请**只输出代码**，不要复述需求。

仓库：oahcom/AiMemoryBrainArchitecture，crate `memory-authorization`，文件 `crates/memory-authorization/src/delegation_validity.rs`。

## 缺陷
`DelegationEpochCheck` 是构造时的快照（`domain` + `current_epoch`），且可 `Clone`。`validate_delegation_validity_v2` 只把 `epochs.current_epoch()` 和 `root.chain_epoch()` 比一次。于是调用方只要构造一次 check 后跨 authority 水位推进复用（或 clone）它，v2 仍返回 `Ok` —— 已被取代的整条委派链继续通过授权。

未修 main 上的实测复现（黑盒、只用公开 API）：

```
left:  Ok(EffectiveDelegationV2 { ... chain_epoch: PermissionEpoch(1) })
right: Err(EpochSuperseded { chain_epoch: PermissionEpoch(1), current_epoch: PermissionEpoch(2) })
test result: FAILED. 0 passed; 2 failed
```

复现测试（不能改它的语义，修完必须变绿；它唯一用到的 API 是 `DelegationEpochCheck::fetch_from_authority`、`Clone`、`validate_delegation_validity_v2`）：

```rust
//! FIX-2187b repro (black box, public API only).
//!
//! `DelegationEpochCheck` is a snapshot taken when it is built. `Clone` and
//! reuse are both legal, so a caller can hold one check across an authority
//! epoch advance. On `main` the second validation still returns `Ok` even
//! though the chain epoch is now below the authority watermark: a superseded
//! delegation chain keeps authorizing.
//!
//! These tests are red on unmodified `main` and must be green after the fix.

use memory_authorization::{
    validate_delegation_validity_v2, AuthorizationAudience, AuthorizationAuthority,
    AuthorizationCapability, AuthorizationDecision, AuthorizationError, AuthorizationOperation,
    AuthorizationRequest, AuthorizationTarget, DelegationChainV2, DelegationDepthConfig,
    DelegationEpochCheck, DelegationGrant, DelegationGrantRef, DelegationGrantV2,
    DelegationValidityError, DelegationValidityTarget, InvalidationSeq, PermissionEpoch,
    PolicyDomain, PrincipalRef, ScopeSet, Timestamp,
};
use memory_domain::{IssuerId, OpaqueId, ScopeKind, ScopeRef};
use std::sync::atomic::{AtomicU64, Ordering};

const NOW: &str = "2026-06-01T00:00:00Z";
const ISSUED: &str = "2026-01-01T00:00:00Z";
const EXPIRES: &str = "2027-01-01T00:00:00Z";

fn ts(value: &str) -> Timestamp {
    Timestamp::new(value).expect("valid timestamp")
}

fn principal(value: &str) -> PrincipalRef {
    PrincipalRef::new(value).expect("valid principal")
}

fn scope(value: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(value).expect("valid scope id"),
        scope_kind: ScopeKind::User,
        namespace_key: "test".to_owned(),
    }
}

fn dom(issuer: &str) -> PolicyDomain {
    PolicyDomain::new(
        OpaqueId::new("tenant-a").expect("valid tenant"),
        OpaqueId::new("subject-grants").expect("valid grant domain"),
        IssuerId::new(issuer).expect("valid issuer"),
    )
}

fn grant(id: &str, grantor: &str, delegate: &str) -> DelegationGrant {
    DelegationGrant {
        grant_ref: DelegationGrantRef(OpaqueId::new(id).expect("valid ref")),
        grantor: principal(grantor),
        delegate: principal(delegate),
        audience: AuthorizationAudience::new("test-audience").expect("valid audience"),
        operations: [AuthorizationOperation::MemoryReadVersion]
            .into_iter()
            .collect(),
        scopes: ScopeSet::new(vec![scope("scope-1")]).expect("valid scope set"),
        issued_at: ts(ISSUED),
        expires_at: ts(EXPIRES),
        allow_further_delegation: true,
        owner_preserved: true,
    }
}

fn two_hop(domain: &PolicyDomain, epoch: u64) -> DelegationChainV2 {
    let grant_v2 = |id: &str, grantor: &str, delegate: &str| {
        DelegationGrantV2::new(
            grant(id, grantor, delegate),
            domain.clone(),
            PermissionEpoch::new(epoch),
        )
    };
    DelegationChainV2 {
        grants: vec![
            grant_v2("root", "A", "B"),
            grant_v2("second", "B", "C"),
        ],
    }
}

fn target() -> DelegationValidityTarget {
    DelegationValidityTarget {
        expected_delegate: principal("C"),
        operation: AuthorizationOperation::MemoryReadVersion,
        required_scope_set: ScopeSet::new(vec![scope("scope-1")]).expect("valid scope set"),
        audience: AuthorizationAudience::new("test-audience").expect("valid audience"),
    }
}

fn depth(limit: usize) -> DelegationDepthConfig {
    DelegationDepthConfig::new(limit).expect("limit inside the ceiling")
}

/// Authority whose watermark is advanced in place, like a real registry.
struct AdvancingAuthority(AtomicU64);

impl AdvancingAuthority {
    fn new(epoch: u64) -> Self {
        Self(AtomicU64::new(epoch))
    }

    fn advance_to(&self, epoch: u64) {
        self.0.store(epoch, Ordering::SeqCst);
    }
}

impl AuthorizationAuthority for AdvancingAuthority {
    fn decide(
        &self,
        _: &AuthorizationRequest,
    ) -> Result<AuthorizationDecision, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn revalidate(
        &self,
        _: &AuthorizationCapability,
        _: &AuthorizationTarget,
    ) -> Result<(), AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn permission_epoch_high_watermark(
        &self,
        _: &PolicyDomain,
    ) -> Result<(PermissionEpoch, InvalidationSeq), AuthorizationError> {
        Ok((
            PermissionEpoch::new(self.0.load(Ordering::SeqCst)),
            InvalidationSeq::new(0),
        ))
    }
}

/// The same check object reused after the authority advances must not keep
/// authorizing the old chain.
#[test]
fn reused_epoch_check_rejects_a_superseded_chain() {
    let domain = dom("issuer-a");
    let authority = AdvancingAuthority::new(1);
    let chain = two_hop(&domain, 1);
    let epochs = DelegationEpochCheck::fetch_from_authority(&authority, &domain).unwrap();

    let first = validate_delegation_validity_v2(
        &chain,
        Some(&depth(2)),
        &epochs,
        Some(&ts(NOW)),
        &target(),
    )
    .expect("epoch 1 chain is current at watermark 1");
    assert_eq!(first.chain_epoch, PermissionEpoch::new(1));

    authority.advance_to(2);

    // Reusing the check fetched at epoch 1: the watermark moved, so the whole
    // chain is superseded. `is_ok()` here would hide the defect, hence the
    // concrete error.
    assert_eq!(
        validate_delegation_validity_v2(
            &chain,
            Some(&depth(2)),
            &epochs,
            Some(&ts(NOW)),
            &target(),
        ),
        Err(DelegationValidityError::EpochSuperseded {
            chain_epoch: PermissionEpoch::new(1),
            current_epoch: PermissionEpoch::new(2),
        })
    );
}

/// A clone taken before the advance carries the same stale snapshot, so it
/// must be rejected on the same terms.
#[test]
fn cloned_epoch_check_rejects_a_superseded_chain() {
    let domain = dom("issuer-a");
    let authority = AdvancingAuthority::new(1);
    let chain = two_hop(&domain, 1);
    let epochs = DelegationEpochCheck::fetch_from_authority(&authority, &domain).unwrap();
    let stale = epochs.clone();

    validate_delegation_validity_v2(
        &chain,
        Some(&depth(2)),
        &epochs,
        Some(&ts(NOW)),
        &target(),
    )
    .expect("epoch 1 chain is current at watermark 1");
    authority.advance_to(2);

    assert_eq!(
        validate_delegation_validity_v2(
            &chain,
            Some(&depth(2)),
            &stale,
            Some(&ts(NOW)),
            &target(),
        ),
        Err(DelegationValidityError::EpochSuperseded {
            chain_epoch: PermissionEpoch::new(1),
            current_epoch: PermissionEpoch::new(2),
        })
    );
}

```

## 硬要求
1. **`Ok` 之前重新取一次权威水位并复核**，不能只用构造时快照。建议：`DelegationEpochCheck<'a>` 保留 `domain` 并持有 `&'a dyn AuthorizationAuthority` 句柄；`fetch_from_authority` 返回 `DelegationEpochCheck<'a>`；`validate_delegation_validity_v2` 在 `check_window_and_target` 之后、构造 `Ok` 之前重新调用 `authority.permission_epoch_high_watermark(&self.domain)` 并判定：
   - 读取失败 → `EpochIndeterminate`
   - 新水位 > `chain_epoch` → `EpochSuperseded { chain_epoch, current_epoch: 新水位 }`
   - 新水位 < `chain_epoch` → `EpochIndeterminate`
   - 相等 → `Ok`
   前段那次 snapshot 比较仍保留（fail-closed 顺序不变），这次是**提交前的第二次复核**。
2. **`_seq` 语义不许丢**：`permission_epoch_high_watermark` 返回 `(PermissionEpoch, InvalidationSeq)`，两个都要接住，不要写成 `_seq`。若同一 crate 已有 `PermissionEpochRegistry::recheck_linearization(domain, observed_epoch, timestamp)`（`epoch_registry.rs:282`），在能拿到 registry 的路径优先复用它来复核线性化，不要另写一套时钟/序号判定。
3. `DelegationEpochCheck` 仍需 `Clone`；因为持 `&dyn`，`#[derive(Debug, Eq, PartialEq)]` 不再成立，改为手写 `Debug` / `PartialEq` / `Eq`（按 `domain` + `current_epoch` 比较）。
4. **6 处 `is_ok()` 成功路径断言改为具体值断言**（断言 `EffectiveDelegationV2` 的具体字段，如 `chain_epoch` / `domain` / `effective.delegate`），位置：`authority_epoch_advance_rejects_old_delegation_chain`（两次 `validate_delegation_validity_v2` 的第一次，约 `:389-396`）、`delegation_epoch_advance_supersedes_the_whole_chain_including_descendants`（约 `:416`）、`delegation_policy_domain_issuer_dimension_makes_the_epoch_not_applicable`（约 `:512`）、`delegation_injected_depth_limit_is_enforced`（约 `:575-581`）、`epoch_cascade_takes_no_per_grant_revocation_channel`（约 `:634`）、`delegation_validity_valid_chain_succeeds`（约 `:640`）。每条新断言上面加一行注释，写明「最小变异让它变红」是什么（例如把 `chain_epoch` 改成 2、把 domain 换 tenant）。
5. **删除两处 `include_str!` 源码文本自检**（约 `:602` 和 `:620`）：源码文本不证明行为。删掉这两个断言后，`epoch_cascade_takes_no_per_grant_revocation_channel` 里保留其结构性验证，但该处 `is_ok()` 一并按第 4 条改成具体值断言；如果整个测试删完更干净，就整测删除并在变更说明里写明。
6. 只改 `crates/memory-authorization/**`；不新增依赖；不改公共契约语义（不删 `fetch_from_authority`、不改 v1 的 test-only 化、不删 `DelegationValidityError` 任何变体、不删 `EffectiveDelegationV2` 字段）；单 PR 总 diff ≤ 400 行。
7. 该 crate 的测试模块里现有 `DelegationEpochCheck::fetch(&registry, &domain)`（`#[cfg(test)]`）。如果新结构体持 `&dyn AuthorizationAuthority`，请让这条 test-only 路径继续可用（例如在测试模块里写一个 15 行以内的 `RegistryAuthority<'r>(&'r PermissionEpochRegistry)` 适配器实现 `AuthorizationAuthority`，`permission_epoch_high_watermark` 走 `registry.watermark(domain)`，未知域/分区缺口一律返回 `AuthorizationError::AuthorityUnavailable` 以保持 fail-closed），不要为此新增生产代码。

## 输出格式
1. 一个 ```rust 块，内容是**完整的** `crates/memory-authorization/src/delegation_validity.rs` 新文件（可直接覆盖落盘，不要省略任何行、不要写 `...`）。
2. 一个 ```text 块，列出：改了哪些函数/行区间；6 处 `is_ok()` 各自换成了什么断言（逐条给出行号与断言内容）；两处 `include_str!` 是删除还是随测试整体删除；预计增删行数。

## 当前文件全文（756 行，`main@9df3268874`）

```rust
//! Delegation validity composition: section 3 rules 5-8 of
//! `09-security-governance/principal-actor-and-authorization-contract.md`, plus
//! the epoch cascade of canon section 13.
//!
//! Rule composition only: chain core, intersection, depth and cycle checks stay
//! in `delegation` and are reused, never duplicated.
//!
//! Revocation is not evaluated per grant on the v2 path. Canon section 13
//! requires one `PermissionEpoch` change to invalidate a whole authority
//! subtree, so a v2 chain is judged by a single comparison against the current
//! policy-domain epoch: below it, the entire chain is superseded; above it,
//! currency is unprovable. The legacy v1 entry point is test-only and fails
//! closed without epoch evidence; production callers must use v2.

#[cfg(test)]
use crate::delegation::DelegationChain;
use crate::delegation::{
    validate_chain_depth, DelegationChainV2, DelegationDepthConfig, DelegationError,
    DelegationGrantRef, EffectiveDelegation, EffectiveDelegationV2,
};
#[cfg(test)]
use crate::epoch_registry::PermissionEpochRegistry;
use crate::epoch_registry::PolicyDomain;
use crate::{
    AuthorizationAudience, AuthorizationAuthority, AuthorizationOperation, PermissionEpoch,
    PrincipalRef, ScopeSet, Timestamp,
};

/// What the chain is being asked to authorize.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationValidityTarget {
    pub expected_delegate: PrincipalRef,
    pub operation: AuthorizationOperation,
    pub required_scope_set: ScopeSet,
    pub audience: AuthorizationAudience,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DelegationValidityError {
    Chain(DelegationError),
    ChainRevoked(DelegationGrantRef),
    ChainExpired,
    ChainNotYetValid,
    Indeterminate,
    TargetPrincipalMismatch,
    TargetOperationNotGranted,
    TargetScopeNotGranted,
    TargetAudienceMismatch,
    /// No depth configuration was injected (Owner ruling O-7).
    DepthPolicyMissing,
    DepthPolicyInvalid,
    DepthPolicyExceedsHardCeiling,
    /// Grants in one chain disagree on domain or epoch.
    MixedEpochChain,
    /// The epoch dimension belongs to another policy domain (tenant, grant
    /// domain or issuer).
    PolicyDomainMismatch,
    /// `chain_epoch < current_domain_epoch`: the whole chain is superseded.
    EpochSuperseded {
        chain_epoch: PermissionEpoch,
        current_epoch: PermissionEpoch,
    },
    /// `chain_epoch > current_domain_epoch`, or the watermark is unprovable.
    EpochIndeterminate,
}

impl From<DelegationError> for DelegationValidityError {
    fn from(error: DelegationError) -> Self {
        Self::Chain(error)
    }
}

/// The current epoch of exactly one policy domain, read once from the authority.
///
/// There is no public constructor from a bare epoch: the value must come from
/// [`AuthorizationAuthority::permission_epoch_high_watermark`], so callers cannot
/// supply a stale watermark as current.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationEpochCheck {
    domain: PolicyDomain,
    current_epoch: PermissionEpoch,
}

impl DelegationEpochCheck {
    pub fn fetch_from_authority(
        authority: &dyn AuthorizationAuthority,
        domain: &PolicyDomain,
    ) -> Result<Self, DelegationValidityError> {
        let (current_epoch, _) = authority
            .permission_epoch_high_watermark(domain)
            .map_err(|_| DelegationValidityError::EpochIndeterminate)?;
        Ok(Self {
            domain: domain.clone(),
            current_epoch,
        })
    }

    #[cfg(test)]
    pub fn fetch(
        registry: &PermissionEpochRegistry,
        domain: &PolicyDomain,
    ) -> Result<Self, DelegationValidityError> {
        let (current_epoch, _seq) = registry
            .watermark(domain)
            .map_err(|_| DelegationValidityError::EpochIndeterminate)?;

        Ok(Self {
            domain: domain.clone(),
            current_epoch,
        })
    }

    pub fn domain(&self) -> &PolicyDomain {
        &self.domain
    }

    pub const fn current_epoch(&self) -> PermissionEpoch {
        self.current_epoch
    }
}

/// Legacy v1 has no epoch evidence and therefore cannot authorize a chain.
#[cfg(test)]
fn validate_delegation_validity(
    _chain: &DelegationChain,
    _revoked: &[DelegationGrantRef],
    _now: Option<&Timestamp>,
    _target: &DelegationValidityTarget,
) -> Result<EffectiveDelegation, DelegationValidityError> {
    Err(DelegationValidityError::EpochIndeterminate)
}

/// v2 entry point: the v1 rules plus the epoch cascade.
///
/// Fail-closed order:
/// 1. a missing or out-of-ceiling depth configuration stops the evaluation;
/// 2. every grant must share one policy domain and one epoch, that domain must
///    be the one the watermark was read for, and the epoch must equal it - one
///    comparison, no per-grant lookup;
/// 3. the shared chain core runs with the injected depth limit;
/// 4. expiry and target binding, as in v1.
pub fn validate_delegation_validity_v2(
    chain: &DelegationChainV2,
    depth: Option<&DelegationDepthConfig>,
    epochs: &DelegationEpochCheck,
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<EffectiveDelegationV2, DelegationValidityError> {
    let limit = depth
        .ok_or(DelegationValidityError::DepthPolicyMissing)?
        .checked_limit()?;

    let root = chain
        .grants
        .first()
        .ok_or(DelegationValidityError::Chain(DelegationError::EmptyChain))?;

    if chain
        .grants
        .iter()
        .any(|grant| grant.domain() != root.domain() || grant.chain_epoch() != root.chain_epoch())
    {
        return Err(DelegationValidityError::MixedEpochChain);
    }

    if root.domain() != epochs.domain() {
        return Err(DelegationValidityError::PolicyDomainMismatch);
    }

    match root.chain_epoch().cmp(&epochs.current_epoch()) {
        std::cmp::Ordering::Less => {
            return Err(DelegationValidityError::EpochSuperseded {
                chain_epoch: root.chain_epoch(),
                current_epoch: epochs.current_epoch(),
            });
        }
        std::cmp::Ordering::Greater => return Err(DelegationValidityError::EpochIndeterminate),
        std::cmp::Ordering::Equal => {}
    }

    let grants: Vec<&crate::delegation::DelegationGrant> =
        chain.grants.iter().map(|grant| grant.as_v1()).collect();
    let effective = validate_chain_depth(&grants, limit)?;

    check_window_and_target(&effective, now, target)?;

    Ok(EffectiveDelegationV2 {
        effective,
        domain: root.domain().clone(),
        chain_epoch: root.chain_epoch(),
    })
}

fn check_window_and_target(
    effective: &EffectiveDelegation,
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<(), DelegationValidityError> {
    let now = now.ok_or(DelegationValidityError::Indeterminate)?;

    if now < &effective.issued_at {
        return Err(DelegationValidityError::ChainNotYetValid);
    }
    if effective.expires_at.is_expired_at(now) {
        return Err(DelegationValidityError::ChainExpired);
    }
    if effective.delegate != target.expected_delegate {
        return Err(DelegationValidityError::TargetPrincipalMismatch);
    }
    if !effective.operations.contains(&target.operation) {
        return Err(DelegationValidityError::TargetOperationNotGranted);
    }
    if !target.required_scope_set.is_subset_of(&effective.scopes) {
        return Err(DelegationValidityError::TargetScopeNotGranted);
    }
    if effective.audience != target.audience {
        return Err(DelegationValidityError::TargetAudienceMismatch);
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::delegation::{DelegationGrant, DelegationGrantV2, MAX_DELEGATION_HARD_DEPTH};
    use crate::epoch_registry::{InvalidationEvent, InvalidationSeq};
    use crate::{
        AuthorizationCapability, AuthorizationDecision, AuthorizationError, AuthorizationRequest,
        AuthorizationTarget, UnavailableAuthorizationAuthority,
    };
    use memory_domain::{IssuerId, ScopeKind, ScopeRef};
    use std::sync::atomic::{AtomicU64, Ordering};

    const NOW: &str = "2026-06-01T00:00:00Z";
    const ISSUED: &str = "2026-01-01T00:00:00Z";
    const EXPIRES: &str = "2027-01-01T00:00:00Z";

    fn ts(value: &str) -> Timestamp {
        Timestamp::new(value).expect("valid timestamp")
    }

    fn principal(value: &str) -> PrincipalRef {
        PrincipalRef::new(value).expect("valid principal")
    }

    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: memory_domain::OpaqueId::new(value).expect("valid scope id"),
            scope_kind: ScopeKind::User,
            namespace_key: "test".to_owned(),
        }
    }

    fn dom(issuer: &str) -> PolicyDomain {
        PolicyDomain::new(
            memory_domain::OpaqueId::new("tenant-a").expect("valid tenant"),
            memory_domain::OpaqueId::new("subject-grants").expect("valid grant domain"),
            IssuerId::new(issuer).expect("valid issuer"),
        )
    }

    fn grant(id: &str, grantor: &str, delegate: &str) -> DelegationGrant {
        DelegationGrant {
            grant_ref: DelegationGrantRef(memory_domain::OpaqueId::new(id).expect("valid ref")),
            grantor: principal(grantor),
            delegate: principal(delegate),
            audience: AuthorizationAudience::new("test-audience").expect("valid audience"),
            operations: [AuthorizationOperation::MemoryReadVersion]
                .into_iter()
                .collect(),
            scopes: ScopeSet::new(vec![scope("scope-1")]).expect("valid scope set"),
            issued_at: ts(ISSUED),
            expires_at: ts(EXPIRES),
            allow_further_delegation: true,
            owner_preserved: true,
        }
    }

    fn target() -> DelegationValidityTarget {
        DelegationValidityTarget {
            expected_delegate: principal("C"),
            operation: AuthorizationOperation::MemoryReadVersion,
            required_scope_set: ScopeSet::new(vec![scope("scope-1")]).expect("valid scope set"),
            audience: AuthorizationAudience::new("test-audience").expect("valid audience"),
        }
    }

    /// A registry holding `domain` at epoch `1 + advances`, with a contiguous
    /// sequence stream starting at one.
    fn registry_at(domain: &PolicyDomain, advances: u64) -> PermissionEpochRegistry {
        let registry = PermissionEpochRegistry::new();
        registry
            .register_domain(domain.clone(), PermissionEpoch::new(1))
            .expect("register domain");
        for step in 1..=advances {
            registry
                .advance_epoch(InvalidationEvent {
                    domain: domain.clone(),
                    epoch: PermissionEpoch::new(1 + step),
                    sequence: InvalidationSeq::new(step),
                })
                .expect("advance epoch");
        }
        registry
    }

    fn v2_grant(
        id: &str,
        grantor: &str,
        delegate: &str,
        domain: &PolicyDomain,
        epoch: u64,
    ) -> DelegationGrantV2 {
        DelegationGrantV2::new(
            grant(id, grantor, delegate),
            domain.clone(),
            PermissionEpoch::new(epoch),
        )
    }

    fn two_hop(domain: &PolicyDomain, epoch: u64) -> DelegationChainV2 {
        DelegationChainV2 {
            grants: vec![
                v2_grant("root", "A", "B", domain, epoch),
                v2_grant("second", "B", "C", domain, epoch),
            ],
        }
    }

    fn v2(
        chain: &DelegationChainV2,
        depth: Option<&DelegationDepthConfig>,
        registry: &PermissionEpochRegistry,
        domain: &PolicyDomain,
    ) -> Result<EffectiveDelegationV2, DelegationValidityError> {
        let epochs = DelegationEpochCheck::fetch(registry, domain)?;
        validate_delegation_validity_v2(chain, depth, &epochs, Some(&ts(NOW)), &target())
    }

    fn depth(limit: usize) -> DelegationDepthConfig {
        DelegationDepthConfig::new(limit).expect("limit inside the ceiling")
    }

    struct AdvancingAuthority(AtomicU64);

    impl AuthorizationAuthority for AdvancingAuthority {
        fn decide(
            &self,
            _: &AuthorizationRequest,
        ) -> Result<AuthorizationDecision, AuthorizationError> {
            Err(AuthorizationError::AuthorityUnavailable)
        }
        fn revalidate(
            &self,
            _: &AuthorizationCapability,
            _: &AuthorizationTarget,
        ) -> Result<(), AuthorizationError> {
            Err(AuthorizationError::AuthorityUnavailable)
        }
        fn permission_epoch_high_watermark(
            &self,
            _: &PolicyDomain,
        ) -> Result<(PermissionEpoch, InvalidationSeq), AuthorizationError> {
            Ok((
                PermissionEpoch::new(self.0.load(Ordering::SeqCst)),
                InvalidationSeq::new(0),
            ))
        }
    }

    #[test]
    fn unavailable_authority_cannot_issue_epoch_check() {
        assert_eq!(
            DelegationEpochCheck::fetch_from_authority(
                &UnavailableAuthorizationAuthority,
                &dom("issuer-a"),
            ),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    #[test]
    fn authority_epoch_advance_rejects_old_delegation_chain() {
        let domain = dom("issuer-a");
        let authority = AdvancingAuthority(AtomicU64::new(1));
        let chain = two_hop(&domain, 1);
        let epochs = DelegationEpochCheck::fetch_from_authority(&authority, &domain).unwrap();
        assert!(validate_delegation_validity_v2(
            &chain,
            Some(&depth(2)),
            &epochs,
            Some(&ts(NOW)),
            &target()
        )
        .is_ok());
        authority.0.store(2, Ordering::SeqCst);
        let epochs = DelegationEpochCheck::fetch_from_authority(&authority, &domain).unwrap();
        assert!(matches!(
            validate_delegation_validity_v2(
                &chain,
                Some(&depth(2)),
                &epochs,
                Some(&ts(NOW)),
                &target()
            ),
            Err(DelegationValidityError::EpochSuperseded { .. })
        ));
    }

    #[test]
    fn delegation_epoch_advance_supersedes_the_whole_chain_including_descendants() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 1);
        assert!(v2(&chain, Some(&depth(2)), &registry, &domain).is_ok());

        registry
            .advance_epoch(InvalidationEvent {
                domain: domain.clone(),
                epoch: PermissionEpoch::new(2),
                sequence: InvalidationSeq::new(1),
            })
            .expect("advance");

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochSuperseded {
                chain_epoch: PermissionEpoch::new(1),
                current_epoch: PermissionEpoch::new(2),
            })
        );
    }

    #[test]
    fn delegation_epoch_supersession_does_not_depend_on_descendant_expiry() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let mut chain = two_hop(&domain, 1);
        for grant in &mut chain.grants {
            let v1 = grant.as_v1();
            assert_eq!(v1.expires_at, ts(EXPIRES));
        }
        // The descendant is far from expiry and still dies with the epoch.
        chain.grants[1] = DelegationGrantV2::new(
            DelegationGrant {
                expires_at: ts("2030-01-01T00:00:00Z"),
                ..grant("second", "B", "C")
            },
            domain.clone(),
            PermissionEpoch::new(1),
        );
        assert!(ts("2030-01-01T00:00:00Z") > ts(NOW));

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochSuperseded {
                chain_epoch: PermissionEpoch::new(1),
                current_epoch: PermissionEpoch::new(2),
            })
        );
    }

    #[test]
    fn delegation_epoch_from_another_domain_or_issuer_is_not_applicable() {
        let chain_domain = dom("issuer-a");
        let other_issuer = dom("issuer-b");
        let other_tenant = PolicyDomain::new(
            memory_domain::OpaqueId::new("tenant-b").expect("valid tenant"),
            memory_domain::OpaqueId::new("subject-grants").expect("valid grant domain"),
            IssuerId::new("issuer-a").expect("valid issuer"),
        );

        // Every domain has a live watermark at the same epoch, so the rejection
        // below can only come from the domain boundary, not from a stale epoch.
        let registry = PermissionEpochRegistry::new();
        for domain in [&chain_domain, &other_issuer, &other_tenant] {
            registry
                .register_domain(domain.clone(), PermissionEpoch::new(1))
                .expect("register domain");
        }

        let chain = two_hop(&chain_domain, 1);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_issuer),
            Err(DelegationValidityError::PolicyDomainMismatch)
        );
        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_tenant),
            Err(DelegationValidityError::PolicyDomainMismatch)
        );
    }

    // The issuer dimension must partition policy domains on its own: same
    // tenant, same grant domain, same epoch value, different issuer.
    #[test]
    fn delegation_policy_domain_issuer_dimension_makes_the_epoch_not_applicable() {
        let chain_domain = dom("issuer-a");
        let other_issuer = dom("issuer-b");
        assert_ne!(chain_domain, other_issuer);

        let registry = PermissionEpochRegistry::new();
        registry
            .register_domain(chain_domain.clone(), PermissionEpoch::new(1))
            .expect("register domain");
        registry
            .register_domain(other_issuer.clone(), PermissionEpoch::new(1))
            .expect("register domain");

        let chain = two_hop(&chain_domain, 1);
        assert!(v2(&chain, Some(&depth(2)), &registry, &chain_domain).is_ok());

        // Equal epoch values on both sides: only the issuer boundary can
        // reject, and it must reject as a domain mismatch rather than cascade.
        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_issuer),
            Err(DelegationValidityError::PolicyDomainMismatch)
        );
    }

    #[test]
    fn delegation_epoch_ahead_of_the_watermark_is_indeterminate() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 2);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    #[test]
    fn delegation_epoch_mixed_across_grants_is_rejected() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = DelegationChainV2 {
            grants: vec![
                v2_grant("root", "A", "B", &domain, 1),
                v2_grant("second", "B", "C", &domain, 0),
            ],
        };

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::MixedEpochChain)
        );
    }

    #[test]
    fn delegation_missing_depth_config_fails_closed() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 1);

        assert_eq!(
            v2(&chain, None, &registry, &domain),
            Err(DelegationValidityError::DepthPolicyMissing)
        );
    }

    #[test]
    fn delegation_injected_depth_limit_is_enforced() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 1);

        assert_eq!(
            v2(&chain, Some(&depth(1)), &registry, &domain),
            Err(DelegationValidityError::Chain(
                DelegationError::DepthExceeded
            ))
        );
        assert!(v2(
            &chain,
            Some(&depth(MAX_DELEGATION_HARD_DEPTH)),
            &registry,
            &domain
        )
        .is_ok());
    }

    #[test]
    fn delegation_unknown_domain_watermark_is_indeterminate() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let unknown = dom("issuer-z");
        let chain = two_hop(&unknown, 1);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &unknown),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    // Canon section 13: the epoch contract admits no per-grant revocation
    // channel. The v2 entry point takes no grant-ref list and `delegation`
    // declares none, so the `Fn(&GrantRef) -> bool` path cannot come back.
    #[test]
    fn epoch_cascade_takes_no_per_grant_revocation_channel() {
        let source = include_str!("delegation_validity.rs");
        let start = source
            .find("pub fn validate_delegation_validity_v2")
            .expect("v2 entry point");
        let end = source
            .find("fn check_window_and_target")
            .expect("window helper");
        let v2_body = &source[start..end];

        assert!(
            !v2_body.contains("revoked"),
            "v2 must not consult per-grant revocation"
        );
        assert!(
            !v2_body.contains("ChainRevoked"),
            "v2 must not report per-grant revocation"
        );
        assert!(
            !include_str!("delegation.rs").contains("revoked"),
            "delegation must not carry a per-grant revocation path"
        );

        // And structurally: a v2 chain whose refs would be revocable under a
        // list still validates purely by the epoch comparison.
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = DelegationChainV2 {
            grants: vec![
                v2_grant("root", "A", "B", &domain, 1),
                v2_grant("second", "B", "C", &domain, 1),
            ],
        };
        assert!(v2(&chain, Some(&depth(2)), &registry, &domain).is_ok());
    }

    #[test]
    fn delegation_validity_valid_chain_succeeds() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        assert!(validate_fixture_v2(&chain, Some(&now(NOW)), &target).is_ok());
    }

    #[test]
    fn delegation_validity_missing_now_is_indeterminate() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        assert_eq!(
            validate_fixture_v2(&chain, None, &target),
            Err(DelegationValidityError::Indeterminate)
        );
    }

    #[test]
    fn legacy_v1_rejects_chains_without_cascade_epoch_evidence() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        assert_eq!(
            validate_delegation_validity(&chain, &[], Some(&now(NOW)), &target),
            Err(DelegationValidityError::EpochIndeterminate)
        );
        assert_eq!(
            validate_delegation_validity(
                &chain,
                &[chain.grants[0].grant_ref.clone()],
                Some(&now(NOW)),
                &target,
            ),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    #[test]
    fn delegation_validity_expired_chain_is_rejected() {
        let (chain, target) = fixture("2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z");
        assert_eq!(
            validate_fixture_v2(&chain, Some(&now(NOW)), &target),
            Err(DelegationValidityError::ChainExpired)
        );
    }

    #[test]
    fn delegation_validity_not_yet_valid_chain_is_rejected() {
        let (chain, target) = fixture("2027-01-01T00:00:00Z", "2028-01-01T00:00:00Z");
        assert_eq!(
            validate_fixture_v2(&chain, Some(&now(NOW)), &target),
            Err(DelegationValidityError::ChainNotYetValid)
        );
    }

    #[test]
    fn delegation_validity_target_principal_and_scope_mismatch_are_rejected() {
        let (chain, mut target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        target.expected_delegate = principal("C");
        assert_eq!(
            validate_fixture_v2(&chain, Some(&now(NOW)), &target),
            Err(DelegationValidityError::TargetPrincipalMismatch)
        );

        target.expected_delegate = principal("B");
        target.required_scope_set = ScopeSet::new(vec![scope("scope-2")]).unwrap();
        assert_eq!(
            validate_fixture_v2(&chain, Some(&now(NOW)), &target),
            Err(DelegationValidityError::TargetScopeNotGranted)
        );
    }

    fn now(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    fn validate_fixture_v2(
        chain: &DelegationChain,
        now: Option<&Timestamp>,
        target: &DelegationValidityTarget,
    ) -> Result<EffectiveDelegationV2, DelegationValidityError> {
        let domain = dom("issuer-a");
        let chain = DelegationChainV2 {
            grants: chain
                .grants
                .iter()
                .cloned()
                .map(|grant| DelegationGrantV2::new(grant, domain.clone(), PermissionEpoch::new(1)))
                .collect(),
        };
        let registry = registry_at(&domain, 0);
        let epochs = DelegationEpochCheck::fetch(&registry, &domain)?;
        validate_delegation_validity_v2(&chain, Some(&depth(1)), &epochs, now, target)
    }

    fn fixture(issued: &str, expires: &str) -> (DelegationChain, DelegationValidityTarget) {
        (
            DelegationChain {
                grants: vec![DelegationGrant {
                    grant_ref: DelegationGrantRef(
                        memory_domain::OpaqueId::new("root").expect("valid ref"),
                    ),
                    grantor: principal("A"),
                    delegate: principal("B"),
                    audience: AuthorizationAudience::new("test-audience").unwrap(),
                    operations: [AuthorizationOperation::MemoryReadVersion]
                        .into_iter()
                        .collect(),
                    scopes: ScopeSet::new(vec![scope("scope-1")]).unwrap(),
                    issued_at: Timestamp::new(issued).unwrap(),
                    expires_at: Timestamp::new(expires).unwrap(),
                    allow_further_delegation: true,
                    owner_preserved: true,
                }],
            },
            DelegationValidityTarget {
                expected_delegate: principal("B"),
                operation: AuthorizationOperation::MemoryReadVersion,
                required_scope_set: ScopeSet::new(vec![scope("scope-1")]).unwrap(),
                audience: AuthorizationAudience::new("test-audience").unwrap(),
            },
        )
    }
}

```

```
