# Lane brief: clear the two new FAILUREs on main (`crate-layering`, `Test reachability`)

Windows PowerShell, no WSL. Repository `AiMemoryBrainArchitecture`, worktree `D:\code\_aimb_lr`.
Do not modify `crates/**`. One PR only, branch `lane-ci/layering-reach`.

## 1. Reproduce each failure first
- `python -X utf8 scripts\ci\check_crate_layering.py`
- `python -X utf8 scripts\ci\check_test_reachability.py`
Record the exit code and the complete failing items, not only the last line.

## 2. Adjudicate
`crate-layering`:
- `BASELINE_DRIFT: UNEXPECTED_NORMAL_EDGES ...` means a real dependency edge exists and the baseline
  is not in sync. Add only the measured edges, one per line, with the `from -> to` pair and the
  introducing commit found by `git log -S"<crate name>" --oneline -3`. Never delete an existing edge;
  deleting an edge hides a violation.
- `FORBIDDEN_EDGE` means a real violation such as a lower layer depending on an upper layer. Do not
  touch the baseline; report the edge and its introducer.

`Test reachability`:
- When a test file is executed by no workflow, wire the self-test instead of adding it to an ignore
  list. `#2317` did the same for `scripts/ci/test_roadmap_crate_topology.py` and
  `test_check_test_reachability.py`.
- When a referenced test path does not exist, either repoint the reference at a real file or remove
  the reference and name who deleted the file.

## 3. Verify
- Both scripts exit 0.
- Their self-tests are green.
- `cargo fmt --all -- --check` exits 0.

## 4. Deliver
Add the AID and claim (probe `git ls-remote origin "refs/heads/aid-claims/AID-2026-9*"`, avoid taken
numbers), push `lane-ci/layering-reach`, open the PR, reach three green checks, squash merge, and
confirm that the next push run reports both `crate-layering` and `Test reachability` as success.
