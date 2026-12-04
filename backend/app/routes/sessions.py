from fastapi import APIRouter,Request,HTTPException
from app.middleware.session_auth import current_user
from app.services.session_service import list_sessions,revoke_session,revoke_user_sessions
router=APIRouter(prefix="/api/sessions",tags=["sessions"])
@router.get("")
async def get_sessions(request:Request):
    await current_user(request,["admin"]);items=await list_sessions();return {"count":len(items),"sessions":items}
@router.delete("/{session_ref}")
async def delete_session(session_ref:str,request:Request):
    await current_user(request,["admin"])
    if not await revoke_session(session_ref):raise HTTPException(404,"Session introuvable ou déjà révoquée")
    return {"message":"Session révoquée"}
@router.delete("/user/{user_id}")
async def delete_user_sessions(user_id:str,request:Request):
    await current_user(request,["admin"]);await revoke_user_sessions(user_id);return {"message":"Sessions révoquées"}