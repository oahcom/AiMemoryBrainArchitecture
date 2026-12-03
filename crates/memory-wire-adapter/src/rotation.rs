//! Whole-turn tail rotation (`RT-11`).
//!
//! Rotation operates on `ConversationTurn` units only. Because a turn owns its
//! `ToolExchange`, a call/result pair can never be split by a rotation.

use crate::history::ConversationHistory;

/// Keep the last `keep_turns` whole turns. `keep_turns >= len` keeps everything.
pub fn rotate_tail(history: &ConversationHistory, keep_turns: usize) -> ConversationHistory {
    let turns = history.turns();
    let start = turns.len().saturating_sub(keep_turns);
    ConversationHistory::new(turns[start..].to_vec())
}
