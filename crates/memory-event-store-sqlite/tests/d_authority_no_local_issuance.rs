#[test]
fn d_authority_adapter_contains_no_local_authority_issuance() {
    let source = include_str!("../src/d_authority_adapter.rs");

    let forbidden = [
        "MAX(",
        "saturating_add",
        "checked_add",
        "next_fence_sequence",
        "+ 1",
    ];

    for pattern in forbidden {
        assert!(
            !source.contains(pattern),
            "D authority adapter contains forbidden local issuance pattern: {pattern}"
        );
    }
}
