import pytest

from app.integrations.woocommerce.signature import (
    InvalidSignature,
    compute_signature,
    verify_signature,
)


def test_verify_signature_accepts_valid_hmac():
    secret = "test-secret"
    body = b'{"id": 1}'
    signature = compute_signature(secret, body)
    verify_signature(secret, body, signature)


def test_verify_signature_rejects_invalid_or_missing():
    secret = "test-secret"
    body = b'{"id": 1}'
    with pytest.raises(InvalidSignature):
        verify_signature(secret, body, "wrong-signature")
    with pytest.raises(InvalidSignature):
        verify_signature(secret, body, None)
