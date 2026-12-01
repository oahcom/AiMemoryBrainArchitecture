use memory_domain::{ActorRef, OpaqueId};

#[derive(Clone, Debug)]
pub struct AuthenticatedContext {
    pub authenticated: bool,
    pub actor_ref: ActorRef,
    pub producer_id: Option<OpaqueId>,
    pub adapter_id: Option<OpaqueId>,
    pub tenant_id: OpaqueId,
    pub project_id: Option<OpaqueId>,
    pub environment: OpaqueId,
    pub issuer_id: OpaqueId,
}

#[derive(Clone, Debug, Default)]
pub struct PayloadClaims {
    pub actor_ref: Option<ActorRef>,
    pub producer_id: Option<OpaqueId>,
    pub adapter_id: Option<OpaqueId>,
    pub tenant_id: Option<OpaqueId>,
    pub project_id: Option<OpaqueId>,
    pub environment: Option<OpaqueId>,
    pub issuer_id: Option<OpaqueId>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PayloadBindingMismatch {
    pub field: &'static str,
    pub reason_code: &'static str,
}

impl PayloadBindingMismatch {
    fn unauthenticated() -> Self {
        Self {
            field: "authenticated",
            reason_code: "UNAUTHENTICATED",
        }
    }

    fn identity(field: &'static str) -> Self {
        Self {
            field,
            reason_code: "IDENTITY_MISMATCH",
        }
    }
}

fn compare_optional(
    claim: Option<&OpaqueId>,
    trusted: Option<&OpaqueId>,
    field: &'static str,
) -> Result<(), PayloadBindingMismatch> {
    if let Some(claim) = claim {
        if trusted != Some(claim) {
            return Err(PayloadBindingMismatch::identity(field));
        }
    }
    Ok(())
}

pub fn verify_payload_binding(
    ctx: &AuthenticatedContext,
    claims: &PayloadClaims,
) -> Result<(), PayloadBindingMismatch> {
    if !ctx.authenticated {
        return Err(PayloadBindingMismatch::unauthenticated());
    }

    if let Some(actor) = &claims.actor_ref {
        if actor.actor_id != ctx.actor_ref.actor_id {
            return Err(PayloadBindingMismatch::identity("actor_ref"));
        }
    }

    compare_optional(
        claims.producer_id.as_ref(),
        ctx.producer_id.as_ref(),
        "producer_id",
    )?;
    compare_optional(
        claims.adapter_id.as_ref(),
        ctx.adapter_id.as_ref(),
        "adapter_id",
    )?;
    compare_optional(claims.tenant_id.as_ref(), Some(&ctx.tenant_id), "tenant_id")?;
    compare_optional(
        claims.project_id.as_ref(),
        ctx.project_id.as_ref(),
        "project_id",
    )?;
    compare_optional(
        claims.environment.as_ref(),
        Some(&ctx.environment),
        "environment",
    )?;
    compare_optional(claims.issuer_id.as_ref(), Some(&ctx.issuer_id), "issuer_id")?;

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn actor(value: &str) -> ActorRef {
        ActorRef {
            actor_id: id(value),
        }
    }

    fn context(authenticated: bool) -> AuthenticatedContext {
        AuthenticatedContext {
            authenticated,
            actor_ref: actor("actor-1"),
            producer_id: Some(id("producer-1")),
            adapter_id: Some(id("adapter-1")),
            tenant_id: id("tenant-1"),
            project_id: Some(id("project-1")),
            environment: id("production"),
            issuer_id: id("issuer-1"),
        }
    }

    fn matching_claims() -> PayloadClaims {
        PayloadClaims {
            actor_ref: Some(actor("actor-1")),
            producer_id: Some(id("producer-1")),
            adapter_id: Some(id("adapter-1")),
            tenant_id: Some(id("tenant-1")),
            project_id: Some(id("project-1")),
            environment: Some(id("production")),
            issuer_id: Some(id("issuer-1")),
        }
    }

    #[test]
    fn all_matching_claims_pass_for_authenticated_context() {
        assert_eq!(
            verify_payload_binding(&context(true), &matching_claims()),
            Ok(())
        );
    }

    #[test]
    fn unauthenticated_context_is_rejected_even_when_claims_match() {
        assert_eq!(
            verify_payload_binding(&context(false), &matching_claims()),
            Err(PayloadBindingMismatch {
                field: "authenticated",
                reason_code: "UNAUTHENTICATED",
            })
        );
    }

    #[test]
    fn actor_ref_mismatch_is_audited() {
        let mut claims = matching_claims();
        claims.actor_ref = Some(actor("attacker"));
        assert_eq!(
            verify_payload_binding(&context(true), &claims),
            Err(PayloadBindingMismatch::identity("actor_ref"))
        );
    }

    #[test]
    fn producer_adapter_and_issuer_mismatches_are_audited() {
        let cases = [("producer_id", 0), ("adapter_id", 1), ("issuer_id", 2)];
        for (field, case) in cases {
            let mut claims = matching_claims();
            match case {
                0 => claims.producer_id = Some(id("attacker")),
                1 => claims.adapter_id = Some(id("attacker")),
                _ => claims.issuer_id = Some(id("attacker")),
            }
            assert_eq!(
                verify_payload_binding(&context(true), &claims),
                Err(PayloadBindingMismatch::identity(field))
            );
        }
    }

    #[test]
    fn tenant_project_and_environment_mismatches_are_audited() {
        let cases = [("tenant_id", 0), ("project_id", 1), ("environment", 2)];
        for (field, case) in cases {
            let mut claims = matching_claims();
            match case {
                0 => claims.tenant_id = Some(id("attacker")),
                1 => claims.project_id = Some(id("attacker")),
                _ => claims.environment = Some(id("attacker")),
            }
            assert_eq!(
                verify_payload_binding(&context(true), &claims),
                Err(PayloadBindingMismatch::identity(field))
            );
        }
    }

    #[test]
    fn claims_cannot_assert_dimensions_absent_from_context() {
        let mut ctx = context(true);
        ctx.producer_id = None;
        ctx.adapter_id = None;
        ctx.project_id = None;

        let claims = matching_claims();
        for (field, claim) in [
            ("producer_id", claims.producer_id.as_ref()),
            ("adapter_id", claims.adapter_id.as_ref()),
            ("project_id", claims.project_id.as_ref()),
        ] {
            assert!(claim.is_some());
            let mut one_claim = PayloadClaims::default();
            match field {
                "producer_id" => one_claim.producer_id = Some(id("producer-1")),
                "adapter_id" => one_claim.adapter_id = Some(id("adapter-1")),
                _ => one_claim.project_id = Some(id("project-1")),
            }
            assert_eq!(
                verify_payload_binding(&ctx, &one_claim),
                Err(PayloadBindingMismatch::identity(field))
            );
        }
    }
}
