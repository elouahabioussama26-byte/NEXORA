import asyncio

import pytest
from bson import ObjectId

from app.services.session_service import create_session, get_session, revoke_session


@pytest.mark.asyncio
async def test_twenty_sessions_can_be_active_together():
    user = {
        "_id": ObjectId(),
        "nom": "Concurrent Test User",
        "email": "concurrent-test@nexora.local",
        "role": "it",
        "departement": None,
    }

    tokens = await asyncio.gather(
        *(create_session(user, "127.0.0.1", "pytest") for _ in range(20))
    )

    sessions = await asyncio.gather(*(get_session(token) for token in tokens))

    try:
        assert len(tokens) == 20
        assert all(session is not None for session in sessions)
        assert len({session["session_ref"] for session in sessions}) == 20
    finally:
        await asyncio.gather(
            *(
                revoke_session(session["session_ref"])
                for session in sessions
                if session
            )
        )
