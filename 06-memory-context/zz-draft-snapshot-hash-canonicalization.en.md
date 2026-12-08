# Draft: Validation Findings for Snapshot Hash Canonicalization

> **Status: Rejected / Superseded (Issue #3010)**
>
> **Normative status: Non-normative (Historical Rejected Draft)**
>
> **Decision status: Formally Rejected — Superseded by `ContextSnapshotCanonicalization-V1` (Ordered SHA-256) and `CVI-06`**
>
> This draft's proposal to sort entries by `entry_id` (order-independent hashing) and use non-cryptographic 64-bit FNV-1a is formally **REJECTED**: (1) sorting by `entry_id` breaks first-class `Reorder` semantics and Delta hash verification (`CVI-06` mandates exact ordered committed entries); (2) 64-bit FNV-1a is non-cryptographic and cannot serve as integrity evidence for `AppliedAttestation`. This file is retained solely as historical audit evidence and MUST NOT be implemented or cited as normative. Controlling specification: `ContextSnapshotCanonicalization-V1` in `06-memory-context/context-versioning.md` §14.7 and `06-memory-context/context-version-immutability-decision.md`.

## 1. Background and question for decision

`06-memory-context/context-versioning.md:186` currently marks `hash canonicalization` as `TO_VALIDATE`.

This draft asks Pillar A to review the existing implementation and test evidence and consider whether the item should move from `TO_VALIDATE` to a validated/accepted state.

The proposal concerns only the normalization of entry order for snapshot hashes. It does not claim guarantees for all serialization formats, cross-version compatibility, cross-language implementation consistency, or cryptographic security.

## 2. Current implementation evidence

The current implementation is `snapshot_hash` in `crates/memory-context/src/lib.rs`:

- It copies the input entry collection into `canonical`.
- It sorts the copied entries by `entry_id`.
- It applies `serde_json::to_vec` to the sorted collection.
- It passes the resulting byte sequence to `stable_digest`.

`stable_digest` uses FNV-1a 64-bit:

- Initial state: `0xcbf29ce484222325`.
- Each input byte is XORed into the state.
- The state is then multiplied by the FNV prime `0x100000001b3` using `wrapping_mul`.
- The output is the `fnv1a64:` prefix followed by a 16-digit hexadecimal digest.

Consequently, input order does not directly determine the serialization order used for digest calculation; canonical ordering is based on `entry_id`. “Order-independent” here means that different permutations of the same entry collection produce the same normalized digest input.

The existing unit test `snapshot_hash_is_independent_of_entry_order` constructs two collections containing the same entries in reverse order and asserts that their `snapshot_hash` results are equal.

## 3. Proposed decision

Pillar A is asked to consider moving `hash canonicalization` from `TO_VALIDATE` to a validated state, with the conclusion strictly limited to:

> For the same set of `ContextEntryVersion` entries, the current `snapshot_hash` implementation sorts by `entry_id`, serializes the sorted entries, and computes an FNV-1a 64 digest. Therefore, changing only the input entry order does not change the snapshot hash computed by this implementation.

This conclusion must not be expanded to claim that:

- FNV-1a 64 provides cryptographic collision resistance;
- different languages or JSON serializers necessarily produce identical byte sequences;
- serialized representations remain compatible across arbitrary schema versions; or
- duplicate or invalid `entry_id` inputs have validated canonicalization semantics.

## 4. Supporting reasons

1. **Explicit canonical ordering.** Before digest calculation, `snapshot_hash` copies the collection and sorts it by `entry_id`. The digest is computed from the sorted collection, not the caller's original ordering.
2. **Auditable digest input.** The sorted collection is converted to bytes through `serde_json::to_vec` and passed to `stable_digest`. The FNV-1a 64 initial value, per-byte XOR, multiplier, and output prefix are explicit in the implementation.
3. **Regression evidence.** `snapshot_hash_is_independent_of_entry_order` compares results for different permutations of the same entries. It directly tests the property under consideration rather than merely checking that the digest function returns a string.

## 5. Proposed acceptance criteria

Pillar A may consider the following criteria:

1. **Permutation invariance:** multiple permutations of the same entry collection produce identical `snapshot_hash` values.
2. **Canonical ordering:** the implementation explicitly sorts by `entry_id` before serialization and does not depend on caller ordering or the original `Vec` order.
3. **Digest algorithm identification:** the current digest is identified as FNV-1a 64 and retains the `fnv1a64:` output prefix; it is not described as a cryptographic hash.
4. **Content-sensitivity regression:** with entry IDs held constant in a test fixture, changing serialized entry content should produce a different test digest, covering the content-change path.
5. **Scope limitation:** the acceptance conclusion is limited to the current implementation, entry structure, and serialization path; cross-language behavior, cross-schema-version compatibility, and collision resistance are not implicitly included.

## 6. Limitations and open questions

- The current evidence establishes order independence within this implementation and for the same entry structure.
- The `serde_json` serialization result is part of the digest input; changes to serialization format or field representation require renewed compatibility review.
- FNV-1a 64 is a non-cryptographic digest algorithm. The ordering conclusion is not a guarantee against malicious collisions.
- This draft does not change the `TO_VALIDATE` status in `context-versioning.md` or modify any normative document.

## 7. Request for Pillar A decision

Pillar A is asked to review the code evidence, test evidence, and scope above and explicitly decide:

- whether to accept that the current implementation satisfies the property that input order does not affect the snapshot hash for the same entry collection;
- whether to move `hash canonicalization` from `TO_VALIDATE` to a validated state; and
- whether additional content-change or boundary tests are required as formal acceptance criteria.

Until Pillar A makes an explicit decision and the normative documents are updated through the governance process, this draft remains **Draft / Non-normative / Pending decision** and has no normative authority.
