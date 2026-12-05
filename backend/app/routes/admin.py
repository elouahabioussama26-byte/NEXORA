from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Request
from pymongo.errors import DuplicateKeyError

from app.database.mongodb import client, departments, login_history, users
from app.database.redis import client as redis_client
from app.middleware.session_auth import current_user
from app.models.department import DepartmentCreate
from app.services.session_service import list_sessions


router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview")
async def overview(request: Request):
    admin_user = await current_user(request, ["admin"])
    admin_id = str(admin_user["_id"])
    active_sessions = await list_sessions()
    other_users_sessions = sum(
        1 for session in active_sessions
        if session.get("user_id") != admin_id
    )

    return {
        "active_sessions": other_users_sessions,
        "users": await users.count_documents({"role": {"$in": ["it", "rh"]}}),
        "departments": await departments.count_documents({}),
        "login_events": await login_history.count_documents({}),
    }


@router.get("/logs")
async def get_logs(request: Request):
    await current_user(request, ["admin"])
    rows = []

    async for item in login_history.find().sort("date", -1).limit(100):
        rows.append(
            {
                "id": str(item["_id"]),
                "email": item.get("email", ""),
                "ip": item.get("ip", ""),
                "succes": item.get("succes", False),
                "raison": item.get("raison", ""),
                "date": item.get("date").isoformat() if item.get("date") else None,
            }
        )

    return {"logs": rows}


@router.delete("/logs/{log_id}")
async def delete_log(log_id: str, request: Request):
    await current_user(request, ["admin"])

    if not ObjectId.is_valid(log_id):
        raise HTTPException(status_code=400, detail="Identifiant de log invalide")

    result = await login_history.delete_one({"_id": ObjectId(log_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Log introuvable")

    return {"message": "Log supprimé", "deleted_count": result.deleted_count}


@router.delete("/logs")
async def delete_all_logs(request: Request):
    await current_user(request, ["admin"])
    result = await login_history.delete_many({})
    return {
        "message": "Historique des connexions supprimé",
        "deleted_count": result.deleted_count,
    }


@router.get("/health")
async def health(request: Request):
    await current_user(request, ["it", "admin"])

    try:
        await client.admin.command("ping")
        mongo_status = "OK"
    except Exception:
        mongo_status = "DOWN"

    try:
        await redis_client.ping()
        redis_status = "OK"
    except Exception:
        redis_status = "DOWN"

    rows = []
    if mongo_status == "OK":
        try:
            async for item in login_history.find().sort("date", -1).limit(10):
                rows.append(
                    {
                        "email": item.get("email", ""),
                        "succes": item.get("succes", False),
                        "date": item.get("date").isoformat() if item.get("date") else None,
                    }
                )
        except Exception:
            rows = []

    return {
        "services": [
            {"name": "FastAPI", "status": "OK"},
            {"name": "MongoDB", "status": mongo_status},
            {"name": "Redis", "status": redis_status},
        ],
        "logs": rows,
    }


@router.get("/departments")
async def get_departments(request: Request):
    await current_user(request, ["admin"])
    rows = []

    async for department in departments.find().sort("nom", 1):
        rows.append(
            {
                "id": str(department["_id"]),
                "nom": department["nom"],
                "description": department.get("description", ""),
                "statut": department.get("statut", "actif"),
            }
        )

    return {"departments": rows}


@router.post("/departments")
async def add_department(data: DepartmentCreate, request: Request):
    await current_user(request, ["admin"])

    try:
        result = await departments.insert_one(
            {
                "nom": data.nom.strip(),
                "description": data.description.strip(),
                "dateCreation": datetime.now(timezone.utc),
                "statut": "actif",
            }
        )
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=409,
            detail="Ce département existe déjà",
        ) from exc

    return {
        "id": str(result.inserted_id),
        "message": "Département créé",
    }
