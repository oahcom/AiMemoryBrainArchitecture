//! Structural cache breakpoint metadata. Never a chat message (`NT-03`).

use memory_context::orthogonal::cache_policy::CachePolicy;
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum CacheBreakpointError {
    EmptyProvider,
    EmptyModel,
    InvalidPrefixDigest,
    InvalidSchemaDigest,
}

impl std::fmt::Display for CacheBreakpointError {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for CacheBreakpointError {}

/// `sha256:` + exactly 64 lowercase/uppercase hex characters.
#[derive(Serialize, Deserialize, Clone, Debug, Eq, PartialEq)]
#[serde(try_from = "String", into = "String")]
pub struct ContentDigest(String);

impl ContentDigest {
    pub fn new(value: impl Into<String>) -> Result<Self, CacheBreakpointError> {
        let value = value.into();
        let Some(hex) = value.strip_prefix("sha256:") else {
            return Err(CacheBreakpointError::InvalidPrefixDigest);
        };
        if hex.len() != 64 || !hex.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err(CacheBreakpointError::InvalidPrefixDigest);
        }
        Ok(Self(value))
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl TryFrom<String> for ContentDigest {
    type Error = CacheBreakpointError;

    fn try_from(value: String) -> Result<Self, Self::Error> {
        Self::new(value)
    }
}

impl From<ContentDigest> for String {
    fn from(value: ContentDigest) -> Self {
        value.0
    }
}

#[derive(Serialize, Clone, Debug, Eq, PartialEq)]
#[serde(try_from = "RawCacheBreakpoint")]
pub struct CacheBreakpoint {
    provider: String,
    model: String,
    prefix_digest: ContentDigest,
    schema_digest: ContentDigest,
    cache_policy: CachePolicy,
}

#[derive(Deserialize)]
struct RawCacheBreakpoint {
    provider: String,
    model: String,
    prefix_digest: ContentDigest,
    schema_digest: ContentDigest,
    cache_policy: CachePolicy,
}

impl TryFrom<RawCacheBreakpoint> for CacheBreakpoint {
    type Error = CacheBreakpointError;

    fn try_from(raw: RawCacheBreakpoint) -> Result<Self, Self::Error> {
        Self::new(
            raw.provider,
            raw.model,
            raw.prefix_digest,
            raw.schema_digest,
            raw.cache_policy,
        )
    }
}

impl CacheBreakpoint {
    pub fn new(
        provider: impl Into<String>,
        model: impl Into<String>,
        prefix_digest: ContentDigest,
        schema_digest: ContentDigest,
        cache_policy: CachePolicy,
    ) -> Result<Self, CacheBreakpointError> {
        let provider = provider.into();
        if provider.trim().is_empty() {
            return Err(CacheBreakpointError::EmptyProvider);
        }
        let model = model.into();
        if model.trim().is_empty() {
            return Err(CacheBreakpointError::EmptyModel);
        }
        Ok(Self {
            provider,
            model,
            prefix_digest,
            schema_digest,
            cache_policy,
        })
    }

    pub fn provider(&self) -> &str {
        &self.provider
    }

    pub fn model(&self) -> &str {
        &self.model
    }

    pub fn prefix_digest(&self) -> &ContentDigest {
        &self.prefix_digest
    }

    pub fn schema_digest(&self) -> &ContentDigest {
        &self.schema_digest
    }

    pub fn cache_policy(&self) -> CachePolicy {
        self.cache_policy
    }
}
