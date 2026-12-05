import pytest
from bson import ObjectId

from app.services.session_service import (
    create_session,
    get_session,
    revoke_session,
    revoke_user_sessions,
)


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



@pytest.mark.asyncio
async def test_bulk_revocation_only_affects_the_selected_user():
    target_user = {
        "_id": ObjectId(),
        "nom": "Bulk Revocation Target",
        "email": "bulk-target@nexora.local",
        "role": "it",
        "departement": None,
    }
    other_user = {
        "_id": ObjectId(),
        "nom": "Unaffected User",
        "email": "bulk-other@nexora.local",
        "role": "rh",
        "departement": None,
    }

    target_tokens = [
        await create_session(target_user, "127.0.0.1", "pytest")
        for _ in range(2)
    ]
    other_token = await create_session(other_user, "127.0.0.2", "pytest")

    try:
        revoked_count = await revoke_user_sessions(str(target_user["_id"]))

        assert revoked_count == 2
        target_sessions = [await get_session(token) for token in target_tokens]
        assert all(session is None for session in target_sessions)
        assert await get_session(other_token) is not None
    finally:
        for token in target_tokens + [other_token]:
            session = await get_session(token)
            if session:
                await revoke_session(session["session_ref"])
