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
