"""Per-user envelope encryption with AES-256-GCM.

Each user has a random data key, stored only after being wrapped by the master key.
The associated data binds a ciphertext to its owner and record, so a row copied
to another user or entry fails to decrypt.
"""

import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

NONCE_BYTES = 12


def new_wrapped_key(user_id: str) -> bytes:
    data_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(NONCE_BYTES)
    master = AESGCM(get_settings().master_key_bytes())
    return nonce + master.encrypt(nonce, data_key, user_id.encode())


def _data_key(wrapped: bytes, user_id: str) -> bytes:
    master = AESGCM(get_settings().master_key_bytes())
    return master.decrypt(wrapped[:NONCE_BYTES], wrapped[NONCE_BYTES:], user_id.encode())


def encrypt(plaintext: str, wrapped: bytes, user_id: str, record_id: str) -> tuple[bytes, bytes]:
    nonce = os.urandom(NONCE_BYTES)
    aead = AESGCM(_data_key(wrapped, user_id))
    return aead.encrypt(nonce, plaintext.encode(), f"{user_id}:{record_id}".encode()), nonce


def decrypt(ciphertext: bytes, nonce: bytes, wrapped: bytes, user_id: str, record_id: str) -> str:
    aead = AESGCM(_data_key(wrapped, user_id))
    return aead.decrypt(nonce, ciphertext, f"{user_id}:{record_id}".encode()).decode()
