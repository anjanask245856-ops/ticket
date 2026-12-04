"""Password safety.

Passwords are never stored. Only a salted hash is kept, so the original password
cannot be read back from the database.
"""
import hashlib
import hmac
import secrets

_ROUNDS = 200_000   # deliberately slow, which makes guessing passwords expensive


def hash_password(password, salt=None):
    """Return (salt, hash) as text. A new random salt is made unless one is given."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ROUNDS)
    return salt.hex(), digest.hex()


def check_password(password, salt_hex, hash_hex):
    """True when the password matches the stored salt and hash."""
    return hmac.compare_digest(hash_password(password, bytes.fromhex(salt_hex))[1], hash_hex)
