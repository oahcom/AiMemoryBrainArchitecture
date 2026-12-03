import io
p="14-ai-development/work-items/AID-2026-853/manifest.yaml"
t=io.open(p,encoding="utf-8").read()
pairs=[("crates/bmcp-protocol/tests/rt_04_evidence_construction.rs","crates/bmcp-server/tests/rt_04_evidence_construction.rs"),
("crates/bmcp-protocol/tests/rt_06_permission_epoch_invalidation.rs","crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs"),
("crates/bmcp-protocol/tests/rt_17_untrusted_taint_propagation.rs","crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs"),
("crates/bmcp-protocol/tests/support/mod.rs","crates/bmcp-server/tests/support/mod.rs")]
n=0
for a,b in pairs:
    old='  - path: "%s"'%a
    new='  - path: "%s"'%b
    c=t.count(old)
    assert c==1,(a,c)
    t=t.replace(old,new); n+=c
io.open(p,"w",encoding="utf-8",newline="\n").write(t)
print("853 replaced",n)
p2="14-ai-development/work-items/AID-2026-988/manifest.yaml"
t=io.open(p2,encoding="utf-8").read()
old='  - path: "benchmarks/brain-bench/src/calibration/mod.rs"'
new='  - path: "benchmarks/brain-bench/benches/calibration/mod.rs"'
assert t.count(old)==1,t.count(old)
io.open(p2,"w",encoding="utf-8",newline="\n").write(t.replace(old,new))
print("988 replaced 1")
