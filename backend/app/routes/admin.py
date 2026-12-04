from fastapi import APIRouter,Request
from datetime import datetime,timezone
from app.middleware.session_auth import current_user
from app.database.mongodb import login_history,client,departments
from app.database.redis import client as redis_client
from app.models.department import DepartmentCreate
router=APIRouter(prefix="/api/admin",tags=["admin"])
@router.get("/logs")
async def get_logs(request:Request):
    await current_user(request,["admin"]);rows=[]
    async for x in login_history.find().sort("date",-1).limit(100):rows.append({"email":x.get("email"),"ip":x.get("ip"),"succes":x.get("succes"),"raison":x.get("raison"),"date":x.get("date").isoformat() if x.get("date") else None})
    return {"logs":rows}
@router.get("/health")
async def health(request:Request):
    await current_user(request,["it","admin"])
    try:await client.admin.command("ping");mongo="OK"
    except Exception:mongo="DOWN"
    try:await redis_client.ping();redis="OK"
    except Exception:redis="DOWN"
    rows=[]
    async for x in login_history.find().sort("date",-1).limit(10):rows.append({"email":x.get("email"),"succes":x.get("succes"),"date":x.get("date").isoformat() if x.get("date") else None})
    return {"services":[{"name":"FastAPI","status":"OK"},{"name":"MongoDB","status":mongo},{"name":"Redis","status":redis}],"logs":rows}
@router.get("/departments")
async def get_departments(request:Request):
    await current_user(request,["admin"]);rows=[]
    async for d in departments.find().sort("nom",1):rows.append({"id":str(d["_id"]),"nom":d["nom"],"description":d.get("description",""),"statut":d.get("statut","actif")})
    return {"departments":rows}
@router.post("/departments")
async def add_department(data:DepartmentCreate,request:Request):
    await current_user(request,["admin"]);r=await departments.insert_one({"nom":data.nom,"description":data.description,"dateCreation":datetime.now(timezone.utc),"statut":"actif"});return {"id":str(r.inserted_id)}