from bson import ObjectId
from fastapi import HTTPException, Request

from app.config import COOKIE_NAME
from app.database.mongodb import users
from app.services.session_service import get_session


async def current_user(request: Request, allowed_roles=None):
    token = request.cookies.get(COOKIE_NAME)

    if not token:
        raise HTTPException(status_code=401, detail="Session absente")

    session = await get_session(token)
    if not session:
        raise HTTPException(
            status_code=401,
            detail="Session expirée ou révoquée",
        )

    try:
        user_id = ObjectId(session["user_id"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Session invalide")

    user = await users.find_one(
        {"_id": user_id},
        {"password": 0},
    )

    if not user or user.get("statut") != "actif":
        raise HTTPException(
            status_code=401,
            detail="Compte indisponible",
        )

    if allowed_roles and user.get("role") not in allowed_roles:
        raise HTTPException(status_code=403, detail="Accès interdit")

    return user
