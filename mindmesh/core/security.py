# e:\Mindmesh\mindmesh\core\security.py
"""
MindMesh Security Kernel & Verification Module (Phase 2)
Upgraded to use standardized asymmetric RS256 JWT signatures for capability authorization.
"""

import os
from datetime import datetime, timedelta
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

class TokenAuthority:
    """
    Manages asymmetric key generation, loading, and JWT validation.
    Issues cryptographically-signed RS256 JWT tokens containing capability claims.
    """
    def __init__(self, private_key_path: str, public_key_path: str):
        self.private_key_path = private_key_path
        self.public_key_path = public_key_path
        
        # Auto-create key files if missing
        if not os.path.exists(self.private_key_path) or not os.path.exists(self.public_key_path):
            self._generate_keys()
            
        self._load_keys()

    def _generate_keys(self) -> None:
        """
        Generate a new 2048-bit RSA key pair and write to disk in PEM format.
        Secures private key with 0o600 local permissions if OS supports it.
        """
        # Ensure directories exist
        private_dir = os.path.dirname(self.private_key_path)
        public_dir = os.path.dirname(self.public_key_path)
        if private_dir:
            os.makedirs(private_dir, exist_ok=True)
        if public_dir:
            os.makedirs(public_dir, exist_ok=True)

        # Generate RSA private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend()
        )
        
        # Serialize Private Key (PEM, unencrypted for local execution storage)
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        # Serialize Public Key
        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        # Write keys to file
        with open(self.private_key_path, "wb") as f:
            f.write(private_pem)
        
        # Set strict file permissions (0o600: read/write by owner only) if supported by OS
        try:
            os.chmod(self.private_key_path, 0o600)
        except AttributeError:
            pass  # chmod is not fully supported on some environments

        with open(self.public_key_path, "wb") as f:
            f.write(public_pem)

    def _load_keys(self) -> None:
        """Loads RSA PEM keys from the files into memories."""
        with open(self.private_key_path, "rb") as f:
            self.private_key = serialization.load_pem_private_key(
                f.read(),
                password=None,
                backend=default_backend()
            )
            
        with open(self.public_key_path, "rb") as f:
            self.public_key = serialization.load_pem_public_key(
                f.read(),
                backend=default_backend()
            )

    def create_token(self, session_id: str, capabilities: list[str], lifespan: int = 3600) -> str:
        """
        Builds JWT claims and signs them with the private key using the RS256 algorithm.
        """
        claims = {
            "sub": session_id,
            "capabilities": list(capabilities),
            "exp": datetime.utcnow() + timedelta(seconds=lifespan),
            "iat": datetime.utcnow()
        }
        token = jwt.encode(claims, self.private_key, algorithm="RS256")
        return token

    def verify_token(self, token: str, required_capability: str) -> dict | None:
        """
        Decodes and verifies the token string using the public key.
        Checks for expiration, signature validity, and capability presence.
        """
        try:
            # Decode using the public key
            claims = jwt.decode(token, self.public_key, algorithms=["RS256"])
            
            # Check for capability presence
            capabilities = claims.get("capabilities", [])
            if required_capability in capabilities:
                return claims
            return None
        except Exception:
            return None

    async def request_elevation(self, requester_token: str, requested_caps: list[str], lifespan: int = 60) -> str:
        """
        Dynamically elevates a compliance agent's token to target capabilities
        for a limited lifespan.
        """
        claims = self.verify_token(requester_token, "compliance.audit")
        if claims is None:
            raise PermissionError("Requester lacks compliance authorization key.")
        return self.create_token(
            session_id=claims["sub"],
            capabilities=requested_caps,
            lifespan=lifespan
        )

