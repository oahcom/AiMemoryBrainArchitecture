use memory_context::content_hash_for;
use memory_context::orthogonal::thinking_view::{
    BodyState, HostStateReadback, ReadbackVisibility, RecoverableRef, ResolveContext,
    RetentionPolicy, ThinkingView, ViewError, ViewId, ViewLifecycle, ViewRef,
};

fn bound_view() -> ThinkingView {
    ThinkingView::bind(
        "thinking summary".to_owned(),
        RecoverableRef::BodyAlias {
            alias: "body-1".to_owned(),
        },
        RetentionPolicy::SessionScoped,
        "BODY_ONE",
        7,
        10,
    )
    .expect("binding a recoverable body must succeed")
}

fn context(body: &str, epoch: u64, watermark: u64) -> ResolveContext {
    ResolveContext {
        body: body.to_owned(),
        epoch,
        forget_watermark: watermark,
    }
}

#[test]
fn rt09_a_readback_isolated_and_digest_only_rejected() {
    let history = ["historical user message", "historical assistant answer"].join("\n");
    let readback = HostStateReadback {
        turn_index: 3,
        visibility: ReadbackVisibility::Visible,
        body: "HOST_STATE_MARKER".to_owned(),
    };

    assert_eq!(readback.turn_index, 3);
    assert_eq!(readback.visibility, ReadbackVisibility::Visible);
    assert_eq!(readback.text(), "HOST_STATE_MARKER");
    assert_eq!(readback.text().matches("HOST_STATE_MARKER").count(), 1);
    assert_eq!(history.matches("HOST_STATE_MARKER").count(), 0);

    assert_eq!(
        ThinkingView::new(
            "summary".to_owned(),
            RecoverableRef::DigestOnly {
                content_hash: "sha256:example".to_owned(),
            },
            RetentionPolicy::SessionScoped,
        )
        .unwrap_err(),
        memory_context::orthogonal::thinking_view::ThinkingViewError::DigestOnlyNotRecoverable
    );

    assert_eq!(
        ThinkingView::bind(
            "summary".to_owned(),
            RecoverableRef::DigestOnly {
                content_hash: "sha256:example".to_owned(),
            },
            RetentionPolicy::SessionScoped,
            "BODY_ONE",
            7,
            10,
        )
        .unwrap_err(),
        ViewError::DigestOnlyNotRecoverable
    );

    let view_ref = ViewRef {
        id: ViewId::new("view-1"),
        lifecycle: ViewLifecycle::Active,
    };
    assert_eq!(view_ref.id.as_str(), "view-1");
    assert_eq!(view_ref.lifecycle, ViewLifecycle::Active);
}

#[test]
fn rt09_b_redacted_and_hidden_never_expose_body() {
    let history = "historical assistant answer";
    let redacted = HostStateReadback {
        turn_index: 3,
        visibility: ReadbackVisibility::Redacted,
        body: "SECRET".to_owned(),
    };
    let hidden = HostStateReadback {
        turn_index: 3,
        visibility: ReadbackVisibility::Hidden,
        body: "SECRET".to_owned(),
    };

    assert_eq!(redacted.turn_index, 3);
    assert_eq!(redacted.text(), "");
    assert!(!redacted.text().contains("SECRET"));
    assert!(!history.contains("SECRET"));
    assert_eq!(hidden.turn_index, 3);
    assert_eq!(hidden.text(), "");
    assert!(!hidden.text().contains("SECRET"));
    assert!(!history.contains("SECRET"));
}

#[test]
fn rt09_c_epoch_forget_digest_and_idempotence() {
    let view = bound_view();
    let baseline = context("BODY_ONE", 7, 9);
    let stale_epoch = context("BODY_ONE", 8, 9);
    let forgotten = context("BODY_ONE", 7, 10);
    let changed_body = context("BODY_TWO", 7, 9);

    assert_eq!(view.digest(), Some(content_hash_for("BODY_ONE").as_str()));
    assert_eq!(view.resolve(&baseline), Ok("BODY_ONE"));
    assert_eq!(view.resolve(&baseline), Ok("BODY_ONE"));
    assert_eq!(view.resolve(&stale_epoch), Err(ViewError::StaleEpoch));
    assert_eq!(view.resolve(&forgotten), Err(ViewError::BodyForgotten));
    assert_eq!(view.resolve(&changed_body), Err(ViewError::StaleDigest));
    assert_eq!(view.resolve(&baseline), Ok("BODY_ONE"));
}

#[test]
fn rt09_d_lifecycle_precedes_digest_validation() {
    let view = bound_view();
    let baseline = context("BODY_ONE", 7, 9);

    let expired = view.clone().with_lifecycle(ViewLifecycle::Expired);
    assert_eq!(expired.digest(), view.digest());
    assert_eq!(expired.resolve(&baseline), Err(ViewError::Expired));

    let archived = view.with_lifecycle(ViewLifecycle::Archived);
    assert_eq!(
        archived.digest(),
        Some(content_hash_for("BODY_ONE").as_str())
    );
    assert_eq!(archived.resolve(&baseline), Err(ViewError::Archived));
}

#[test]
fn rt09_e_all_twelve_lifecycle_and_body_state_combinations() {
    let lifecycles = [
        ViewLifecycle::Active,
        ViewLifecycle::Expired,
        ViewLifecycle::Archived,
    ];
    let body_states = [
        BodyState::ReferenceResolvable,
        BodyState::BodyRecoverable,
        BodyState::BodyAuthoritative,
        BodyState::BodyForgotten,
    ];
    let baseline = context("BODY_ONE", 7, 9);

    for lifecycle in lifecycles {
        for body_state in body_states {
            let result = bound_view()
                .with_lifecycle(lifecycle)
                .with_body_state(body_state)
                .resolve(&baseline);
            let ok = result == Ok("BODY_ONE");

            assert_eq!(
                ok,
                lifecycle == ViewLifecycle::Active && body_state == BodyState::BodyAuthoritative
            );

            if lifecycle == ViewLifecycle::Active {
                let expected = match body_state {
                    BodyState::ReferenceResolvable | BodyState::BodyRecoverable => {
                        Err(ViewError::BodyNotAuthoritative)
                    }
                    BodyState::BodyAuthoritative => Ok("BODY_ONE"),
                    BodyState::BodyForgotten => Err(ViewError::BodyForgotten),
                };
                assert_eq!(result, expected);
            }
        }
    }

    println!("RT09_THINKING_READBACK_ISOLATED");
}
