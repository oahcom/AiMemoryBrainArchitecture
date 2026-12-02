//! ThinkingView and its independent, recoverable history.
//!
//! ThinkingView history is separate from host message history. A view contains
//! a summary, a recoverable body reference, and a configurable retention
//! policy. A digest alone is never accepted as a recoverable reference.
//!
//! This module does not change existing context budget or selection semantics.

use serde::{Deserialize, Serialize};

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
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ThinkingView {
    /// Human-readable summary.
    pub summary: String,
    /// Reference to recoverable original content.
    pub recoverable_ref: RecoverableRef,
    /// Configurable retention policy.
    pub retention: RetentionPolicy,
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
        assert_eq!(window.views[0].summary, "3");
        assert_eq!(window.views[1].summary, "4");
        assert_eq!(window.views[2].summary, "5");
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
}
