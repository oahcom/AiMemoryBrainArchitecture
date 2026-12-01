use memory_domain::is_rfc3339_utc;

#[test]
fn rfc3339_leap_second_accepts_utc_day_end() {
    assert!(
        is_rfc3339_utc("2026-11-22T23:59:60Z"),
        "assertion failed: expected 2026-11-22T23:59:60Z to be valid"
    );
}

#[test]
fn rfc3339_leap_second_accepts_fractional_utc_day_end() {
    assert!(
        is_rfc3339_utc("2026-11-22T23:59:60.123Z"),
        "assertion failed: expected 2026-11-22T23:59:60.123Z to be valid"
    );
}

#[test]
fn rfc3339_leap_second_rejects_nonterminal_hour_minute() {
    assert!(
        !is_rfc3339_utc("2026-11-22T13:45:60Z"),
        "assertion failed: expected 2026-11-22T13:45:60Z to be invalid"
    );
}

#[test]
fn rfc3339_leap_second_rejects_midnight() {
    assert!(
        !is_rfc3339_utc("2026-11-22T00:00:60Z"),
        "assertion failed: expected 2026-11-22T00:00:60Z to be invalid"
    );
}

#[test]
fn rfc3339_leap_second_rejects_nonterminal_minute() {
    assert!(
        !is_rfc3339_utc("2026-11-22T23:58:60Z"),
        "assertion failed: expected 2026-11-22T23:58:60Z to be invalid"
    );
}

#[test]
fn rfc3339_leap_second_preserves_normal_final_second() {
    assert!(
        is_rfc3339_utc("2026-11-22T23:59:59Z"),
        "assertion failed: expected 2026-11-22T23:59:59Z to be valid"
    );
}

#[test]
fn rfc3339_leap_second_preserves_existing_february_assertion() {
    assert!(
        is_rfc3339_utc("2024-02-29T23:59:60.123Z"),
        "assertion failed: expected 2024-02-29T23:59:60.123Z to be valid"
    );
}
