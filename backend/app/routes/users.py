from fastapi import APIRouter,Request,HTTPException
from bson import ObjectId
from app.middleware.session_auth import current_user
from app.models.user import UserCreate,UserUpdate
from app.services.user_service import list_users,create_user,update_user
from app.services.session_service import revoke_user_sessions
router=APIRouter(prefix="/api/users",tags=["users"])
@router.get("")
async def get_users(request:Request):
    await current_user(request,["admin"]);return {"users":await list_users()}
@router.post("")
async def add_user(data:UserCreate,request:Request):
    await current_user(request,["admin"])
    try:return {"id":await create_user(data)}
    except Exception as exc:raise HTTPException(409,"E-mail déjà utilisé ou département invalide") from exc
@router.patch("/{user_id}")
async def edit_user(user_id:str,data:UserUpdate,request:Request):
    await current_user(request,["admin"])
    try:ok=await update_user(user_id,data)
    except Exception as exc:raise HTTPException(400,"Identifiant ou données invalides") from exc
    if not ok:raise HTTPException(404,"Utilisateur introuvable")
    if data.statut=="desactive":await revoke_user_sessions(user_id)
    return {"message":"Utilisateur mis à jour"}