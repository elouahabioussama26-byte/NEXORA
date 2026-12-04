from datetime import datetime,timezone,timedelta
import bcrypt
from app.database.mongodb import users
from app.services.audit_service import record_login
from app.services.session_service import create_session

def hash_password(value:str)->str:
    return bcrypt.hashpw(value.encode("utf-8"),bcrypt.gensalt()).decode("utf-8")

def verify_password(value:str,hashed:str)->bool:
    try:return bcrypt.checkpw(value.encode("utf-8"),hashed.encode("utf-8"))
    except (ValueError,TypeError):return False

async def authenticate(email,password,ip,user_agent):
    user=await users.find_one({"email":email.lower()})
    if not user:
        await record_login(email,ip=ip,user_agent=user_agent,reason="identifiants incorrects");return None
    now=datetime.now(timezone.utc);blocked=user.get("compteBloqueJusqua")
    if blocked and blocked.tzinfo is None:blocked=blocked.replace(tzinfo=timezone.utc)
    if user.get("statut")!="actif" or (blocked and blocked>now):
        await record_login(email,user["_id"],ip,user_agent,False,"compte désactivé ou bloqué");return None
    if not verify_password(password,user.get("password","")):
        n=int(user.get("tentativesEchouees",0))+1;changes={"tentativesEchouees":n}
        if n>=5:changes.update({"tentativesEchouees":0,"compteBloqueJusqua":now+timedelta(minutes=10)})
        await users.update_one({"_id":user["_id"]},{"$set":changes});await record_login(email,user["_id"],ip,user_agent,False,"mot de passe incorrect");return None
    await users.update_one({"_id":user["_id"]},{"$set":{"tentativesEchouees":0,"derniereConnexion":now}})
    await record_login(email,user["_id"],ip,user_agent,True,"connexion réussie")
    return user,await create_session(user,ip,user_agent)