from app.services.session_service import token_hash
def test_session_token_is_hashed():
    token="example-session-token"
    assert token_hash(token)!=token
    assert token_hash(token)==token_hash(token)