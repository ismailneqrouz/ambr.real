"""Secret Management (Part 11).

Enterprise secrets — API keys, OAuth tokens, model/provider keys, webhook
secrets — scoped to a workspace, organization, or tenant. Encrypted at rest and
**never** returned to the frontend: the API exposes only redacted metadata; the
plaintext is decryptable solely by trusted server-side callers (the integration
platform) under `can_manage_secrets`, and every reveal is audited.

`Encryptor` is the pluggable crypto seam. The default `HmacStreamEncryptor` is a
real encrypt-then-MAC construction over the standard library (PBKDF2 key
derivation, an HMAC-SHA256 keystream, and an HMAC authentication tag). For
production, bind an AES-GCM / Fernet / cloud-KMS `Encryptor` in bootstrap — the
`SecretService` is unchanged.
"""

from backend.platform.secrets.encryptor import Encryptor, HmacStreamEncryptor
from backend.platform.secrets.service import SecretRecord, SecretScope, SecretService

__all__ = ["SecretService", "SecretRecord", "SecretScope", "Encryptor", "HmacStreamEncryptor"]
