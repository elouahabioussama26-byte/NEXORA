from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.config import FRONTEND_DIR,ADMIN_EMAIL,ADMIN_PASSWORD
from app.database.mongodb import initialize_mongodb,users
from app.database.redis import client as redis_client
from app.services.auth_service import hash_password
from app.routes import auth,users as user_routes,sessions,admin
@asynccontextmanager
async def lifespan(app):
    await initialize_mongodb()
    if ADMIN_EMAIL and ADMIN_PASSWORD and not await users.find_one({"email":ADMIN_EMAIL.lower()}):
        from datetime import datetime,timezone
        await users.insert_one({"nom":"NEXORA Administrator","email":ADMIN_EMAIL.lower(),"password":hash_password(ADMIN_PASSWORD),"role":"admin","departement":None,"statut":"actif","dateCreation":datetime.now(timezone.utc),"tentativesEchouees":0})
    yield
    await redis_client.aclose()
app=FastAPI(title="NEXORA Management System",version="1.0.0",lifespan=lifespan)
app.include_router(auth.router);app.include_router(user_routes.router);app.include_router(sessions.router);app.include_router(admin.router)
@app.get("/",include_in_schema=False)
async def home():return RedirectResponse("/login.html")
app.mount("/",StaticFiles(directory=FRONTEND_DIR,html=True),name="frontend")