//! ThinkingView and its independent, recoverable history.
//!
//! ThinkingView history is separate from host message history. A view contains
//! a summary, a recoverable body reference, and a configurable retention
//! policy. A digest alone is never accepted as a recoverable reference.
//!
//! This module does not change existing context budget or selection semantics.

use serde::de::{self, Deserializer};
use serde::{Deserialize, Serialize};
use std::fmt;

/// A reference to recoverable thinking content.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum RecoverableRef {
    /// Anchor identifying a message in the host's message history.
    HostMessageAnchor {
        /// Host-provided message identifier.
        message_id: String,
    },
    /// Alias identifying a separately stored body.
    BodyAlias {
        /// Recoverable body alias.
        alias: String,
    },
    /// Inline recoverable body content.
    InlineBody {
        /// Original body content.
        content: String,
    },
    /// A digest without a recoverable body.
    ///
    /// This variant is accepted as input data but rejected by
    /// `ThinkingView::new`.
    DigestOnly {
        /// Content digest.
        content_hash: String,
    },
}

impl RecoverableRef {
    fn is_recoverable(&self) -> bool {
        match self {
            Self::HostMessageAnchor { message_id } => !message_id.is_empty(),
            Self::BodyAlias { alias } => !alias.is_empty(),
            Self::InlineBody { content } => !content.is_empty(),
            Self::DigestOnly { .. } => false,
        }
    }
}

/// Retention policy for a thinking view.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum RetentionPolicy {
    /// Retain the view for the specified number of steps.
    RetainSteps(u32),
    /// Retain the view until the specified Unix timestamp.
    RetainUntilUnix(i64),
    /// Retain the view for the lifetime of its session.
    SessionScoped,
}

impl Default for RetentionPolicy {
    /// Returns the experimental default retention policy.
    ///
    /// [待实测校准]
    fn default() -> Self {
        Self::SessionScoped
    }
}

/// A thinking history entry with recoverable content.
///
/// Fields are private: [`ThinkingView::new`] and the controlled `Deserialize`
/// implementation are the only construction paths, and both reject
/// [`RecoverableRef::DigestOnly`]. An external struct literal is a compile error:
///
/// ```compile_fail,E0451
/// // Expected compiler error: E0451 (fields of `ThinkingView` are private).
/// let view = memory_context::orthogonal::thinking_view::ThinkingView {
///     summary: String::new(),
///     recoverable_ref: memory_context::orthogonal::thinking_view::RecoverableRef::DigestOnly {
///         content_hash: String::new(),
///     },
///     retention: memory_context::orthogonal::thinking_view::RetentionPolicy::SessionScoped,
/// };
/// ```
#[derive(Clone, Debug, Eq, PartialEq, Serialize)]
pub struct ThinkingView {
    summary: String,
    recoverable_ref: RecoverableRef,
    retention: RetentionPolicy,
}

/// Errors raised when constructing a thinking view.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ThinkingViewError {
    /// A digest alone cannot recover the original content.
    DigestOnlyNotRecoverable,
    /// The supplied recoverable reference is empty.
    EmptyRecoverableReference,
}

impl ThinkingView {
    /// Constructs a thinking view, rejecting digest-only references.
    pub fn new(
        summary: String,
        recoverable_ref: RecoverableRef,
        retention: RetentionPolicy,
    ) -> Result<Self, ThinkingViewError> {
        if matches!(recoverable_ref, RecoverableRef::DigestOnly { .. }) {
            return Err(ThinkingViewError::DigestOnlyNotRecoverable);
        }

        if !recoverable_ref.is_recoverable() {
            return Err(ThinkingViewError::EmptyRecoverableReference);
        }

        Ok(Self {
            summary,
            recoverable_ref,
            retention,
        })
    }

    /// Returns the human-readable summary.
    pub fn summary(&self) -> &str {
        &self.summary
    }

    /// Returns the recoverable reference. It is never [`RecoverableRef::DigestOnly`].
    pub fn recoverable_ref(&self) -> &RecoverableRef {
        &self.recoverable_ref
    }

    /// Returns the retention policy.
    pub fn retention(&self) -> &RetentionPolicy {
        &self.retention
    }
}

impl fmt::Display for ThinkingViewError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DigestOnlyNotRecoverable => formatter.write_str("digest only, not recoverable"),
            Self::EmptyRecoverableReference => formatter.write_str("empty recoverable reference"),
        }
    }
}

impl std::error::Error for ThinkingViewError {}

/// Controlled deserialization: every decoded value goes through
/// [`ThinkingView::new`], so a serialized digest-only reference is rejected
/// instead of materializing an unrecoverable view.
impl<'de> Deserialize<'de> for ThinkingView {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        #[derive(Deserialize)]
        struct ThinkingViewParts {
            summary: String,
            recoverable_ref: RecoverableRef,
            retention: RetentionPolicy,
        }

        let parts = ThinkingViewParts::deserialize(deserializer)?;

        Self::new(parts.summary, parts.recoverable_ref, parts.retention).map_err(de::Error::custom)
    }
}

/// A bounded window of thinking history.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ThinkingWindow {
    /// Maximum number of retained views.
    pub k: usize,
    /// Views ordered from oldest to newest.
    pub views: Vec<ThinkingView>,
}

impl ThinkingWindow {
    /// Creates a thinking window.
    pub fn new(k: usize) -> Self {
        Self {
            k,
            views: Vec::new(),
        }
    }

    /// Removes the oldest views until at most `k` remain.
    ///
    /// The newest views are always retained.
    pub fn trim_to_k(&mut self) {
        let excess = self.views.len().saturating_sub(self.k);

        if excess > 0 {
            self.views.drain(..excess);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn view(summary: &str) -> ThinkingView {
        ThinkingView::new(
            summary.to_owned(),
            RecoverableRef::HostMessageAnchor {
                message_id: format!("message-{summary}"),
            },
            RetentionPolicy::default(),
        )
        .expect("host message anchor must be recoverable")
    }

    #[test]
    fn digest_only_reference_is_rejected() {
        let result = ThinkingView::new(
            "summary".to_owned(),
            RecoverableRef::DigestOnly {
                content_hash: "sha256-example".to_owned(),
            },
            RetentionPolicy::default(),
        );

        assert!(result.is_err());
        assert_eq!(
            result.unwrap_err(),
            ThinkingViewError::DigestOnlyNotRecoverable
        );
    }

    #[test]
    fn host_message_anchor_is_accepted() {
        let result = ThinkingView::new(
            "summary".to_owned(),
            RecoverableRef::HostMessageAnchor {
                message_id: "host-message-1".to_owned(),
            },
            RetentionPolicy::default(),
        );

        assert!(result.is_ok());
    }

    #[test]
    fn empty_alias_is_rejected() {
        let result = ThinkingView::new(
            "summary".to_owned(),
            RecoverableRef::BodyAlias {
                alias: String::new(),
            },
            RetentionPolicy::default(),
        );

        assert_eq!(
            result.unwrap_err(),
            ThinkingViewError::EmptyRecoverableReference
        );
    }

    #[test]
    fn window_trims_oldest_and_keeps_latest_k() {
        let mut window = ThinkingWindow::new(3);

        for index in 1..=5 {
            window.views.push(view(&index.to_string()));
        }

        window.trim_to_k();

        assert_eq!(window.views.len(), 3);
        assert_eq!(window.views[0].summary(), "3");
        assert_eq!(window.views[1].summary(), "4");
        assert_eq!(window.views[2].summary(), "5");
    }

    #[test]
    fn zero_sized_window_removes_all_views() {
        let mut window = ThinkingWindow::new(0);
        window.views.push(view("1"));

        window.trim_to_k();

        assert!(window.views.is_empty());
    }

    #[test]
    fn default_retention_is_session_scoped() {
        assert_eq!(RetentionPolicy::default(), RetentionPolicy::SessionScoped);
    }

    #[test]
    fn serde_rejects_a_serialized_digest_only_view() {
        let digest_only = r#"{
            "summary": "summary",
            "recoverable_ref": {"DigestOnly": {"content_hash": "sha256-example"}},
            "retention": "SessionScoped"
        }"#;

        let result = serde_json::from_str::<ThinkingView>(digest_only);

        assert!(result.is_err());
    }

    #[test]
    fn serde_accepts_a_recoverable_view() {
        let serialized = serde_json::to_string(&view("1")).expect("serialization must succeed");

        let restored: ThinkingView =
            serde_json::from_str(&serialized).expect("recoverable view must decode");

        assert_eq!(restored, view("1"));
    }
}
