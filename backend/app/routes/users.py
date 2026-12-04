from fastapi import APIRouter, HTTPException, Request
from pymongo.errors import DuplicateKeyError

from app.middleware.session_auth import current_user
from app.models.user import UserCreate, UserUpdate
from app.services.session_service import revoke_user_sessions
from app.services.user_service import create_user, list_users, update_user


router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("")
async def get_users(request: Request):
    await current_user(request, ["admin"])
    return {"users": await list_users()}


@router.post("")
async def add_user(data: UserCreate, request: Request):
    await current_user(request, ["admin"])

    try:
        user_id = await create_user(data)
    except DuplicateKeyError as exc:
        raise HTTPException(409, "Cette adresse e-mail existe déjà") from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, "Département ou données invalides") from exc

    return {"id": user_id, "message": "Utilisateur créé"}


@router.patch("/{user_id}")
async def edit_user(user_id: str, data: UserUpdate, request: Request):
    admin = await current_user(request, ["admin"])

    if data.statut == "desactive" and str(admin["_id"]) == user_id:
        raise HTTPException(400, "Vous ne pouvez pas désactiver votre propre compte")

    try:
        updated = await update_user(user_id, data)
    except DuplicateKeyError as exc:
        raise HTTPException(409, "Cette adresse e-mail existe déjà") from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, "Identifiant, département ou données invalides") from exc

    if not updated:
        raise HTTPException(404, "Utilisateur introuvable")

    if data.statut == "desactive":
        await revoke_user_sessions(user_id)

    return {"message": "Utilisateur mis à jour"}
