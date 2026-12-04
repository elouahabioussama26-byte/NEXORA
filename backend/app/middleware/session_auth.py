from fastapi import Request,HTTPException
from bson import ObjectId
from app.config import COOKIE_NAME
from app.database.mongodb import users
from app.services.session_service import get_session
async def current_user(request:Request,allowed_roles=None):
    token=request.cookies.get(COOKIE_NAME)
    if not token:raise HTTPException(401,"Session absente")
    session=await get_session(token)
    if not session:raise HTTPException(401,"Session expirée ou révoquée")
    user=await users.find_one({"_id":ObjectId(session["user_id"])},{"password":0})
    if not user or user.get("statut")!="actif":raise HTTPException(401,"Compte indisponible")
    if allowed_roles and user.get("role") not in allowed_roles:raise HTTPException(403,"Accès interdit")
    return user