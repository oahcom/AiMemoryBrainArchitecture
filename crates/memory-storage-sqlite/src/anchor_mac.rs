#![forbid(unsafe_code)]
//! Internal zero-dependency FIPS 180-4 SHA-256 and RFC 2104 HMAC-SHA256
//! primitives for authenticating `AntiRollbackAnchor` files.

const SHA256_BLOCK_BYTES: usize = 64;
const SHA256_DIGEST_BYTES: usize = 32;
pub(crate) const ANCHOR_SIGNING_DOMAIN: &[u8] = b"aimba:anti-rollback-anchor:v2";

const SHA256_H0: [u32; 8] = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
];

const SHA256_K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

pub(crate) fn sha256(data: &[u8]) -> [u8; SHA256_DIGEST_BYTES] {
    let mut state = SHA256_H0;
    let bit_len = (data.len() as u64).wrapping_mul(8);

    let mut padded = Vec::with_capacity(data.len() + SHA256_BLOCK_BYTES + 9);
    padded.extend_from_slice(data);
    padded.push(0x80);
    while (padded.len() % SHA256_BLOCK_BYTES) != 56 {
        padded.push(0x00);
    }
    padded.extend_from_slice(&bit_len.to_be_bytes());

    let mut offset = 0usize;
    while offset < padded.len() {
        let block = &padded[offset..offset + SHA256_BLOCK_BYTES];
        let mut w = [0u32; 64];
        let mut i = 0usize;
        while i < 16 {
            let j = i * 4;
            w[i] = u32::from_be_bytes([block[j], block[j + 1], block[j + 2], block[j + 3]]);
            i += 1;
        }
        for k in 16..64 {
            let s0 = w[k - 15].rotate_right(7) ^ w[k - 15].rotate_right(18) ^ (w[k - 15] >> 3);
            let s1 = w[k - 2].rotate_right(17) ^ w[k - 2].rotate_right(19) ^ (w[k - 2] >> 10);
            w[k] = w[k - 16]
                .wrapping_add(s0)
                .wrapping_add(w[k - 7])
                .wrapping_add(s1);
        }

        let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut h] = state;
        for k in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let temp1 = h
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(SHA256_K[k])
                .wrapping_add(w[k]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let temp2 = s0.wrapping_add(maj);

            h = g;
            g = f;
            f = e;
            e = d.wrapping_add(temp1);
            d = c;
            c = b;
            b = a;
            a = temp1.wrapping_add(temp2);
        }

        state[0] = state[0].wrapping_add(a);
        state[1] = state[1].wrapping_add(b);
        state[2] = state[2].wrapping_add(c);
        state[3] = state[3].wrapping_add(d);
        state[4] = state[4].wrapping_add(e);
        state[5] = state[5].wrapping_add(f);
        state[6] = state[6].wrapping_add(g);
        state[7] = state[7].wrapping_add(h);
        offset += SHA256_BLOCK_BYTES;
    }

    let mut out = [0u8; SHA256_DIGEST_BYTES];
    for (i, word) in state.iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&word.to_be_bytes());
    }
    out
}

pub(crate) fn hmac_sha256(key: &[u8], data: &[u8]) -> [u8; SHA256_DIGEST_BYTES] {
    let mut key_block = [0u8; SHA256_BLOCK_BYTES];
    if key.len() > SHA256_BLOCK_BYTES {
        let hashed = sha256(key);
        key_block[..SHA256_DIGEST_BYTES].copy_from_slice(&hashed);
    } else {
        key_block[..key.len()].copy_from_slice(key);
    }

    let mut ipad = [0u8; SHA256_BLOCK_BYTES];
    let mut opad = [0u8; SHA256_BLOCK_BYTES];
    for i in 0..SHA256_BLOCK_BYTES {
        ipad[i] = key_block[i] ^ 0x36;
        opad[i] = key_block[i] ^ 0x5c;
    }

    let mut inner_input = Vec::with_capacity(SHA256_BLOCK_BYTES + data.len());
    inner_input.extend_from_slice(&ipad);
    inner_input.extend_from_slice(data);
    let inner_digest = sha256(&inner_input);

    let mut outer_input = [0u8; SHA256_BLOCK_BYTES + SHA256_DIGEST_BYTES];
    outer_input[..SHA256_BLOCK_BYTES].copy_from_slice(&opad);
    outer_input[SHA256_BLOCK_BYTES..].copy_from_slice(&inner_digest);
    sha256(&outer_input)
}

pub(crate) fn constant_time_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut diff: u8 = 0;
    for (&lhs, &rhs) in a.iter().zip(b.iter()) {
        diff |= lhs ^ rhs;
    }
    diff == 0
}

pub(crate) fn hex_encode_lower(bytes: &[u8]) -> String {
    const LUT: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(LUT[(b >> 4) as usize] as char);
        out.push(LUT[(b & 0x0f) as usize] as char);
    }
    out
}

pub(crate) fn hex_decode_any_case_32(hex_str: &str) -> Option<[u8; SHA256_DIGEST_BYTES]> {
    let raw = hex_str.as_bytes();
    if (raw.len() & 1) != 0 || raw.len() != SHA256_DIGEST_BYTES * 2 {
        return None;
    }
    let mut out = [0u8; SHA256_DIGEST_BYTES];
    let mut i = 0usize;
    while i < SHA256_DIGEST_BYTES {
        let hi = decode_nibble_any(raw[i * 2])?;
        let lo = decode_nibble_any(raw[i * 2 + 1])?;
        out[i] = (hi << 4) | lo;
        i += 1;
    }
    Some(out)
}

pub(crate) fn hex_decode_lower_32(hex_str: &str) -> Option<[u8; SHA256_DIGEST_BYTES]> {
    let raw = hex_str.as_bytes();
    if (raw.len() & 1) != 0 || raw.len() != SHA256_DIGEST_BYTES * 2 {
        return None;
    }
    let mut out = [0u8; SHA256_DIGEST_BYTES];
    let mut i = 0usize;
    while i < SHA256_DIGEST_BYTES {
        let hi = decode_nibble_lower(raw[i * 2])?;
        let lo = decode_nibble_lower(raw[i * 2 + 1])?;
        out[i] = (hi << 4) | lo;
        i += 1;
    }
    Some(out)
}

fn decode_nibble_lower(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        _ => None,
    }
}

fn decode_nibble_any(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

pub(crate) fn canonical_anchor_bytes(
    schema_version: u32,
    anchor_id: &str,
    d_fence_generation: u64,
    i_permission_epoch: u64,
    d_commit_cursor: u64,
) -> Vec<u8> {
    let id_bytes = anchor_id.as_bytes();
    let mut buf =
        Vec::with_capacity(ANCHOR_SIGNING_DOMAIN.len() + 1 + 4 + 8 + id_bytes.len() + 8 + 8 + 8);
    buf.extend_from_slice(ANCHOR_SIGNING_DOMAIN);
    buf.push(0u8);
    buf.extend_from_slice(&schema_version.to_be_bytes());
    buf.extend_from_slice(&(id_bytes.len() as u64).to_be_bytes());
    buf.extend_from_slice(id_bytes);
    buf.extend_from_slice(&d_fence_generation.to_be_bytes());
    buf.extend_from_slice(&i_permission_epoch.to_be_bytes());
    buf.extend_from_slice(&d_commit_cursor.to_be_bytes());
    buf
}

pub(crate) fn sign_anchor_hex(
    key: &[u8],
    schema_version: u32,
    anchor_id: &str,
    d_fence_generation: u64,
    i_permission_epoch: u64,
    d_commit_cursor: u64,
) -> String {
    let canonical = canonical_anchor_bytes(
        schema_version,
        anchor_id,
        d_fence_generation,
        i_permission_epoch,
        d_commit_cursor,
    );
    hex_encode_lower(&hmac_sha256(key, &canonical))
}

pub(crate) fn verify_anchor_hex(
    key: &[u8],
    schema_version: u32,
    anchor_id: &str,
    d_fence_generation: u64,
    i_permission_epoch: u64,
    d_commit_cursor: u64,
    mac_hex: &str,
) -> bool {
    let Some(provided) = hex_decode_lower_32(mac_hex) else {
        return false;
    };
    let canonical = canonical_anchor_bytes(
        schema_version,
        anchor_id,
        d_fence_generation,
        i_permission_epoch,
        d_commit_cursor,
    );
    let expected = hmac_sha256(key, &canonical);
    constant_time_eq(&expected, &provided)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rfc_4231_test_cases_1_to_4() {
        let k1 = [0x0bu8; 20];
        assert_eq!(
            hex_encode_lower(&hmac_sha256(&k1, b"Hi There")),
            "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"
        );

        assert_eq!(
            hex_encode_lower(&hmac_sha256(b"Jefe", b"what do ya want for nothing?")),
            "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
        );

        let k3 = [0xaau8; 20];
        let d3 = [0xddu8; 50];
        assert_eq!(
            hex_encode_lower(&hmac_sha256(&k3, &d3)),
            "773ea91e36800e46854db8ebd09181a72959098b3ef8c122d9635514ced565fe"
        );

        let k4: [u8; 25] = [
            0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e,
            0x0f, 0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19,
        ];
        let d4 = [0xcdu8; 50];
        assert_eq!(
            hex_encode_lower(&hmac_sha256(&k4, &d4)),
            "82558a389a443c0ea4cc819899f2083a85f0faa3e578f8077a2e3ff46729665b"
        );
    }

    #[test]
    fn anchor_sign_verify_and_tamper_rejection() {
        let key = b"0123456789abcdef0123456789abcdef";
        let mac = sign_anchor_hex(key, 2, "anchor-1", 7, 3, 42);
        assert!(verify_anchor_hex(key, 2, "anchor-1", 7, 3, 42, &mac));
        assert!(!verify_anchor_hex(key, 2, "anchor-1", 8, 3, 42, &mac));
        assert!(!verify_anchor_hex(key, 2, "anchor-1", 7, 4, 42, &mac));
        assert!(!verify_anchor_hex(key, 2, "anchor-1", 7, 3, 43, &mac));
        assert!(!verify_anchor_hex(key, 2, "anchor-2", 7, 3, 42, &mac));
        assert!(!verify_anchor_hex(key, 1, "anchor-1", 7, 3, 42, &mac));
        assert!(!verify_anchor_hex(
            key,
            2,
            "anchor-1",
            7,
            3,
            42,
            &mac.to_uppercase()
        ));
    }
}
