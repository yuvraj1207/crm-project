import base64
import hashlib
import hmac


class InvalidSignature(Exception):
    pass


def compute_signature(secret: str, body: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
    return base64.b64encode(digest).decode("ascii")


def verify_signature(secret: str, body: bytes, received: str | None) -> None:
    if not received or not hmac.compare_digest(compute_signature(secret, body), received):
        raise InvalidSignature("Bad webhook signature")