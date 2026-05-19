from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify() -> None:
    password = 'S3cureP@ssword'
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password('wrong-password', hashed) is False


def test_access_token_roundtrip() -> None:
    token = create_access_token('user-123')
    payload = decode_token(token, expected_type='access')

    assert payload['sub'] == 'user-123'
    assert payload['type'] == 'access'


def test_refresh_token_roundtrip() -> None:
    token, expires_at, jti = create_refresh_token('user-456')
    payload = decode_token(token, expected_type='refresh')

    assert payload['sub'] == 'user-456'
    assert payload['type'] == 'refresh'
    assert payload['jti'] == jti
    assert expires_at.timestamp() > payload['iat']
