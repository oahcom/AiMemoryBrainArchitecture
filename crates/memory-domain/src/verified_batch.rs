//! Sealed verified candidate batch with O(1) freshness revalidation.
//!
//! Private fields prevent external struct-literal forgery:
//! ```compile_fail
//! use memory_domain::{BatchVerificationStamp, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch, VerifiedCandidateBatch};
//! let stamp = BatchVerificationStamp { tenant_id: "t".into(), permission_epoch: PermissionEpoch::new(1), forget_fence_cursor: ForgetFenceCursor::new(1), commit_cursor: CanonicalCommitCursor::new(1) };
//! let _b: VerifiedCandidateBatch<()> = VerifiedCandidateBatch { authority_id: 1, stamp, items: Vec::new(), seal_tag: [0; 32] };
//! ```
//! `map_items` is intentionally absent to prevent content tampering:
//! ```compile_fail
//! use memory_domain::{BatchSealAuthority, BatchVerificationStamp, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch, VerifiedCandidateBatch, VerifiedItemDigest};
//! struct Item(&'static str);
//! impl VerifiedItemDigest for Item { fn verified_item_digest(&self) -> String { self.0.into() } }
//! let auth = BatchSealAuthority::generate();
//! let stamp = BatchVerificationStamp::new("t", PermissionEpoch::new(1), ForgetFenceCursor::new(1), CanonicalCommitCursor::new(1)).unwrap();
//! let _tampered = VerifiedCandidateBatch::seal(&auth, stamp, vec![Item("a")]).map_items(|_| Item("b"));
//! ```
//! `BatchSealVerifier` holds verification-only privilege and cannot seal or be forged:
//! ```compile_fail
//! use memory_domain::{BatchSealAuthority, BatchSealVerifier, BatchVerificationStamp, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch, VerifiedCandidateBatch, VerifiedItemDigest};
//! struct Item(&'static str);
//! impl VerifiedItemDigest for Item { fn verified_item_digest(&self) -> String { self.0.into() } }
//! let verifier: BatchSealVerifier = BatchSealAuthority::generate().verifier();
//! let stamp = BatchVerificationStamp::new("t", PermissionEpoch::new(1), ForgetFenceCursor::new(1), CanonicalCommitCursor::new(1)).unwrap();
//! let _forged = VerifiedCandidateBatch::seal(&verifier, stamp, vec![Item("a")]);
//! ```
//! ```compile_fail
//! use memory_domain::BatchSealVerifier;
//! let _forged = BatchSealVerifier { authority_id: 1, secret: [0; 32] };
//! ```

use std::fmt;
use std::sync::atomic::{AtomicU64, Ordering};

use crate::{CanonicalCommitCursor, DomainError, ForgetFenceCursor, PermissionEpoch};

static NEXT_AUTHORITY_ID: AtomicU64 = AtomicU64::new(1);

/// Error returned when OS CSPRNG entropy is unavailable for sealing keys.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum BatchSealError {
    EntropyUnavailable,
}

impl fmt::Display for BatchSealError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::EntropyUnavailable => f.write_str("OS CSPRNG entropy unavailable"),
        }
    }
}

impl std::error::Error for BatchSealError {}

/// In-process capability token authorizing [`VerifiedCandidateBatch`] sealing
/// and verification. Intentionally non-`Clone` and non-`Default`.
pub struct BatchSealAuthority {
    authority_id: u64,
    secret: [u8; 32],
}

impl BatchSealAuthority {
    /// Generates a fresh authority from the OS CSPRNG (`/dev/urandom` on Unix,
    /// `BCryptGenRandom` on Windows), failing closed without falling back to
    /// non-CSPRNG entropy if unavailable.
    pub fn try_generate() -> Result<Self, BatchSealError> {
        let mut secret = [0u8; 32];
        fill_os_csprng(&mut secret)?;
        let authority_id = NEXT_AUTHORITY_ID.fetch_add(1, Ordering::Relaxed);
        Ok(Self {
            authority_id,
            secret,
        })
    }

    /// Generates a fresh authority from the OS CSPRNG, panicking fail-closed if
    /// OS CSPRNG entropy is unavailable.
    pub fn generate() -> Self {
        Self::try_generate().expect("OS CSPRNG unavailable: refusing non-CSPRNG fallback")
    }

    #[cfg_attr(not(test), allow(dead_code))]
    fn try_generate_from_reader<R: std::io::Read>(reader: &mut R) -> Result<Self, BatchSealError> {
        let authority_id = NEXT_AUTHORITY_ID.fetch_add(1, Ordering::Relaxed);
        let mut secret = [0u8; 32];
        reader
            .read_exact(&mut secret)
            .map_err(|_| BatchSealError::EntropyUnavailable)?;
        Ok(Self {
            authority_id,
            secret,
        })
    }

    /// Derives a verification-only handle bound to this authority.
    pub fn verifier(&self) -> BatchSealVerifier {
        BatchSealVerifier {
            authority_id: self.authority_id,
            secret: self.secret,
        }
    }
}

fn fill_os_csprng(buf: &mut [u8]) -> Result<(), BatchSealError> {
    #[cfg(unix)]
    {
        use std::io::Read;
        let mut file =
            std::fs::File::open("/dev/urandom").map_err(|_| BatchSealError::EntropyUnavailable)?;
        file.read_exact(buf)
            .map_err(|_| BatchSealError::EntropyUnavailable)
    }
    #[cfg(windows)]
    {
        const BCRYPT_USE_SYSTEM_PREFERRED_RNG: u32 = 0x0000_0002;
        #[link(name = "bcrypt")]
        extern "system" {
            fn BCryptGenRandom(
                h_algorithm: *mut core::ffi::c_void,
                pb_buffer: *mut u8,
                cb_buffer: u32,
                dw_flags: u32,
            ) -> i32;
        }
        let len = u32::try_from(buf.len()).map_err(|_| BatchSealError::EntropyUnavailable)?;
        // SAFETY: `buf.as_mut_ptr()` points to `len` writable bytes and `h_algorithm` is null
        // when `BCRYPT_USE_SYSTEM_PREFERRED_RNG` is passed.
        let status = unsafe {
            BCryptGenRandom(
                core::ptr::null_mut(),
                buf.as_mut_ptr(),
                len,
                BCRYPT_USE_SYSTEM_PREFERRED_RNG,
            )
        };
        if status == 0 {
            Ok(())
        } else {
            Err(BatchSealError::EntropyUnavailable)
        }
    }
    #[cfg(not(any(unix, windows)))]
    {
        let _ = buf;
        Err(BatchSealError::EntropyUnavailable)
    }
}

impl fmt::Debug for BatchSealAuthority {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("BatchSealAuthority")
            .field("authority_id", &self.authority_id)
            .finish_non_exhaustive()
    }
}

/// Read-only verification handle derived from a [`BatchSealAuthority`].
/// Can verify and unpack batches, but cannot mint or seal new ones.
#[derive(Clone)]
pub struct BatchSealVerifier {
    authority_id: u64,
    secret: [u8; 32],
}

impl fmt::Debug for BatchSealVerifier {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("BatchSealVerifier")
            .field("authority_id", &self.authority_id)
            .finish_non_exhaustive()
    }
}

/// Canonical digest of a verified candidate item bound into a batch seal tag.
pub trait VerifiedItemDigest {
    fn verified_item_digest(&self) -> String;
}

/// Error returned when a verified batch fails seal verification or freshness checks.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum BatchFreshnessError {
    InvalidSeal,
    PermissionEpochStale {
        verified: PermissionEpoch,
        current: PermissionEpoch,
    },
    ForgetFenceStale {
        verified: ForgetFenceCursor,
        current: ForgetFenceCursor,
    },
}

impl std::fmt::Display for BatchFreshnessError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::InvalidSeal => write!(f, "verified batch seal verification failed"),
            Self::PermissionEpochStale { verified, current } => write!(
                f,
                "verified batch permission epoch {} is stale against current {}",
                verified.value(),
                current.value()
            ),
            Self::ForgetFenceStale { verified, current } => write!(
                f,
                "verified batch forget-fence cursor {} is stale against current {}",
                verified.value(),
                current.value()
            ),
        }
    }
}

impl std::error::Error for BatchFreshnessError {}

/// Immutable verification stamp bound to one admitted candidate batch.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BatchVerificationStamp {
    tenant_id: String,
    permission_epoch: PermissionEpoch,
    forget_fence_cursor: ForgetFenceCursor,
    commit_cursor: CanonicalCommitCursor,
}

impl BatchVerificationStamp {
    pub fn new(
        tenant_id: impl Into<String>,
        permission_epoch: PermissionEpoch,
        forget_fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
    ) -> Result<Self, DomainError> {
        let tenant_id = tenant_id.into();
        if tenant_id.trim().is_empty() {
            return Err(DomainError::EmptyRequiredField("tenant_id"));
        }
        Ok(Self {
            tenant_id,
            permission_epoch,
            forget_fence_cursor,
            commit_cursor,
        })
    }

    pub fn tenant_id(&self) -> &str {
        &self.tenant_id
    }
    pub const fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }
    pub const fn forget_fence_cursor(&self) -> ForgetFenceCursor {
        self.forget_fence_cursor
    }
    pub const fn commit_cursor(&self) -> CanonicalCommitCursor {
        self.commit_cursor
    }
}

/// Sealed batch of candidates that passed single-pass admission under a
/// [`BatchVerificationStamp`] and [`BatchSealAuthority`].
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedCandidateBatch<T> {
    authority_id: u64,
    stamp: BatchVerificationStamp,
    items: Vec<T>,
    seal_tag: [u8; 32],
}

impl<T: VerifiedItemDigest> VerifiedCandidateBatch<T> {
    pub fn seal(
        authority: &BatchSealAuthority,
        stamp: BatchVerificationStamp,
        items: Vec<T>,
    ) -> Self {
        let seal_tag = compute_seal_tag(authority.authority_id, &authority.secret, &stamp, &items);
        Self {
            authority_id: authority.authority_id,
            stamp,
            items,
            seal_tag,
        }
    }

    /// Verifies the verifier-bound seal tag, revalidates epoch/fence freshness
    /// in O(1), and unpacks `(stamp, items)` only if every check succeeds.
    pub fn verify_and_unpack(
        self,
        verifier: &BatchSealVerifier,
        current_epoch: PermissionEpoch,
        current_fence: ForgetFenceCursor,
    ) -> Result<(BatchVerificationStamp, Vec<T>), BatchFreshnessError> {
        if self.authority_id != verifier.authority_id {
            return Err(BatchFreshnessError::InvalidSeal);
        }
        let expected = compute_seal_tag(
            verifier.authority_id,
            &verifier.secret,
            &self.stamp,
            &self.items,
        );
        if !constant_time_eq(&self.seal_tag, &expected) {
            return Err(BatchFreshnessError::InvalidSeal);
        }
        self.revalidate_freshness(current_epoch, current_fence)?;
        Ok((self.stamp, self.items))
    }
}

impl<T> VerifiedCandidateBatch<T> {
    pub fn stamp(&self) -> &BatchVerificationStamp {
        &self.stamp
    }
    pub fn items(&self) -> &[T] {
        &self.items
    }
    pub fn len(&self) -> usize {
        self.items.len()
    }
    pub fn is_empty(&self) -> bool {
        self.items.is_empty()
    }

    /// O(1) revocation and forget-fence freshness gate.
    pub fn revalidate_freshness(
        &self,
        current_epoch: PermissionEpoch,
        current_fence: ForgetFenceCursor,
    ) -> Result<(), BatchFreshnessError> {
        if current_epoch != self.stamp.permission_epoch {
            return Err(BatchFreshnessError::PermissionEpochStale {
                verified: self.stamp.permission_epoch,
                current: current_epoch,
            });
        }
        if current_fence != self.stamp.forget_fence_cursor {
            return Err(BatchFreshnessError::ForgetFenceStale {
                verified: self.stamp.forget_fence_cursor,
                current: current_fence,
            });
        }
        Ok(())
    }
}

fn constant_time_eq(left: &[u8; 32], right: &[u8; 32]) -> bool {
    let mut diff = 0u8;
    for (a, b) in left.iter().zip(right.iter()) {
        diff |= a ^ b;
    }
    diff == 0
}

fn push_len_prefixed(buf: &mut Vec<u8>, bytes: &[u8]) {
    buf.extend_from_slice(&(bytes.len() as u64).to_be_bytes());
    buf.extend_from_slice(bytes);
}

fn compute_seal_tag<T: VerifiedItemDigest>(
    authority_id: u64,
    secret: &[u8; 32],
    stamp: &BatchVerificationStamp,
    items: &[T],
) -> [u8; 32] {
    let mut payload = Vec::with_capacity(128 + items.len() * 64);
    payload.extend_from_slice(b"aimba.verified_candidate_batch.seal.v1\0");
    payload.extend_from_slice(&authority_id.to_be_bytes());
    push_len_prefixed(&mut payload, stamp.tenant_id.as_bytes());
    payload.extend_from_slice(&stamp.permission_epoch.value().to_be_bytes());
    payload.extend_from_slice(&stamp.forget_fence_cursor.value().to_be_bytes());
    payload.extend_from_slice(&stamp.commit_cursor.value().to_be_bytes());
    payload.extend_from_slice(&(items.len() as u64).to_be_bytes());
    for item in items {
        let digest = item.verified_item_digest();
        push_len_prefixed(&mut payload, digest.as_bytes());
    }
    hmac_sha256(secret, &payload)
}

fn hmac_sha256(key: &[u8], msg: &[u8]) -> [u8; 32] {
    let mut block = [0u8; 64];
    if key.len() > 64 {
        block[..32].copy_from_slice(&sha256_bytes(key));
    } else {
        block[..key.len()].copy_from_slice(key);
    }
    let mut ipad = Vec::with_capacity(64 + msg.len());
    for byte in block {
        ipad.push(byte ^ 0x36);
    }
    ipad.extend_from_slice(msg);
    let inner = sha256_bytes(&ipad);
    let mut opad = [0u8; 96];
    for (i, byte) in block.into_iter().enumerate() {
        opad[i] = byte ^ 0x5c;
    }
    opad[64..96].copy_from_slice(&inner);
    sha256_bytes(&opad)
}

fn sha256_bytes(input: &[u8]) -> [u8; 32] {
    const K: [u32; 64] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4,
        0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe,
        0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f,
        0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
        0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc,
        0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
        0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116,
        0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
        0xc67178f2,
    ];
    let mut msg = input.to_vec();
    let bit_len = (input.len() as u64).wrapping_mul(8);
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bit_len.to_be_bytes());
    let mut h = [
        0x6a09e667u32,
        0xbb67ae85,
        0x3c6ef372,
        0xa54ff53a,
        0x510e527f,
        0x9b05688c,
        0x1f83d9ab,
        0x5be0cd19,
    ];
    // `msg` is zero-padded to a multiple of 64 above, so there is never a tail.
    for chunk in msg.as_chunks::<64>().0 {
        let mut w = [0u32; 64];
        for (i, word) in w.iter_mut().take(16).enumerate() {
            *word = u32::from_be_bytes([
                chunk[i * 4],
                chunk[i * 4 + 1],
                chunk[i * 4 + 2],
                chunk[i * 4 + 3],
            ]);
        }
        for i in 16..64 {
            let (x, y) = (w[i - 15], w[i - 2]);
            let s0 = x.rotate_right(7) ^ x.rotate_right(18) ^ (x >> 3);
            let s1 = y.rotate_right(17) ^ y.rotate_right(19) ^ (y >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut hh] = h;
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ (!e & g);
            let t1 = hh
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let t2 = s0.wrapping_add(maj);
            hh = g;
            g = f;
            f = e;
            e = d.wrapping_add(t1);
            d = c;
            c = b;
            b = a;
            a = t1.wrapping_add(t2);
        }
        for (slot, delta) in h.iter_mut().zip([a, b, c, d, e, f, g, hh]) {
            *slot = slot.wrapping_add(delta);
        }
    }
    let mut out = [0u8; 32];
    for (i, word) in h.into_iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&word.to_be_bytes());
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Clone, Debug, Eq, PartialEq)]
    struct TestItem(&'static str);
    impl VerifiedItemDigest for TestItem {
        fn verified_item_digest(&self) -> String {
            self.0.to_owned()
        }
    }

    fn stamp() -> BatchVerificationStamp {
        BatchVerificationStamp::new(
            "tenant-a",
            PermissionEpoch::new(3),
            ForgetFenceCursor::new(10),
            CanonicalCommitCursor::new(25),
        )
        .unwrap()
    }

    #[test]
    fn stamp_rejects_blank_tenant() {
        assert_eq!(
            BatchVerificationStamp::new(
                "   ",
                PermissionEpoch::new(1),
                ForgetFenceCursor::new(1),
                CanonicalCommitCursor::new(1)
            ),
            Err(DomainError::EmptyRequiredField("tenant_id"))
        );
    }

    #[test]
    fn revalidate_freshness_rejects_epoch_or_fence_drift() {
        let authority = BatchSealAuthority::generate();
        let batch =
            VerifiedCandidateBatch::seal(&authority, stamp(), vec![TestItem("m1"), TestItem("m2")]);
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(3), ForgetFenceCursor::new(10)),
            Ok(())
        );
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(4), ForgetFenceCursor::new(10)),
            Err(BatchFreshnessError::PermissionEpochStale {
                verified: PermissionEpoch::new(3),
                current: PermissionEpoch::new(4)
            })
        );
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(3), ForgetFenceCursor::new(11)),
            Err(BatchFreshnessError::ForgetFenceStale {
                verified: ForgetFenceCursor::new(10),
                current: ForgetFenceCursor::new(11)
            })
        );
    }

    #[test]
    fn verify_and_unpack_rejects_forged_authority_and_accepts_matching_authority() {
        let trusted = BatchSealAuthority::generate();
        let verifier = trusted.verifier();
        let forged = BatchSealAuthority::generate();
        let items = vec![TestItem("m1"), TestItem("m2")];
        let forged_batch = VerifiedCandidateBatch::seal(&forged, stamp(), items.clone());
        assert_eq!(
            forged_batch.verify_and_unpack(
                &verifier,
                PermissionEpoch::new(3),
                ForgetFenceCursor::new(10)
            ),
            Err(BatchFreshnessError::InvalidSeal)
        );
        let valid_batch = VerifiedCandidateBatch::seal(&trusted, stamp(), items.clone());
        let (unpacked_stamp, unpacked_items) = valid_batch
            .verify_and_unpack(
                &verifier,
                PermissionEpoch::new(3),
                ForgetFenceCursor::new(10),
            )
            .unwrap();
        assert_eq!(unpacked_stamp, stamp());
        assert_eq!(unpacked_items, items);
    }

    #[test]
    fn sha256_matches_nist_fips_180_4_known_answer_vectors() {
        let hex = |bytes: [u8; 32]| bytes.iter().map(|b| format!("{b:02x}")).collect::<String>();
        assert_eq!(
            hex(sha256_bytes(b"")),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
        assert_eq!(
            hex(sha256_bytes(b"abc")),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        assert_eq!(
            hex(sha256_bytes(
                b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"
            )),
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
        );
    }

    #[test]
    fn hmac_sha256_matches_rfc_4231_known_answer_vectors() {
        let hex = |bytes: [u8; 32]| bytes.iter().map(|b| format!("{b:02x}")).collect::<String>();
        assert_eq!(
            hex(hmac_sha256(&[0x0bu8; 20], b"Hi There")),
            "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"
        );
        assert_eq!(
            hex(hmac_sha256(b"Jefe", b"what do ya want for nothing?")),
            "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
        );
    }

    #[test]
    fn authority_generation_fails_closed_when_csprng_reader_fails() {
        let mut empty = std::io::Cursor::new(&[][..]);
        assert_eq!(
            BatchSealAuthority::try_generate_from_reader(&mut empty).unwrap_err(),
            BatchSealError::EntropyUnavailable
        );
    }
}
