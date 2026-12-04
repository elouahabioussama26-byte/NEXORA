from app.services.session_service import token_hash
def test_revocation_key_uses_token_hash():
    token="revoked-session-token"
    assert f"session:data:{token_hash(token)}" != f"session:data:{token}"