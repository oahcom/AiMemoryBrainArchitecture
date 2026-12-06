//! Legacy delivery lifecycle tests. This unbound record cannot assert Applied.

use agent_integration::{AdapterError, DeliveryRecord, DeliveryState, DeliveryState::*};

fn record_at(state: DeliveryState) -> DeliveryRecord {
    let mut record = DeliveryRecord::new(1);
    for step in [Received, Accepted] {
        if record.state() == state {
            return record;
        }
        record.transition(step).unwrap();
    }
    if record.state() != state {
        record.transition(state).unwrap();
    }
    assert_eq!(record.state(), state, "could not reach {state:?}");
    record
}

#[test]
fn legal_delivered_to_received() {
    let mut record = DeliveryRecord::new(1);
    assert_eq!(record.state(), Delivered);
    assert_eq!(record.transition(Received), Ok(()));
}

#[test]
fn legal_received_to_accepted() {
    let mut record = record_at(Received);
    assert_eq!(record.transition(Accepted), Ok(()));
}

#[test]
fn legal_received_to_rejected() {
    let mut record = record_at(Received);
    assert_eq!(record.transition(Rejected), Ok(()));
}

#[test]
fn legal_accepted_to_rejected() {
    let mut record = record_at(Accepted);
    assert_eq!(record.transition(Rejected), Ok(()));
}

#[test]
fn legal_pending_states_expire() {
    for from in [Delivered, Received, Accepted] {
        let mut record = record_at(from);
        assert_eq!(record.transition(Expired), Ok(()), "{from:?} -> Expired");
    }
}

#[test]
fn legal_pending_states_are_superseded() {
    for from in [Delivered, Received, Accepted] {
        let mut record = record_at(from);
        assert_eq!(
            record.transition(Superseded),
            Ok(()),
            "{from:?} -> Superseded"
        );
    }
}

#[test]
fn legacy_record_cannot_transition_to_applied_from_any_state() {
    for from in [Delivered, Received, Accepted] {
        let mut record = record_at(from);
        assert_eq!(
            record.transition(Applied),
            Err(AdapterError::IllegalStateTransition { from, to: Applied })
        );
        assert_eq!(record.state(), from);
    }
}

#[test]
fn illegal_delivered_to_accepted_skips_receipt() {
    let mut record = DeliveryRecord::new(1);
    assert_eq!(
        record.transition(Accepted),
        Err(AdapterError::IllegalStateTransition {
            from: Delivered,
            to: Accepted
        })
    );
    assert_eq!(record.state(), Delivered);
}

#[test]
fn illegal_backwards_transitions() {
    for (from, to) in [
        (Accepted, Received),
        (Accepted, Delivered),
        (Received, Delivered),
    ] {
        let mut record = record_at(from);
        assert_eq!(
            record.transition(to),
            Err(AdapterError::IllegalStateTransition { from, to }),
            "{from:?} -> {to:?}"
        );
        assert_eq!(record.state(), from);
    }
}

#[test]
fn illegal_terminal_states_cannot_transition() {
    let all = [
        Delivered, Received, Accepted, Applied, Rejected, Expired, Superseded,
    ];
    for from in [Rejected, Expired, Superseded] {
        let mut record = record_at(Accepted);
        record.transition(from).unwrap();
        for to in all {
            assert_eq!(
                record.transition(to),
                Err(AdapterError::IllegalStateTransition { from, to }),
                "terminal {from:?} -> {to:?}"
            );
            assert_eq!(record.state(), from);
        }
    }
}

#[test]
fn can_transition_to_matches_the_transition_guard() {
    let all = [
        Delivered, Received, Accepted, Applied, Rejected, Expired, Superseded,
    ];
    for from in [Delivered, Received, Accepted, Rejected, Expired, Superseded] {
        for to in all {
            let allowed = from.can_transition_to(to);
            let mut record = record_at(from);
            assert_eq!(
                allowed,
                record.transition(to).is_ok(),
                "can_transition_to disagrees for {from:?} -> {to:?}"
            );
        }
    }
}

#[test]
fn applied_remains_terminal_but_is_unreachable_from_legacy_record() {
    assert!(Applied.is_terminal());
    assert!(!Applied.can_transition_to(Rejected));
    let record = DeliveryRecord::new(1);
    assert_ne!(record.state(), Applied);
}
