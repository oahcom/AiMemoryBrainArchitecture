//! Domain-owned nominal time values.
//!
//! Event time, recorded time, and logical commit order are separate domains.
//! They cannot be compared or converted across domains.
//!
//! No Default and no From conversions are implemented.
//!
//! # Compile-time domain separation
//!
//! Event time is not logical commit order.
//!
//! ```compile_fail
//! use memory_domain::{EventTime, LogicalCommitOrder};
//!
//! let event_time = EventTime::new(1);
//! let commit_order = LogicalCommitOrder::new(1);
//!
//! let _ = event_time == commit_order;
//! ```
//!
//! Recorded time is not logical commit order.
//!
//! ```compile_fail
//! use memory_domain::{RecordedTime, LogicalCommitOrder};
//!
//! let recorded_time = RecordedTime::new(1);
//! let commit_order = LogicalCommitOrder::new(1);
//!
//! let _ = recorded_time == commit_order;
//! ```
//!
//! A canonical commit cursor is not event time.
//!
//! ```compile_fail
//! use memory_domain::{CanonicalCommitCursor, EventTime};
//!
//! let cursor = CanonicalCommitCursor::new(1);
//! let event_time = EventTime::new(1);
//!
//! let _ = cursor == event_time;
//! ```
//!
//! # External construction is forbidden
//!
//! External crates cannot construct these types using tuple struct literals.
//!
//! ```compile_fail
//! use memory_domain::EventTime;
//! let _ = EventTime(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::RecordedTime;
//! let _ = RecordedTime(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::LogicalCommitOrder;
//! let _ = LogicalCommitOrder(1);
//! ```
//!
//! # No implicit default values
//!
//! ```compile_fail
//! use memory_domain::EventTime;
//! let _ = EventTime::default();
//! ```
//!
//! ```compile_fail
//! use memory_domain::RecordedTime;
//! let _ = RecordedTime::default();
//! ```
//!
//! ```compile_fail
//! use memory_domain::LogicalCommitOrder;
//! let _ = LogicalCommitOrder::default();
//! ```

/// Time at which a domain event occurred.
///
/// Replaces the bare `u64` previously carried for event occurrence time.
/// Event time represents the event's temporal occurrence, not its
/// persistence time or canonical commit position.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct EventTime(u64);

impl EventTime {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Time at which a domain event was recorded.
///
/// Replaces the bare `u64` previously carried for event recording time.
/// Recorded time represents the recording boundary, not the event's
/// occurrence time or canonical commit position.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct RecordedTime(u64);

impl RecordedTime {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Logical position assigned by canonical commit ordering.
///
/// Replaces the bare `u64` previously carried for logical commit order.
/// This value represents logical commit order, not a client-provided
/// event timestamp or a recording timestamp.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct LogicalCommitOrder(u64);

impl LogicalCommitOrder {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn event_time_constructor_and_accessor_round_trip() {
        assert_eq!(EventTime::new(7).value(), 7);
    }

    #[test]
    fn recorded_time_constructor_and_accessor_round_trip() {
        assert_eq!(RecordedTime::new(7).value(), 7);
    }

    #[test]
    fn logical_commit_order_constructor_and_accessor_round_trip() {
        assert_eq!(LogicalCommitOrder::new(7).value(), 7);
    }

    #[test]
    fn same_domain_values_remain_orderable() {
        assert!(EventTime::new(1) < EventTime::new(2));
        assert!(RecordedTime::new(1) < RecordedTime::new(2));
        assert!(LogicalCommitOrder::new(1) < LogicalCommitOrder::new(2));
    }
}
