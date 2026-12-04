from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    COOKIE_NAME,
    COOKIE_SECURE,
    FRONTEND_DIR,
    SESSION_TTL,
)
from app.database.mongodb import client as mongo_client
from app.database.mongodb import initialize_mongodb, users
from app.database.redis import client as redis_client
from app.routes import admin, auth, sessions, users as user_routes
from app.services.auth_service import hash_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_mongodb()

    if ADMIN_EMAIL and ADMIN_PASSWORD:
        email = ADMIN_EMAIL.strip().lower()

        if len(ADMIN_PASSWORD.encode("utf-8")) > 72:
            raise ValueError("ADMIN_PASSWORD doit contenir au maximum 72 octets")

        existing_admin = await users.find_one({"email": email})
        if not existing_admin:
            await users.insert_one(
                {
                    "nom": "NEXORA Administrator",
                    "email": email,
                    "password": hash_password(ADMIN_PASSWORD),
                    "role": "admin",
                    "departement": None,
                    "statut": "actif",
                    "dateCreation": datetime.now(timezone.utc),
                    "tentativesEchouees": 0,
                }
            )
    elif not await users.find_one({"role": "admin"}):
        raise RuntimeError(
            "Aucun compte Admin trouvé. Définissez ADMIN_EMAIL et ADMIN_PASSWORD "
            "dans le terminal avant de démarrer NEXORA."
        )

    yield

    await redis_client.aclose()
    mongo_client.close()


app = FastAPI(
    title="NEXORA Management System",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(user_routes.router)
app.include_router(sessions.router)
app.include_router(admin.router)


@app.middleware("http")
async def refresh_session_cookie(request: Request, call_next):
    response = await call_next(request)

    # Login sets a new cookie; logout deliberately clears it.
    excluded_paths = {"/api/auth/login", "/api/auth/logout"}
    token = request.cookies.get(COOKIE_NAME)

    if (
        token
        and request.url.path.startswith("/api/")
        and request.url.path not in excluded_paths
        and response.status_code < 400
    ):
        response.set_cookie(
            key=COOKIE_NAME,
            value=token,
            httponly=True,
            secure=COOKIE_SECURE,
            samesite="lax",
            max_age=SESSION_TTL,
            path="/",
        )

    return response


@app.get("/", include_in_schema=False)
async def home():
    return RedirectResponse("/login.html")


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
