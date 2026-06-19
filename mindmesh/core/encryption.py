# e:\Mindmesh\mindmesh\core\encryption.py
"""
MindMesh Encryption Engine (Phase 2)
Provides authenticated AES-256-GCM symmetric encryption for protecting variables at rest.
"""

import os
import base64
import sys

# Perform strict dependency checking for standard cryptography modules
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False

class DataVault:
    """
    Cryptographic vault for securely encrypting and decrypting data payloads.
    Utilizes AES-256-GCM authenticated encryption for maximum security.
    """
    def __init__(self, key_path: str):
        # Gracefully handle import errors on instantiation
        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError(
                "MindMesh Critical Fault: 'cryptography' library is missing from execution environment. "
                "AES-256-GCM DataVault cannot be initialized."
            )
            
        self.key_path = key_path
        
        # Load or generate key
        if not os.path.exists(self.key_path):
            self._generate_key()
            
        self._load_key()

    def _generate_key(self) -> None:
        """Generate a cryptographically random 32-byte symmetric key."""
        parent_dir = os.path.dirname(self.key_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
            
        key = os.urandom(32)
        with open(self.key_path, "wb") as f:
            f.write(key)

    def _load_key(self) -> None:
        """Load the key from the filesystem."""
        with open(self.key_path, "rb") as f:
            self._key = f.read()

    def encrypt(self, plaintext: str) -> dict:
        """
        Encrypts a plaintext string using AES-256-GCM.
        Generates a 12-byte random nonce and returns base64 encoded ciphertext and nonce.
        """
        nonce = os.urandom(12)  # Standard 96-bit GCM nonce
        aesgcm = AESGCM(self._key)
        
        plaintext_bytes = plaintext.encode("utf-8")
        ciphertext = aesgcm.encrypt(nonce, plaintext_bytes, associated_data=None)
        
        return {
            "ciphertext": base64.b64encode(ciphertext).decode("utf-8"),
            "nonce": base64.b64encode(nonce).decode("utf-8")
        }

    def decrypt(self, encrypted_data: dict) -> str:
        """
        Decrypts base64 encoded ciphertext and nonce using AES-256-GCM.
        Returns the decoded plaintext UTF-8 string.
        """
        ciphertext = base64.b64decode(encrypted_data["ciphertext"])
        nonce = base64.b64decode(encrypted_data["nonce"])
        
        aesgcm = AESGCM(self._key)
        decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, associated_data=None)
        
        return decrypted_bytes.decode("utf-8")
