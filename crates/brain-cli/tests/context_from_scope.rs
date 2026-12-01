use serde_json::Value;
use std::process::{Command, Output};

fn run(budget: usize) -> Output {
    let budget = budget.to_string();
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "context-from-scope",
            "--max-rendered-bytes",
            budget.as_str(),
        ])
        .output()
        .expect("failed to run brain context-from-scope")
}

fn records(output: &Output) -> Vec<Value> {
    String::from_utf8_lossy(&output.stdout)
        .lines()
        .map(|line| serde_json::from_str(line).expect("invalid JSON hop record"))
        .collect()
}

#[test]
fn context_from_scope_reports_durable_successful_hops() {
    let output = run(65_536);

    assert!(
        output.status.success(),
        "stdout:\n{}\nstderr:\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );

    let rows = records(&output);
    let hops: Vec<_> = rows
        .iter()
        .map(|row| row["hop"].as_str().unwrap())
        .collect();

    assert_eq!(hops, ["domain", "port", "context", "cli", "result"]);
    assert_eq!(rows[0]["event_id"], "event-demo-001");
    assert_eq!(rows[1]["candidate_count"], 1);
    assert_eq!(rows[1]["memory_id"], "memory-demo-001");
    assert_eq!(rows[2]["context_version"], 1);
    assert_eq!(rows[2]["entries"], 1);
    assert!(rows[2]["rendered_bytes"].as_u64().unwrap() > 0);
    assert_eq!(rows[3]["delivery"], "applied");
    assert_eq!(rows[3]["context_version"], 1);
    assert_eq!(rows[4]["ok"], true);
}

#[test]
fn context_from_scope_budget_failure_never_emits_success() {
    let output = run(1);

    assert!(!output.status.success());

    let rows = records(&output);
    let hops: Vec<_> = rows
        .iter()
        .map(|row| row["hop"].as_str().unwrap())
        .collect();

    assert_eq!(hops, ["domain", "port"]);
    assert!(!rows.iter().any(|row| row["ok"] == true));
    assert!(
        String::from_utf8_lossy(&output.stderr)
            .contains("brain: hop select: no candidates fit budget"),
        "stderr:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
}
