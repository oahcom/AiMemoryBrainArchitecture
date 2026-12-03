//! Turn-bound host state read-back. A side channel, never history (`#2183`).

use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum HostStateVisibility {
    Visible,
    Redacted,
    Hidden,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum HostStateError {
    EmptyTurnId,
    MissingVisibleContent,
    HiddenContentPresent,
}

impl std::fmt::Display for HostStateError {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for HostStateError {}

#[derive(Serialize, Clone, Debug, Eq, PartialEq)]
#[serde(try_from = "RawHostStateReadBack")]
pub struct HostStateReadBack {
    turn_id: String,
    visibility: HostStateVisibility,
    content: Option<String>,
}

#[derive(Deserialize)]
struct RawHostStateReadBack {
    turn_id: String,
    visibility: HostStateVisibility,
    content: Option<String>,
}

impl TryFrom<RawHostStateReadBack> for HostStateReadBack {
    type Error = HostStateError;

    fn try_from(raw: RawHostStateReadBack) -> Result<Self, Self::Error> {
        Self::new(raw.turn_id, raw.visibility, raw.content)
    }
}

impl HostStateReadBack {
    pub fn new(
        turn_id: impl Into<String>,
        visibility: HostStateVisibility,
        content: Option<String>,
    ) -> Result<Self, HostStateError> {
        let turn_id = turn_id.into();
        if turn_id.trim().is_empty() {
            return Err(HostStateError::EmptyTurnId);
        }
        match (visibility, &content) {
            (HostStateVisibility::Visible, None) => {
                return Err(HostStateError::MissingVisibleContent);
            }
            (HostStateVisibility::Hidden, Some(_)) => {
                return Err(HostStateError::HiddenContentPresent);
            }
            _ => {}
        }
        Ok(Self {
            turn_id,
            visibility,
            content,
        })
    }

    pub fn turn_id(&self) -> &str {
        &self.turn_id
    }

    pub fn visibility(&self) -> HostStateVisibility {
        self.visibility
    }

    pub fn content(&self) -> Option<&str> {
        self.content.as_deref()
    }

    pub fn is_visible(&self) -> bool {
        self.visibility == HostStateVisibility::Visible
    }
}
