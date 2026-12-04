from datetime import datetime, timezone

from bson import ObjectId

from app.database.mongodb import departments, users
from app.services.auth_service import hash_password


async def list_users():
    result = []

    async for user in users.find({}, {"password": 0}).sort("nom", 1):
        department = None
        if user.get("departement"):
            department = await departments.find_one({"_id": user["departement"]})

        result.append(
            {
                "id": str(user["_id"]),
                "nom": user.get("nom", ""),
                "email": user.get("email", ""),
                "role": user.get("role", ""),
                "statut": user.get("statut", "actif"),
                "departement": str(user["departement"]) if user.get("departement") else None,
                "departement_nom": department.get("nom") if department else None,
            }
        )

    return result


async def create_user(data):
    department_id = ObjectId(data.departement) if data.departement else None

    if department_id and not await departments.find_one({"_id": department_id}):
        raise ValueError("Département introuvable")

    now = datetime.now(timezone.utc)
    document = {
        "nom": data.nom.strip(),
        "email": str(data.email).lower(),
        "password": hash_password(data.password),
        "role": data.role,
        "departement": department_id,
        "statut": "actif",
        "dateCreation": now,
        "tentativesEchouees": 0,
    }

    result = await users.insert_one(document)
    return str(result.inserted_id)


async def update_user(user_id, data):
    changes = data.model_dump(exclude_unset=True)

    if "email" in changes and changes["email"]:
        changes["email"] = str(changes["email"]).lower()

    if "departement" in changes:
        value = changes["departement"]
        department_id = ObjectId(value) if value else None
        if department_id and not await departments.find_one({"_id": department_id}):
            raise ValueError("Département introuvable")
        changes["departement"] = department_id

    if not changes:
        return False

    changes["dateModification"] = datetime.now(timezone.utc)
    result = await users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": changes},
    )
    return result.matched_count > 0
