"""Executable structural acceptance tests for SEC17-04 (not runtime claims)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
INVENTORY = ROOT / "09-security-governance/global-forget-target-inventory-and-completion-evidence.md"
FENCE = ROOT / "03-memory-brain/forget-fence-operation-and-publication-gate.md"


def test_registry_is_closed_world_jointly_signed_and_monotonic():
    text = CONTRACT.read_text(encoding="utf-8")
    for token in (
        "GlobalProducerAndRecipientInventoryRegistry", "Owner I and Owner A",
        "target_inventory_version", "inventory_manifest_digest", "d_registry_digest",
        "i_global_inventory_digest", "ReconciliationProof", "delta_missing_in_d",
        "delta_unattested_in_i", "delta_attribute_mismatch", "BLOCKED_REGISTRY_INCOMPLETE",
    ):
        assert token in text


def test_shadow_consumers_fail_before_any_data_or_capability_is_granted():
    text = CONTRACT.read_text(encoding="utf-8")
    for token in (
        "ShadowConsumerDetectionAndQuarantineRule", "caller_inventory_target_id",
        "registry_version_pin", "registry_manifest_digest_pin",
        "ERR_UNREGISTERED_FORGET_TARGET", "capability-lease revocation",
    ):
        assert token in text
    assert text.index("before it receives protected bytes") < text.index("Admission rejects")


def test_six_evidence_domains_and_storage_joint_authority_are_explicit():
    text = CONTRACT.read_text(encoding="utf-8")
    for token in (
        "SixOwnerForgetConformanceEvidenceMatrix", "D — Memory Brain / Governance / ForgetFence", "E — Memory Compiler",
        "F — Memory Runtime", "G — Storage / Context", "H — BMCP Protocol",
        "sanitization_method", "crypto_shred_key_ids", "compaction_watermark_lsn",
        "backup_tier_retention_fence_gen", "Owners G + D + I",
    ):
        assert token in text
    assert "There is no tenth Storage Owner" in text


def test_completion_is_exact_tuple_and_exact_coverage_fail_closed():
    text = CONTRACT.read_text(encoding="utf-8")
    for token in (
        "GlobalForgetStatus = COMPLETE", "covered_target_ids", "forget_operation_id",
        "target_inventory_version", "forget_fence_generation", "scope_id",
        "5/6 receipt", "ForgetFenceGeneration", "PermissionEpoch", "I-13", "I-20",
    ):
        assert token in text


def test_all_six_sec17_04_gates_are_present_and_named():
    text = CONTRACT.read_text(encoding="utf-8")
    for number in range(1, 7):
        assert f"GATE-SEC17-04-0{number}" in text


def test_primary_external_frameworks_are_linked_with_non_claims():
    text = CONTRACT.read_text(encoding="utf-8")
    for token in (
        "NIST.CSWP.40", "GDPR Article 17(2)", "CJEU C-129/21",
        "NIST SP 800-88 Rev. 2", "SLSA v1.0 Provenance", "in-toto Link Predicate",
        "not as claims of certification or legal advice",
    ):
        assert token in text


def test_existing_authority_documents_link_back_without_reassigning_fence():
    inventory = INVENTORY.read_text(encoding="utf-8")
    fence = FENCE.read_text(encoding="utf-8")
    assert "Owner G" in inventory and "Owners G + D + I" in inventory
    assert "Storage Owner" not in inventory
    assert "SEC17-04 global registry and shadow-consumer gate" in fence
    assert "D remains the sole issuer and advancer of `ForgetFence`" in fence


def test_bilingual_mirrors_exist_and_owner_mapping_has_no_tenth_owner():
    name = CONTRACT.name
    en = ROOT / "docs/en/09-security-governance" / name
    zh = ROOT / "docs/zh-CN/09-security-governance" / name
    assert en.is_file() and zh.is_file()
    assert "GlobalProducerAndRecipientInventoryRegistry" in en.read_text(encoding="utf-8")
    assert "封闭世界声明" in zh.read_text(encoding="utf-8")
    text = CONTRACT.read_text(encoding="utf-8")
    assert "Owners A–I" in text
    assert "No I-25 is introduced" in text
