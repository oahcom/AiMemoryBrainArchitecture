//! The compiler's admission seam.
//!
//! The contract and its data types live in `memory-storage`; the compiler
//! consumes the durable ledger only through `AdmissionLedger`, so this module
//! names no driver, connection, transaction or SQL type. The concrete store is
//! constructed by the composition root (`brain-cli`) and injected.

pub use memory_storage::admission::*;

use std::time::{SystemTime, UNIX_EPOCH};

/// Current UTC wall-clock timestamp helper retained for durable evidence.
pub fn timestamp_unix_nanos() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos()
}

/// The dev-baseline issuer's clock, formatted as RFC 3339 UTC.
///
/// Validation checks syntax and equality only; it never decides freshness, so a
/// small civil-date conversion is enough and no time-zone database is involved.
pub fn rfc3339_utc_now() -> String {
    let seconds = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs();
    let days = (seconds / 86_400) as i64;
    let of_day = seconds % 86_400;
    // Howard Hinnant's civil_from_days: shift the epoch to 0000-03-01.
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let day = doy - (153 * mp + 2) / 5 + 1;
    let month = if mp < 10 { mp + 3 } else { mp - 9 };
    let year = yoe + era * 400 + i64::from(month <= 2);
    format!(
        "{year:04}-{month:02}-{day:02}T{:02}:{:02}:{:02}Z",
        of_day / 3600,
        (of_day % 3600) / 60,
        of_day % 60
    )
}
