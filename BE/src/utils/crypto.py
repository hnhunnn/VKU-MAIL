import json
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken

from src.config.settings import settings

_fernet: Optional[Fernet] = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = settings.session_encryption_key.strip()
        if not key:
            raise ValueError(
                "SESSION_ENCRYPTION_KEY is not set. "
                "Generate one with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    return _fernet


def encrypt_text(value: str) -> str:
    if not value:
        return ""
    return _get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_text(value: str) -> str:
    if not value:
        return ""
    try:
        return _get_fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt stored secret.") from exc


def encrypt_json(data: Optional[Dict[str, Any]]) -> str:
    if not data:
        return ""
    return encrypt_text(json.dumps(data))


def decrypt_json(value: str) -> Optional[Dict[str, Any]]:
    if not value:
        return None
    return json.loads(decrypt_text(value))
