use memory_storage::StorageError;
use sha2::{Digest, Sha256};

const HMAC_BLOCK_SIZE: usize = 64;

/// RFC 2104 HMAC-SHA256.
pub(crate) fn hmac_sha256(key: &[u8], message: &[u8]) -> [u8; 32] {
    let mut normalized_key = [0u8; HMAC_BLOCK_SIZE];

    if key.len() > HMAC_BLOCK_SIZE {
        let digest = Sha256::digest(key);
        normalized_key[..digest.len()].copy_from_slice(&digest);
    } else {
        normalized_key[..key.len()].copy_from_slice(key);
    }

    let mut inner_pad = [0x36u8; HMAC_BLOCK_SIZE];
    let mut outer_pad = [0x5cu8; HMAC_BLOCK_SIZE];

    for index in 0..HMAC_BLOCK_SIZE {
        inner_pad[index] ^= normalized_key[index];
        outer_pad[index] ^= normalized_key[index];
    }

    let mut inner = Sha256::new();
    inner.update(inner_pad);
    inner.update(message);
    let inner_digest = inner.finalize();

    let mut outer = Sha256::new();
    outer.update(outer_pad);
    outer.update(inner_digest);

    let digest = outer.finalize();
    let mut output = [0u8; 32];
    output.copy_from_slice(&digest);
    output
}

pub(crate) fn hex_encode(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut output = String::with_capacity(bytes.len() * 2);

    for byte in bytes {
        output.push(HEX[(byte >> 4) as usize] as char);
        output.push(HEX[(byte & 0x0f) as usize] as char);
    }

    output
}

pub(crate) fn hex_decode(value: &str) -> Result<Vec<u8>, StorageError> {
    if value.len() != 64 {
        return Err(StorageError::PermissionDenied);
    }

    let bytes = value.as_bytes();
    let mut output = Vec::with_capacity(32);

    for pair in bytes.as_chunks::<2>().0 {
        let high = (pair[0] as char)
            .to_digit(16)
            .ok_or(StorageError::PermissionDenied)?;
        let low = (pair[1] as char)
            .to_digit(16)
            .ok_or(StorageError::PermissionDenied)?;
        output.push(((high << 4) | low) as u8);
    }

    Ok(output)
}

/// Compares equal-length byte strings without data-dependent early exit.
pub(crate) fn constant_time_eq(left: &[u8], right: &[u8]) -> bool {
    if left.len() != right.len() {
        return false;
    }

    let mut difference = 0u8;
    for index in 0..left.len() {
        difference |= left[index] ^ right[index];
    }

    difference == 0
}
