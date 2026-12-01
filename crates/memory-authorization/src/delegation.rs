//! Executable delegation contract: chain core, section 3 rules 1-4 of
//! `09-security-governance/principal-actor-and-authorization-contract.md`.
//! [`validate_delegation_chain`] is the only path that yields an
//! [`EffectiveDelegation`]; it fails closed on any missing field, widening,
//! cycle or unlinked grant.
use crate::Timestamp;
use memory_domain::{scope_set_contains_all, ActorRef, OpaqueId, ScopeRef};
use std::collections::BTreeSet;
use std::fmt;
/// A chain carries one grant plus at most three re-delegations.
pub const DEFAULT_MAX_DELEGATION_DEPTH: usize = 4;
/// Rule 1 is `DenyByDefault`; each other variant is owned by the rule that
/// produces it, including the validity rules composed in `delegation_validity`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DelegationError {
    DenyByDefault,
    ActionNotGranted,
    ScopeNotGranted,
    AudienceMismatch,
    PurposeMismatch,
    TimeWindowExceeded,
    DepthExceeded,
    CycleDetected,
    NotDelegable,
    ChainRevoked,
    ChainExpired,
    ChainNotYetValid,
    Indeterminate,
    OwnershipTransferDenied,
    PrincipalMismatch,
    LinkBroken,
}
impl fmt::Display for DelegationError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}
impl std::error::Error for DelegationError {}
#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct DelegationGrantRef {
    grant_id: OpaqueId,
    version: u32,
}
impl DelegationGrantRef {
    /// Grant versions are 1-based; version 0 is not a grant.
    pub fn new(grant_id: impl Into<String>, version: u32) -> Result<Self, DelegationError> {
        if version == 0 {
            return Err(DelegationError::DenyByDefault);
        }
        let grant_id = OpaqueId::new(grant_id).map_err(|_| DelegationError::DenyByDefault)?;
        Ok(Self { grant_id, version })
    }
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationGrant {
    pub id: DelegationGrantRef,
    pub grantor: ActorRef,
    pub delegate: ActorRef,
    pub allowed_actions: Vec<OpaqueId>,
    pub ownership_scope: ScopeRef,
    pub applicability_scopes: Vec<ScopeRef>,
    pub audience: Option<OpaqueId>,
    pub purpose: Option<OpaqueId>,
    pub window: Option<(Timestamp, Timestamp)>,
    pub can_further_delegate: bool,
    pub parent: Option<DelegationGrantRef>,
    pub issuance_verified: bool,
}
#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct DelegationChain {
    pub(crate) grants: Vec<DelegationGrant>,
    pub(crate) max_depth: usize,
}
impl DelegationChain {
    pub fn new(grants: Vec<DelegationGrant>) -> Self {
        Self {
            grants,
            max_depth: DEFAULT_MAX_DELEGATION_DEPTH,
        }
    }
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EffectiveDelegation {
    pub leaf: DelegationGrantRef,
    pub delegate: ActorRef,
    pub allowed_actions: Vec<OpaqueId>,
    pub ownership_scope: ScopeRef,
    pub audience: OpaqueId,
    pub purpose: OpaqueId,
    pub not_before: Timestamp,
    pub expires_at: Timestamp,
    pub depth: usize,
}

impl EffectiveDelegation {
    pub fn allows_action(&self, action: &OpaqueId) -> bool {
        self.allowed_actions.contains(action)
    }
}
/// Validates a delegation chain and returns its effective capability.
///
/// Fail-closed: an empty chain, a broken or cyclic chain, an unverified
/// grant, a missing constraint, or any widening of actions, ownership
/// scope, applicability scopes, audience, purpose or time returns an
/// error. Expiry and revocation are composed by `delegation_validity`.
pub fn validate_delegation_chain(
    chain: &DelegationChain,
) -> Result<EffectiveDelegation, DelegationError> {
    let leaf = chain.grants.last().ok_or(DelegationError::DenyByDefault)?;

    // Walk leaf -> root; the visited set rejects cycles before any link
    // comparison could loop.
    let mut path: Vec<&DelegationGrant> = Vec::new();
    let mut visited: BTreeSet<DelegationGrantRef> = BTreeSet::new();
    let mut current = leaf;
    loop {
        if !visited.insert(current.id.clone()) {
            return Err(DelegationError::CycleDetected);
        }
        if !current.issuance_verified {
            return Err(DelegationError::Indeterminate);
        }
        path.push(current);
        match &current.parent {
            None => break,
            Some(parent_ref) => {
                let parent = chain
                    .grants
                    .iter()
                    .find(|grant| &grant.id == parent_ref)
                    .ok_or(DelegationError::LinkBroken)?;
                if parent.delegate != current.grantor {
                    return Err(DelegationError::LinkBroken);
                }
                current = parent;
            }
        }
    }
    if path.len() > chain.max_depth {
        return Err(DelegationError::DepthExceeded);
    }
    if path.len() != chain.grants.len() {
        return Err(DelegationError::Indeterminate);
    }
    for grant in &path {
        if grant.allowed_actions.is_empty() {
            return Err(DelegationError::DenyByDefault);
        }
        if grant.audience.is_none() || grant.purpose.is_none() || grant.window.is_none() {
            return Err(DelegationError::Indeterminate);
        }
    }
    for pair in path.windows(2) {
        let (child, parent) = (&pair[0], &pair[1]);
        if !parent.can_further_delegate {
            return Err(DelegationError::NotDelegable);
        }
        if !child
            .allowed_actions
            .iter()
            .all(|action| parent.allowed_actions.contains(action))
        {
            return Err(DelegationError::ActionNotGranted);
        }
        if child.ownership_scope != parent.ownership_scope {
            return Err(DelegationError::OwnershipTransferDenied);
        }
        if !scope_set_contains_all(&parent.applicability_scopes, &child.applicability_scopes) {
            return Err(DelegationError::ScopeNotGranted);
        }
        if child.audience != parent.audience {
            return Err(DelegationError::AudienceMismatch);
        }
        if child.purpose != parent.purpose {
            return Err(DelegationError::PurposeMismatch);
        }
        match (&child.window, &parent.window) {
            (Some((child_from, child_until)), Some((parent_from, parent_until))) => {
                if child_from < parent_from || child_until > parent_until {
                    return Err(DelegationError::TimeWindowExceeded);
                }
            }
            _ => return Err(DelegationError::Indeterminate),
        }
    }
    let audience = leaf
        .audience
        .clone()
        .ok_or(DelegationError::Indeterminate)?;
    let purpose = leaf.purpose.clone().ok_or(DelegationError::Indeterminate)?;
    let (not_before, expires_at) = leaf.window.clone().ok_or(DelegationError::Indeterminate)?;
    Ok(EffectiveDelegation {
        leaf: leaf.id.clone(),
        delegate: leaf.delegate.clone(),
        allowed_actions: leaf.allowed_actions.clone(),
        ownership_scope: leaf.ownership_scope.clone(),
        audience,
        purpose,
        not_before,
        expires_at,
        depth: path.len(),
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::ScopeKind;
    const FROM: &str = "2026-11-27T12:00:00Z";
    const UNTIL: &str = "2026-11-27T13:00:00Z";
    fn actor(value: &str) -> ActorRef {
        ActorRef {
            actor_id: id(value),
        }
    }
    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }
    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: id(value),
            scope_kind: ScopeKind::User,
            namespace_key: "tenant-ns".to_owned(),
        }
    }
    fn at(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }
    fn check(grants: Vec<DelegationGrant>) -> Result<EffectiveDelegation, DelegationError> {
        validate_delegation_chain(&DelegationChain::new(grants))
    }
    type Widening = (DelegationError, fn(&mut DelegationGrant));

    fn grant(grant_id: &str, grantor: &str, delegate: &str) -> DelegationGrant {
        DelegationGrant {
            id: DelegationGrantRef::new(grant_id, 1).unwrap(),
            grantor: actor(grantor),
            delegate: actor(delegate),
            allowed_actions: vec![id("memory.read"), id("memory.write")],
            ownership_scope: scope("tenant-root"),
            applicability_scopes: vec![scope("project-a")],
            audience: Some(id("audience-memory")),
            purpose: Some(id("purpose-recall")),
            window: Some((at(FROM), at(UNTIL))),
            can_further_delegate: true,
            parent: None,
            issuance_verified: true,
        }
    }
    fn root() -> DelegationGrant {
        grant("grant-root", "actor-owner", "actor-agent-a")
    }
    fn child_of(parent: &DelegationGrant) -> DelegationGrant {
        DelegationGrant {
            parent: Some(parent.id.clone()),
            allowed_actions: vec![id("memory.read")],
            ..grant("grant-child", "actor-agent-a", "actor-agent-b")
        }
    }
    /// Rule 1: deny-by-default / explicit opt-in.
    #[test]
    fn delegation_deny_by_default_without_grant() {
        assert_eq!(check(vec![]), Err(DelegationError::DenyByDefault));
        // A grant that grants no action is not a grant.
        let mut empty = root();
        empty.allowed_actions.clear();
        assert_eq!(check(vec![empty]), Err(DelegationError::DenyByDefault));
    }
    /// Rule 2: no dimension may exceed the grantor/grant intersection.
    #[test]
    fn delegation_never_exceeds_grantor_intersection() {
        let cases: [Widening; 5] = [
            (DelegationError::ActionNotGranted, |g| {
                g.allowed_actions = vec![id("memory.delete")]
            }),
            (DelegationError::ScopeNotGranted, |g| {
                g.applicability_scopes.push(scope("project-b"))
            }),
            (DelegationError::AudienceMismatch, |g| {
                g.audience = Some(id("audience-other"))
            }),
            (DelegationError::PurposeMismatch, |g| {
                g.purpose = Some(id("purpose-other"))
            }),
            (DelegationError::TimeWindowExceeded, |g| {
                g.window = Some((at("2026-11-27T11:00:00Z"), at(UNTIL)))
            }),
        ];
        for (expected, widen) in cases {
            let mut child = child_of(&root());
            widen(&mut child);
            assert_eq!(check(vec![root(), child]), Err(expected));
        }
    }
    /// Rule 3: depth is bounded and parent links cannot form a cycle.
    #[test]
    fn delegation_depth_and_cycle_are_bounded() {
        let mut grants = vec![root()];
        let mut previous = root();
        for index in 0..DEFAULT_MAX_DELEGATION_DEPTH {
            let mut next = grant(
                &format!("grant-depth-{index}"),
                previous.delegate.actor_id.as_str(),
                &format!("actor-{index}"),
            );
            next.parent = Some(previous.id.clone());
            grants.push(next.clone());
            previous = next;
        }
        assert_eq!(check(grants), Err(DelegationError::DepthExceeded));
        let mut a = grant("grant-a", "actor-owner", "actor-mid");
        a.parent = Some(DelegationGrantRef::new("grant-b", 1).unwrap());
        let mut b = grant("grant-b", "actor-mid", "actor-owner");
        b.parent = Some(DelegationGrantRef::new("grant-a", 1).unwrap());
        assert_eq!(check(vec![a, b]), Err(DelegationError::CycleDetected));
    }
    /// Rule 4: re-delegation requires the explicit parent flag.
    #[test]
    fn delegation_requires_explicit_further_delegation() {
        let mut parent = root();
        parent.can_further_delegate = false;
        let child = child_of(&parent);
        assert_eq!(
            check(vec![parent, child]),
            Err(DelegationError::NotDelegable)
        );
    }

    /// Positive path: the effective capability is the chain intersection.
    #[test]
    fn delegation_valid_chain_yields_effective_intersection() {
        let effective = check(vec![root(), child_of(&root())]).unwrap();

        assert_eq!(effective.depth, 2);
        assert_eq!(&effective.delegate, &actor("actor-agent-b"));
        assert_eq!(effective.allowed_actions, vec![id("memory.read")]);
        assert!(effective.allows_action(&id("memory.read")));
        assert!(!effective.allows_action(&id("memory.write")));
        assert_eq!(&effective.ownership_scope, &scope("tenant-root"));
    }
}
