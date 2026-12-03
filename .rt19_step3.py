import pathlib

root = pathlib.Path(r"D:\code\wt-rt19s4")

p = root / "crates/brain-cli/tests/support/authoritative_fence.rs"
s = p.read_text(encoding="utf-8")
s = s.replace(
    "use crate::{CompilerError, PublicationAuthority, PublicationProof, StagedDerivative, WorkerLease};",
    "use memory_compiler::{\n    CompilerError, PublicationAuthority, PublicationProof, StagedDerivative, WorkerLease,\n};",
)
p.write_text(s, encoding="utf-8", newline="")

p = root / "crates/brain-cli/tests/authoritative_fence_suppression.rs"
s = p.read_text(encoding="utf-8")
s = s.replace('#![cfg(feature = "sqlite")]\n\n', "")
s = s.replace(
    "use memory_compiler::authoritative_fence::{",
    '#[path = "support/authoritative_fence.rs"]\nmod authoritative_fence;\n\nuse authoritative_fence::{',
)
p.write_text(s, encoding="utf-8", newline="")

p = root / "crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs"
s = p.read_text(encoding="utf-8")
s = s.replace(
    "use memory_compiler::authoritative_fence::{\n    AuthoritativeCompilerFenceDecision, AuthoritativeCompilerFenceGate,\n};",
    '#[path = "support/authoritative_fence.rs"]\nmod authoritative_fence;\n\nuse authoritative_fence::{\n    AuthoritativeCompilerFenceDecision, AuthoritativeCompilerFenceGate,\n};',
)
p.write_text(s, encoding="utf-8", newline="")

p = root / "crates/brain-cli/tests/event_store_digest_compat.rs"
s = p.read_text(encoding="utf-8")
s = s.replace('#![cfg(feature = "sqlite")]\n\n', "")
p.write_text(s, encoding="utf-8", newline="")

print("ok")
