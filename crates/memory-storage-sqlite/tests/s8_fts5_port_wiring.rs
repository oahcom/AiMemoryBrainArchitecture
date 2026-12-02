//! S8 FTS5 public retrieval Port wiring regression test.
//!
//! This test should turn GREEN only when MemoryStorage exposes a retrieval
//! method accepting both a query-bearing argument and `&[ScopeRef]`.
//!
//! The SQLite adapter companion test independently verifies the existing
//! adapter-level Scope authorization implementation.
//!
//! The negative test rejects retrieval methods without an explicit Scope
//! parameter.
//!
//! These tests assert public Port wiring and authorization-contract shape.
//! They do NOT assert retrieval quality, ranking quality, or recall accuracy.

const MEMORY_STORAGE_SOURCE: &str = include_str!("../../memory-storage/src/lib.rs");

const SQLITE_FTS5_SOURCE: &str = include_str!("../src/fts5.rs");

const RETRIEVAL_METHOD_NAMES: &[&str] = &["search", "query", "retrieve", "recall", "candidates"];

/// Extract a Rust brace-delimited body using brace-depth matching.
fn extract_braced_body(source: &str, opening: usize) -> &str {
    let bytes = source.as_bytes();
    let mut depth = 0usize;

    for index in opening..bytes.len() {
        match bytes[index] {
            b'{' => depth += 1,
            b'}' => {
                depth = depth.checked_sub(1).expect("unbalanced Rust braces");

                if depth == 0 {
                    return &source[opening + 1..index];
                }
            }
            _ => {}
        }
    }

    panic!("Rust declaration has no matching closing brace");
}

/// Find the MemoryStorage trait body.
fn memory_storage_trait_body(source: &str) -> &str {
    let trait_start = source
        .find("pub trait MemoryStorage")
        .expect("MemoryStorage trait declaration must exist");

    let opening = source[trait_start..]
        .find('{')
        .map(|offset| trait_start + offset)
        .expect("MemoryStorage trait must have an opening brace");

    extract_braced_body(source, opening)
}

/// Locate retrieval method declarations and extract their complete
/// parameter lists, including multiline parameters.
///
/// Each returned declaration extends from `fn` through the matching
/// closing parenthesis of its parameter list.
fn retrieval_method_declarations<'a>(trait_body: &'a str) -> Vec<(&'a str, &'a str)> {
    let bytes = trait_body.as_bytes();
    let mut declarations = Vec::new();
    let mut search_from = 0usize;

    while search_from < bytes.len() {
        let relative = match trait_body[search_from..].find("fn ") {
            Some(position) => position,
            None => break,
        };

        let fn_start = search_from + relative;

        if fn_start > 0 {
            let previous = bytes[fn_start - 1];

            if previous.is_ascii_alphanumeric() || previous == b'_' {
                search_from = fn_start + 3;
                continue;
            }
        }

        let name_start = fn_start + 3;

        let name_end = trait_body[name_start..]
            .find(|character: char| {
                character == '(' || character == '<' || character.is_whitespace()
            })
            .map(|offset| name_start + offset);

        let Some(name_end) = name_end else {
            break;
        };

        let method_name = trait_body[name_start..name_end].trim();

        if !RETRIEVAL_METHOD_NAMES.contains(&method_name) {
            search_from = name_end;
            continue;
        }

        let Some(relative_opening) = trait_body[name_end..].find('(') else {
            search_from = name_end;
            continue;
        };

        let opening = name_end + relative_opening;

        let mut depth = 0usize;
        let mut closing = None;

        for index in opening..bytes.len() {
            match bytes[index] {
                b'(' => depth += 1,
                b')' => {
                    depth = depth
                        .checked_sub(1)
                        .expect("unbalanced Rust parameter parentheses");

                    if depth == 0 {
                        closing = Some(index);
                        break;
                    }
                }
                _ => {}
            }
        }

        let Some(closing) = closing else {
            panic!(
                "retrieval method `{method_name}` has an unterminated \
                 parameter list"
            );
        };

        declarations.push((method_name, &trait_body[fn_start..closing + 1]));

        search_from = closing + 1;
    }

    declarations
}

/// Check for both a query-bearing parameter and an explicit Scope slice.
fn has_query_and_scope_parameters(declaration: &str) -> bool {
    let has_scope = declaration.contains("&[ScopeRef]");

    let has_query = [
        "query: &str",
        "query: String",
        "query: &String",
        "search: &str",
        "search: String",
        "search: &String",
        "request: &",
    ]
    .iter()
    .any(|parameter| declaration.contains(parameter));

    has_query && has_scope
}

#[test]
fn memory_storage_port_must_expose_scoped_lexical_retrieval() {
    let trait_body = memory_storage_trait_body(MEMORY_STORAGE_SOURCE);

    let retrieval_methods = retrieval_method_declarations(trait_body);

    assert!(
        !retrieval_methods.is_empty(),
        "RED: MemoryStorage has no public retrieval method. \
         Expected search/query/retrieve/recall/candidates accepting \
         a query-bearing argument and `&[ScopeRef]`. \
         Current Port exposes only ID/cursor-based reads."
    );

    let scoped_methods: Vec<&str> = retrieval_methods
        .iter()
        .filter(|(_, declaration)| has_query_and_scope_parameters(declaration))
        .map(|(_, declaration)| *declaration)
        .collect();

    assert!(
        !scoped_methods.is_empty(),
        "RED: MemoryStorage contains retrieval declarations, but none \
         accepts both a query-bearing argument and `&[ScopeRef]`. \
         Multiline declarations are inspected as complete parameter \
         lists. Declarations found: {retrieval_methods:#?}"
    );
}

#[test]
fn sqlite_adapter_retains_scope_authorization_filtering() {
    let method_position = SQLITE_FTS5_SOURCE
        .find("pub fn search_fts5")
        .expect("GREEN: SQLite adapter must retain its public search_fts5 method");

    let opening = SQLITE_FTS5_SOURCE[method_position..]
        .find('{')
        .map(|offset| method_position + offset)
        .expect("GREEN: search_fts5 must have an opening function body");

    let declaration = &SQLITE_FTS5_SOURCE[method_position..opening];

    assert!(
        declaration.contains("scope: &[ScopeRef]"),
        "GREEN requirement violated: complete search_fts5 \
         declaration must accept `scope: &[ScopeRef]`."
    );

    let body = extract_braced_body(SQLITE_FTS5_SOURCE, opening);

    for required in ["validate_scope_set", "json_each", "scope_allowed"] {
        assert!(
            body.contains(required),
            "GREEN requirement violated: search_fts5 body is missing \
             required Scope authorization evidence `{required}`."
        );
    }
}

#[test]
fn memory_storage_port_must_not_expose_unscoped_retrieval() {
    let trait_body = memory_storage_trait_body(MEMORY_STORAGE_SOURCE);

    let unscoped_methods: Vec<&str> = retrieval_method_declarations(trait_body)
        .into_iter()
        .filter(|(_, declaration)| !declaration.contains("&[ScopeRef]"))
        .map(|(_, declaration)| declaration)
        .collect();

    assert!(
        unscoped_methods.is_empty(),
        "RED: MemoryStorage exposes a retrieval method without \
         `&[ScopeRef]`. Unscoped public retrieval is forbidden. \
         Offending declarations: {unscoped_methods:#?}"
    );
}

#[test]
fn source_files_used_by_this_test_are_nonempty() {
    assert!(
        !MEMORY_STORAGE_SOURCE.trim().is_empty(),
        "MemoryStorage source must not be empty"
    );

    assert!(
        !SQLITE_FTS5_SOURCE.trim().is_empty(),
        "SQLite FTS5 source must not be empty"
    );

    let adapter_path = concat!(env!("CARGO_MANIFEST_DIR"), "/src/fts5.rs");

    let adapter_contents =
        std::fs::read_to_string(adapter_path).expect("SQLite FTS5 adapter source must be readable");

    assert_eq!(
        adapter_contents, SQLITE_FTS5_SOURCE,
        "included SQLite FTS5 source must match the current adapter file"
    );
}
