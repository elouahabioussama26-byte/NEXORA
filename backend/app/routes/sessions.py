from bson import ObjectId
from fastapi import APIRouter, HTTPException, Request

from app.middleware.session_auth import current_user
from app.services.session_service import (
    list_sessions,
    revoke_session,
    revoke_user_sessions,
)


router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("")
async def get_sessions(request: Request):
    admin_user = await current_user(request, ["admin"])
    admin_id = str(admin_user["_id"])
    sessions = [
        session
        for session in await list_sessions()
        if session.get("user_id") != admin_id
    ]

    return {
        "count": len(sessions),
        "sessions": sessions,
    }


@router.delete("/{session_ref}")
async def delete_session(session_ref: str, request: Request):
    await current_user(request, ["admin"])

    if not await revoke_session(session_ref):
        raise HTTPException(
            status_code=404,
            detail="Session introuvable ou déjà révoquée",
        )

    return {"message": "Session révoquée"}


@router.delete("/user/{user_id}")
async def delete_user_sessions(user_id: str, request: Request):
    admin_user = await current_user(request, ["admin"])

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Identifiant utilisateur invalide",
        )

    if user_id == str(admin_user["_id"]):
        raise HTTPException(
            status_code=403,
            detail="Vous ne pouvez pas révoquer les sessions de votre propre compte",
        )

    revoked_count = await revoke_user_sessions(user_id)

    return {
        "message": "Sessions de l'utilisateur révoquées",
        "revoked_count": int(revoked_count),
    }
