//! Phase 1 NFC Canonicalization Profile and 4 Domain-Separated Digests.
//!
//! Strictly implements UAX #15 NFC (Unicode 15.0.0) without NFKC, case folding,
//! or implicit trimming. Produces byte-for-byte identical canonical JSON and
//! SHA-256 digests with `08-bmcp-protocol/validators/phase1_nfc_digest.py`.

use crate::nfc_tables::{
    CANONICAL_DECOMP_TABLE, CCC_TABLE, PRIMARY_COMPOSITES_TABLE, UNICODE_VERSION,
};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fmt;

pub const PHASE1_NFC_PROFILE_ID: &str = "BMCP-PHASE1-NFC-V1";
pub const PHASE1_NFC_UNICODE_VERSION: &str = UNICODE_VERSION;

const HANGUL_SBASE: u32 = 0xAC00;
const HANGUL_LBASE: u32 = 0x1100;
const HANGUL_VBASE: u32 = 0x1161;
const HANGUL_TBASE: u32 = 0x11A7;
const HANGUL_LCOUNT: u32 = 19;
const HANGUL_VCOUNT: u32 = 21;
const HANGUL_TCOUNT: u32 = 28;
const HANGUL_NCOUNT: u32 = HANGUL_VCOUNT * HANGUL_TCOUNT; // 588
const HANGUL_SCOUNT: u32 = HANGUL_LCOUNT * HANGUL_NCOUNT; // 11172

#[inline]
fn canonical_combining_class(cp: u32) -> u8 {
    match CCC_TABLE.binary_search_by_key(&cp, |&(k, _)| k) {
        Ok(idx) => CCC_TABLE[idx].1,
        Err(_) => 0,
    }
}

fn decompose_canonical_scalar(cp: u32, out: &mut Vec<u32>) {
    if (HANGUL_SBASE..HANGUL_SBASE + HANGUL_SCOUNT).contains(&cp) {
        let s_index = cp - HANGUL_SBASE;
        let l = HANGUL_LBASE + s_index / HANGUL_NCOUNT;
        let v = HANGUL_VBASE + (s_index % HANGUL_NCOUNT) / HANGUL_TCOUNT;
        let t_offset = s_index % HANGUL_TCOUNT;
        out.push(l);
        out.push(v);
        if t_offset != 0 {
            out.push(HANGUL_TBASE + t_offset);
        }
        return;
    }

    if let Ok(idx) = CANONICAL_DECOMP_TABLE.binary_search_by_key(&cp, |&(k, _, _)| k) {
        let (_, first, second) = CANONICAL_DECOMP_TABLE[idx];
        decompose_canonical_scalar(first, out);
        if second != 0 {
            decompose_canonical_scalar(second, out);
        }
    } else {
        out.push(cp);
    }
}

#[inline]
fn compose_pair(first: u32, second: u32) -> Option<u32> {
    // Hangul L + V -> LV
    if (HANGUL_LBASE..HANGUL_LBASE + HANGUL_LCOUNT).contains(&first)
        && (HANGUL_VBASE..HANGUL_VBASE + HANGUL_VCOUNT).contains(&second)
    {
        let l_index = first - HANGUL_LBASE;
        let v_index = second - HANGUL_VBASE;
        return Some(HANGUL_SBASE + (l_index * HANGUL_VCOUNT + v_index) * HANGUL_TCOUNT);
    }

    // Hangul LV + T -> LVT
    if (HANGUL_SBASE..HANGUL_SBASE + HANGUL_SCOUNT).contains(&first)
        && (first - HANGUL_SBASE).is_multiple_of(HANGUL_TCOUNT)
        && (HANGUL_TBASE + 1..HANGUL_TBASE + HANGUL_TCOUNT).contains(&second)
    {
        return Some(first + (second - HANGUL_TBASE));
    }

    let key = ((first as u64) << 32) | (second as u64);
    PRIMARY_COMPOSITES_TABLE
        .binary_search_by_key(&key, |&(k, _)| k)
        .ok()
        .map(|idx| PRIMARY_COMPOSITES_TABLE[idx].1)
}

/// Normalize a UTF-8 string to Unicode Normalization Form C (UAX #15, Unicode 15.0.0).
///
/// Strictly NFC only: never performs NFKC compatibility folding, case folding, or trimming.
pub fn normalize_nfc(input: &str) -> String {
    if input.is_ascii() {
        return input.to_owned();
    }

    // Step 1: Canonical Decomposition (NFD)
    let mut scalars = Vec::with_capacity(input.len());
    for ch in input.chars() {
        decompose_canonical_scalar(ch as u32, &mut scalars);
    }

    // Step 2: Canonical Ordering Algorithm (stable sort of non-zero CCC runs)
    let mut i = 0;
    while i < scalars.len() {
        if canonical_combining_class(scalars[i]) == 0 {
            i += 1;
            continue;
        }
        let start = i;
        while i < scalars.len() && canonical_combining_class(scalars[i]) != 0 {
            i += 1;
        }
        // Stable insertion sort on scalars[start..i] by CCC
        for j in (start + 1)..i {
            let key = scalars[j];
            let key_ccc = canonical_combining_class(key);
            let mut k = j;
            while k > start && canonical_combining_class(scalars[k - 1]) > key_ccc {
                scalars[k] = scalars[k - 1];
                k -= 1;
            }
            scalars[k] = key;
        }
    }

    // Step 3: Canonical Composition
    let mut composed: Vec<u32> = Vec::with_capacity(scalars.len());
    let mut starter_idx: Option<usize> = None;
    let mut last_cc: u8 = 0;

    for cp in scalars {
        let cc = canonical_combining_class(cp);
        if let Some(s_idx) = starter_idx {
            if last_cc == 0 || last_cc < cc {
                if let Some(combined) = compose_pair(composed[s_idx], cp) {
                    composed[s_idx] = combined;
                    continue;
                }
            }
        }
        if cc == 0 {
            starter_idx = Some(composed.len());
            last_cc = 0;
        } else {
            last_cc = cc;
        }
        composed.push(cp);
    }

    let mut result = String::with_capacity(input.len());
    for cp in composed {
        if let Some(ch) = char::from_u32(cp) {
            result.push(ch);
        }
    }
    result
}

/// Returns true iff `input` is already in Unicode Normalization Form C (NFC).
pub fn is_nfc(input: &str) -> bool {
    if input.is_ascii() {
        return true;
    }
    normalize_nfc(input) == input
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Hash)]
pub enum Phase1Mode {
    /// Verification mode: strictly rejects any non-NFC string.
    StrictVerify,
    /// Construction mode: applies NFC normalization and rejects post-NFC key collisions.
    Canonicalize,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Phase1CanonicalError {
    ControlCharacter {
        path: String,
        codepoint: u32,
    },
    FloatingPointNotAllowed {
        path: String,
    },
    IntegerOutOfRange {
        path: String,
    },
    NonNfcString {
        path: String,
    },
    NfcKeyCollision {
        path: String,
        normalized_key: String,
    },
}

impl fmt::Display for Phase1CanonicalError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::ControlCharacter { path, codepoint } => {
                write!(
                    f,
                    "{path}: control character U+{codepoint:04X} is forbidden in Phase 1"
                )
            }
            Self::FloatingPointNotAllowed { path } => {
                write!(f, "{path}: floating-point numbers are forbidden in Phase 1")
            }
            Self::IntegerOutOfRange { path } => {
                write!(
                    f,
                    "{path}: integer is outside supported 64-bit range [-(2^63), 2^64 - 1]"
                )
            }
            Self::NonNfcString { path } => {
                write!(f, "{path}: string is not in Unicode NFC form")
            }
            Self::NfcKeyCollision {
                path,
                normalized_key,
            } => {
                write!(
                    f,
                    "{path}: object keys collide after NFC normalization: {normalized_key:?}"
                )
            }
        }
    }
}

impl std::error::Error for Phase1CanonicalError {}

fn classify_non_64bit_number(n: &serde_json::Number, path: &str) -> Phase1CanonicalError {
    const MIN_I64_F64: f64 = -9_223_372_036_854_775_808.0; // -2^63 (exact in IEEE-754 f64)
    const MAX_U64_PLUS_ONE_F64: f64 = 18_446_744_073_709_551_616.0; // 2^64 (exact in IEEE-754 f64)
    let raw = n.to_string();
    let is_plain_integer_repr = !raw.contains('.') && !raw.contains('e') && !raw.contains('E');
    if is_plain_integer_repr
        || n.as_f64()
            .is_some_and(|f| f.is_finite() && (f <= MIN_I64_F64 || f >= MAX_U64_PLUS_ONE_F64))
    {
        Phase1CanonicalError::IntegerOutOfRange {
            path: path.to_owned(),
        }
    } else {
        Phase1CanonicalError::FloatingPointNotAllowed {
            path: path.to_owned(),
        }
    }
}

fn check_no_control_chars(s: &str, path: &str) -> Result<(), Phase1CanonicalError> {
    for ch in s.chars() {
        let cp = ch as u32;
        if cp <= 0x1F || cp == 0x7F {
            return Err(Phase1CanonicalError::ControlCharacter {
                path: path.to_owned(),
                codepoint: cp,
            });
        }
    }
    Ok(())
}

fn process_string(s: &str, path: &str, mode: Phase1Mode) -> Result<String, Phase1CanonicalError> {
    check_no_control_chars(s, path)?;
    match mode {
        Phase1Mode::StrictVerify => {
            if !is_nfc(s) {
                return Err(Phase1CanonicalError::NonNfcString {
                    path: path.to_owned(),
                });
            }
            Ok(s.to_owned())
        }
        Phase1Mode::Canonicalize => {
            let normalized = normalize_nfc(s);
            check_no_control_chars(&normalized, path)?;
            Ok(normalized)
        }
    }
}

fn write_json_string(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            other => out.push(other),
        }
    }
    out.push('"');
}

fn write_canonical_value(
    value: &Value,
    path: &str,
    mode: Phase1Mode,
    out: &mut String,
) -> Result<(), Phase1CanonicalError> {
    match value {
        Value::Null => out.push_str("null"),
        Value::Bool(true) => out.push_str("true"),
        Value::Bool(false) => out.push_str("false"),
        Value::Number(n) => {
            if let Some(i) = n.as_i64() {
                out.push_str(&i.to_string());
            } else if let Some(u) = n.as_u64() {
                out.push_str(&u.to_string());
            } else {
                return Err(classify_non_64bit_number(n, path));
            }
        }
        Value::String(s) => {
            let processed = process_string(s, path, mode)?;
            write_json_string(&processed, out);
        }
        Value::Array(items) => {
            out.push('[');
            for (idx, item) in items.iter().enumerate() {
                if idx > 0 {
                    out.push(',');
                }
                let child_path = format!("{path}[{idx}]");
                write_canonical_value(item, &child_path, mode, out)?;
            }
            out.push(']');
        }
        Value::Object(map) => {
            // BTreeMap<String, &Value> sorts keys by UTF-8 byte order == Unicode scalar value order.
            let mut sorted: BTreeMap<String, &Value> = BTreeMap::new();
            for (raw_key, child) in map {
                let key_path = format!("{path}.<key:{raw_key}>");
                let key = process_string(raw_key, &key_path, mode)?;
                if sorted.contains_key(&key) {
                    return Err(Phase1CanonicalError::NfcKeyCollision {
                        path: path.to_owned(),
                        normalized_key: key,
                    });
                }
                sorted.insert(key, child);
            }
            out.push('{');
            for (idx, (key, child)) in sorted.into_iter().enumerate() {
                if idx > 0 {
                    out.push(',');
                }
                write_json_string(&key, out);
                out.push(':');
                let child_path = format!("{path}.{key}");
                write_canonical_value(child, &child_path, mode, out)?;
            }
            out.push('}');
        }
    }
    Ok(())
}

/// Produce deterministic Phase 1 canonical JSON bytes.
pub fn canonicalize_phase1_json(
    value: &Value,
    mode: Phase1Mode,
) -> Result<Vec<u8>, Phase1CanonicalError> {
    let mut out = String::new();
    write_canonical_value(value, "$", mode, &mut out)?;
    Ok(out.into_bytes())
}

/// Verify that every string (key and value) in a JSON value is NFC-normalized
/// and contains no forbidden Phase 1 control characters.
pub fn verify_value_phase1_nfc(value: &Value) -> Result<(), Phase1CanonicalError> {
    fn walk(value: &Value, path: &str) -> Result<(), Phase1CanonicalError> {
        match value {
            Value::Null | Value::Bool(_) => Ok(()),
            Value::Number(n) => {
                if n.as_i64().is_some() || n.as_u64().is_some() {
                    Ok(())
                } else {
                    Err(classify_non_64bit_number(n, path))
                }
            }
            Value::String(s) => {
                let _ = process_string(s, path, Phase1Mode::StrictVerify)?;
                Ok(())
            }
            Value::Array(items) => {
                for (idx, item) in items.iter().enumerate() {
                    walk(item, &format!("{path}[{idx}]"))?;
                }
                Ok(())
            }
            Value::Object(map) => {
                for (k, v) in map {
                    let _ =
                        process_string(k, &format!("{path}.<key:{k}>"), Phase1Mode::StrictVerify)?;
                    walk(v, &format!("{path}.{k}"))?;
                }
                Ok(())
            }
        }
    }
    walk(value, "$")
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Hash)]
pub enum DigestDomain {
    TargetSetDigest,
    LineageManifestDigest,
    ManagedRegionHash,
    FinalRequestHash,
}

impl DigestDomain {
    pub const fn prefix_bytes(self) -> &'static [u8] {
        match self {
            Self::TargetSetDigest => b"BMCP-PHASE1-NFC-V1\0target_set_digest\0",
            Self::LineageManifestDigest => b"BMCP-PHASE1-NFC-V1\0lineage_manifest_digest\0",
            Self::ManagedRegionHash => b"BMCP-PHASE1-NFC-V1\0managed_region_hash\0",
            Self::FinalRequestHash => b"BMCP-PHASE1-NFC-V1\0final_request_hash\0",
        }
    }

    pub const fn domain_name(self) -> &'static str {
        match self {
            Self::TargetSetDigest => "target_set_digest",
            Self::LineageManifestDigest => "lineage_manifest_digest",
            Self::ManagedRegionHash => "managed_region_hash",
            Self::FinalRequestHash => "final_request_hash",
        }
    }
}

fn sha256_hex_with_domain(domain: DigestDomain, canonical_bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(domain.prefix_bytes());
    hasher.update(canonical_bytes);
    let digest = hasher.finalize();
    let mut hex = String::with_capacity(64);
    for byte in digest {
        use std::fmt::Write;
        let _ = write!(&mut hex, "{:02x}", byte);
    }
    hex
}

/// Strongly-typed digest for the `target_set_digest` domain.
#[derive(Clone, Debug, Eq, PartialEq, Hash)]
pub struct TargetSetDigest(String);

/// Strongly-typed digest for the `lineage_manifest_digest` domain.
#[derive(Clone, Debug, Eq, PartialEq, Hash)]
pub struct LineageManifestDigest(String);

/// Strongly-typed digest for the `managed_region_hash` domain.
#[derive(Clone, Debug, Eq, PartialEq, Hash)]
pub struct ManagedRegionHash(String);

/// Strongly-typed digest for the `final_request_hash` domain.
#[derive(Clone, Debug, Eq, PartialEq, Hash)]
pub struct FinalRequestHash(String);

macro_rules! impl_typed_digest {
    ($ty:ident, $domain:expr) => {
        impl $ty {
            pub fn compute(value: &Value, mode: Phase1Mode) -> Result<Self, Phase1CanonicalError> {
                let bytes = canonicalize_phase1_json(value, mode)?;
                Ok(Self(sha256_hex_with_domain($domain, &bytes)))
            }

            pub fn compute_strict(value: &Value) -> Result<Self, Phase1CanonicalError> {
                Self::compute(value, Phase1Mode::StrictVerify)
            }

            pub fn compute_canonicalized(value: &Value) -> Result<Self, Phase1CanonicalError> {
                Self::compute(value, Phase1Mode::Canonicalize)
            }

            pub fn as_hex(&self) -> &str {
                &self.0
            }

            pub const fn domain() -> DigestDomain {
                $domain
            }
        }
    };
}

impl_typed_digest!(TargetSetDigest, DigestDomain::TargetSetDigest);
impl_typed_digest!(LineageManifestDigest, DigestDomain::LineageManifestDigest);
impl_typed_digest!(ManagedRegionHash, DigestDomain::ManagedRegionHash);
impl_typed_digest!(FinalRequestHash, DigestDomain::FinalRequestHash);

/// Compute the Phase 1 SHA-256 hex digest for any specified domain.
pub fn compute_domain_digest(
    domain: DigestDomain,
    value: &Value,
    mode: Phase1Mode,
) -> Result<String, Phase1CanonicalError> {
    let bytes = canonicalize_phase1_json(value, mode)?;
    Ok(sha256_hex_with_domain(domain, &bytes))
}
