from fastapi import APIRouter,Request,Response,HTTPException
from app.models.auth import LoginRequest
from app.services.auth_service import authenticate
from app.middleware.session_auth import current_user
from app.services.session_service import get_session,revoke_session
from app.config import COOKIE_NAME,COOKIE_SECURE,SESSION_TTL
router=APIRouter(prefix="/api/auth",tags=["auth"])
@router.post("/login")
async def login(data:LoginRequest,request:Request,response:Response):
    result=await authenticate(data.email.lower(),data.password,request.client.host if request.client else "",request.headers.get("user-agent",""))
    if not result:raise HTTPException(401,"E-mail ou mot de passe incorrect")
    user,token=result;response.set_cookie(COOKIE_NAME,token,httponly=True,secure=COOKIE_SECURE,samesite="lax",max_age=SESSION_TTL,path="/")
    return {"redirect":"/admin/dashboard.html" if user["role"]=="admin" else ("/it/dashboard.html" if user["role"]=="it" else "/rh/dashboard.html")}
@router.post("/logout")
async def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE_NAME)
    if token:
        data=await get_session(token)
        if data:await revoke_session(data["session_ref"])
    response.delete_cookie(COOKIE_NAME,path="/");return {"message":"Déconnexion réussie"}
@router.get("/me")
async def me(request:Request):
    u=await current_user(request);return {"user":{"id":str(u["_id"]),"nom":u.get("nom"),"email":u.get("email"),"role":u.get("role")}}