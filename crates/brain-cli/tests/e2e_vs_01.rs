use serde_json::Value;
use std::process::{Command, Output};

fn run(budget: usize) -> Output {
    let budget = budget.to_string();
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .args(["e2e-vs-01", "--max-rendered-bytes", budget.as_str()])
        .output()
        .expect("failed to run brain e2e-vs-01")
}

fn records(output: &Output) -> Vec<Value> {
    String::from_utf8_lossy(&output.stdout)
        .lines()
        .map(|line| serde_json::from_str(line).expect("invalid JSON hop record"))
        .collect()
}

#[test]
fn e2e_vs_01_reports_all_successful_hops() {
    let output = run(65_536);
    assert!(
        output.status.success(),
        "stdout:\n{}\nstderr:\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
    let rows = records(&output);
    assert_eq!(rows.len(), 6, "{rows:?}");
    let hops: Vec<_> = rows.iter().map(|r| r["hop"].as_str().unwrap()).collect();
    assert_eq!(
        hops,
        ["domain", "store", "compiler", "context", "cli", "result"]
    );
    assert_eq!(rows[0]["event_id"], "event-demo-001");
    assert_eq!(rows[1]["memory_version_id"], "memory-version-demo-001");
    assert_eq!(rows[2]["disposition"], "blocked");
    assert_eq!(rows[3]["context_version"], 1);
    assert_eq!(rows[3]["entries"], 1);
    assert!(rows[3]["rendered_bytes"].as_u64().unwrap() > 0);
    assert_eq!(rows[4]["delivery"], "applied");
    assert_eq!(rows[5]["ok"], true);
}

#[test]
fn e2e_vs_01_budget_failure_never_emits_success() {
    let output = run(1);
    assert!(!output.status.success(), "command unexpectedly succeeded");
    let rows = records(&output);
    let hops: Vec<_> = rows.iter().map(|r| r["hop"].as_str().unwrap()).collect();
    assert_eq!(hops, ["domain", "store", "compiler"]);
    assert!(!rows.iter().any(|r| r["ok"] == true));
    assert!(String::from_utf8_lossy(&output.stderr)
        .contains("brain: hop context: rendered byte budget exceeded"));
}

#[test]
fn e2e_vs_01_budget_boundary_is_exact() {
    let baseline = run(65_536);
    assert!(
        baseline.status.success(),
        "stderr:\n{}",
        String::from_utf8_lossy(&baseline.stderr)
    );
    let rendered = records(&baseline)[3]["rendered_bytes"]
        .as_u64()
        .expect("context hop reports rendered_bytes") as usize;
    assert!(rendered > 1, "fixture renders {rendered} bytes");

    let exact = run(rendered);
    assert!(
        exact.status.success(),
        "a budget exactly equal to the rendered bytes must pass; stderr:\n{}",
        String::from_utf8_lossy(&exact.stderr)
    );
    assert_eq!(records(&exact).len(), 6);

    let short = run(rendered - 1);
    assert!(!short.status.success(), "one byte short must fail closed");
    let hops: Vec<_> = records(&short)
        .iter()
        .map(|r| r["hop"].as_str().unwrap().to_owned())
        .collect();
    assert_eq!(hops, ["domain", "store", "compiler"]);
    assert!(String::from_utf8_lossy(&short.stderr)
        .contains("brain: hop context: rendered byte budget exceeded"));
}

#[test]
fn e2e_vs_01_zero_budget_is_rejected_before_any_hop() {
    let output = run(0);
    assert!(!output.status.success(), "a zero budget must be rejected");
    assert!(
        output.stdout.is_empty(),
        "no hop record may be emitted; stdout:\n{}",
        String::from_utf8_lossy(&output.stdout)
    );
    assert!(String::from_utf8_lossy(&output.stderr)
        .contains("--max-rendered-bytes must be greater than zero"));
}

#[test]
fn e2e_vs_01_rejects_an_invalid_fixture_before_the_store_hop() {
    let dir = std::env::temp_dir().join(format!(
        "brain-e2e-bad-fixture-{}-{:?}",
        std::process::id(),
        std::thread::current().id()
    ));
    std::fs::create_dir_all(&dir).expect("create fixture directory");
    let path = dir.join("event.json");

    let mut fixture: Value = serde_json::from_str(include_str!("../fixtures/event.json"))
        .expect("fixture is valid JSON");
    fixture["event"]["event_kind"] = Value::String(String::new());
    std::fs::write(&path, serde_json::to_vec(&fixture).unwrap()).expect("write broken fixture");

    let output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args(["e2e-vs-01", "--fixture"])
        .arg(&path)
        .output()
        .expect("failed to run brain e2e-vs-01");
    let _ = std::fs::remove_dir_all(&dir);

    assert!(
        !output.status.success(),
        "a fixture that fails domain validation must fail the slice"
    );
    let hops: Vec<_> = records(&output)
        .iter()
        .map(|r| r["hop"].as_str().unwrap().to_owned())
        .collect();
    assert!(
        !hops.iter().any(|hop| hop == "store"),
        "the store hop must not run on an invalid fixture; hops were {hops:?}"
    );
    assert!(
        String::from_utf8_lossy(&output.stderr).contains("brain: hop domain:"),
        "stderr:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
}
