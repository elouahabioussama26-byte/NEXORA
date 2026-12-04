from app.services.session_service import token_hash
from app.services.auth_service import hash_password,verify_password

def test_session_token_is_hashed():
    token="example-session-token"
    assert token_hash(token)!=token
    assert token_hash(token)==token_hash(token)

def test_password_is_hashed_and_verified():
    password="StrongPassword123!"
    hashed=hash_password(password)
    assert hashed!=password
    assert verify_password(password,hashed)
    assert not verify_password("wrong-password",hashed)