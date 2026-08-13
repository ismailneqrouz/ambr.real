"""Encryption-at-rest primitives.

`HmacStreamEncryptor` implements authenticated encryption using only the standard
library:

  1. Derive two subkeys (encryption + MAC) from the master key + a random salt via
     PBKDF2-HMAC-SHA256.
  2. Generate a keystream by running HMAC-SHA256 in counter mode and XOR it with
     the plaintext (a standard stream construction).
  3. Authenticate salt‖nonce‖ciphertext with HMAC-SHA256 (encrypt-then-MAC).

Decryption verifies the tag in constant time before decrypting. This is a real,
deterministic-per-nonce AEAD-style scheme suitable as a reference default; swap in
AES-GCM / Fernet / a cloud KMS by implementing the `Encryptor` protocol.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Protocol

_ITER = 100_000


class Encryptor(Protocol):
    def encrypt(self, plaintext: str) -> str: ...
    def decrypt(self, token: str) -> str: ...


class HmacStreamEncryptor:
    def __init__(self, master_key: str) -> None:
        if not master_key:
            raise ValueError("master key required")
        self._master = master_key.encode("utf-8")

    def _subkeys(self, salt: bytes) -> tuple[bytes, bytes]:
        material = hashlib.pbkdf2_hmac("sha256", self._master, salt, _ITER, dklen=64)
        return material[:32], material[32:]  # (enc_key, mac_key)

    @staticmethod
    def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
        out = bytearray()
        counter = 0
        while len(out) < length:
            block = hmac.new(enc_key, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest()
            out.extend(block)
            counter += 1
        return bytes(out[:length])

    def encrypt(self, plaintext: str) -> str:
        salt = os.urandom(16)
        nonce = os.urandom(16)
        enc_key, mac_key = self._subkeys(salt)
        data = plaintext.encode("utf-8")
        ciphertext = bytes(a ^ b for a, b in zip(data, self._keystream(enc_key, nonce, len(data))))
        tag = hmac.new(mac_key, salt + nonce + ciphertext, hashlib.sha256).digest()
        return ".".join(x.hex() for x in (salt, nonce, ciphertext, tag))

    def decrypt(self, token: str) -> str:
        try:
            salt_h, nonce_h, ct_h, tag_h = token.split(".")
            salt, nonce, ciphertext, tag = (bytes.fromhex(x) for x in (salt_h, nonce_h, ct_h, tag_h))
        except (ValueError, TypeError) as exc:
            raise ValueError("malformed secret token") from exc
        enc_key, mac_key = self._subkeys(salt)
        expected = hmac.new(mac_key, salt + nonce + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, tag):
            raise ValueError("secret authentication failed")
        plaintext = bytes(a ^ b for a, b in zip(ciphertext, self._keystream(enc_key, nonce, len(ciphertext))))
        return plaintext.decode("utf-8")
