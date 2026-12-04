from fastapi import APIRouter, HTTPException, Request, Response

from app.config import COOKIE_NAME, COOKIE_SECURE, SESSION_TTL
from app.middleware.session_auth import current_user
from app.models.auth import LoginRequest
from app.services.auth_service import authenticate
from app.services.session_service import get_session, revoke_session


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
async def login(data: LoginRequest, request: Request, response: Response):
    client_ip = request.client.host if request.client else ""
    user_agent = request.headers.get("user-agent", "")

    result = await authenticate(
        str(data.email).lower(),
        data.password,
        client_ip,
        user_agent,
    )

    if not result:
        raise HTTPException(
            status_code=401,
            detail="E-mail ou mot de passe incorrect",
        )

    user, token = result

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=SESSION_TTL,
        path="/",
    )

    destinations = {
        "admin": "/admin/dashboard.html",
        "it": "/it/dashboard.html",
        "rh": "/rh/dashboard.html",
    }

    return {"redirect": destinations[user["role"]]}


@router.post("/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE_NAME)

    if token:
        session = await get_session(token)
        if session:
            await revoke_session(session["session_ref"])

    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )

    return {"message": "Déconnexion réussie"}


@router.get("/me")
async def me(request: Request):
    user = await current_user(request)

    return {
        "user": {
            "id": str(user["_id"]),
            "nom": user.get("nom", ""),
            "email": user.get("email", ""),
            "role": user.get("role", ""),
        }
    }
