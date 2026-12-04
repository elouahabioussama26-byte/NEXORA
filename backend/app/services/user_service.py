from bson import ObjectId
from datetime import datetime,timezone
from app.database.mongodb import users,departments
from app.services.auth_service import hash_password
async def list_users():
    result=[]
    async for u in users.find({},{"password":0}).sort("nom",1):
        d=await departments.find_one({"_id":u["departement"]}) if u.get("departement") else None
        result.append({"id":str(u["_id"]),"nom":u.get("nom"),"email":u.get("email"),"role":u.get("role"),"statut":u.get("statut"),"departement_nom":d.get("nom") if d else None})
    return result
async def create_user(data):
    dep=ObjectId(data.departement) if data.departement else None
    doc={"nom":data.nom,"email":data.email.lower(),"password":hash_password(data.password),"role":data.role,"departement":dep,"statut":"actif","dateCreation":datetime.now(timezone.utc),"tentativesEchouees":0}
    result=await users.insert_one(doc);return str(result.inserted_id)
async def update_user(user_id,data):
    changes=data.model_dump(exclude_unset=True)
    if "departement" in changes:changes["departement"]=ObjectId(changes["departement"]) if changes["departement"] else None
    if not changes:return False
    result=await users.update_one({"_id":ObjectId(user_id)},{"$set":changes});return result.matched_count>0