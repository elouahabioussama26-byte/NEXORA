import pytest
from bson import ObjectId

from app.services.session_service import create_session, get_session, revoke_session


@pytest.mark.asyncio
async def test_revoked_session_token_cannot_be_reused():
    user = {
        "_id": ObjectId(),
        "nom": "Revocation Test User",
        "email": "revocation-test@nexora.local",
        "role": "it",
        "departement": None,
    }

    token = await create_session(user, "127.0.0.1", "pytest")
    session = await get_session(token)

    assert session is not None
    assert await revoke_session(session["session_ref"])
    assert await get_session(token) is None
    assert not await revoke_session(session["session_ref"])
