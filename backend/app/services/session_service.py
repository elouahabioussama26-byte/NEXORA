import hashlib,secrets,uuid
from datetime import datetime,timedelta,timezone
from app.config import SESSION_TTL
from app.database.redis import client as r
from app.database.mongodb import departments

def token_hash(token): return hashlib.sha256(token.encode()).hexdigest()
def iso(v): return v.isoformat()
async def create_session(user,ip,user_agent):
    token=secrets.token_urlsafe(40); hashed=token_hash(token); ref=uuid.uuid4().hex; now=datetime.now(timezone.utc); expires=now+timedelta(seconds=SESSION_TTL)
    dep=None
    if user.get("departement"):
        d=await departments.find_one({"_id":user["departement"]}); dep=d.get("nom") if d else None
    key=f"session:data:{hashed}"; pipe=r.pipeline(transaction=True)
    pipe.hset(key,mapping={"user_id":str(user["_id"]),"nom":user.get("nom",""),"departement":dep or "","ip_address":ip,"user_agent":user_agent,"created_at":iso(now),"last_activity":iso(now),"expires_at":iso(expires),"session_ref":ref})
    pipe.expire(key,SESSION_TTL); pipe.set(f"session:ref:{ref}",hashed,ex=SESSION_TTL); pipe.zadd(f"user:sessions:{user['_id']}",{ref:now.timestamp()}); pipe.zadd("sessions:active",{ref:now.timestamp()}); await pipe.execute(); return token
async def get_session(token):
    key=f"session:data:{token_hash(token)}"; data=await r.hgetall(key)
    if data: await r.hset(key,"last_activity",iso(datetime.now(timezone.utc)))
    return data or None
async def list_sessions():
    result=[]
    for ref in await r.zrange("sessions:active",0,-1):
        hashed=await r.get(f"session:ref:{ref}")
        if not hashed: await r.zrem("sessions:active",ref); continue
        data=await r.hgetall(f"session:data:{hashed}")
        if not data: await r.zrem("sessions:active",ref); continue
        result.append(data)
    return result
async def revoke_session(ref):
    ref_key=f"session:ref:{ref}"; hashed=await r.get(ref_key)
    if not hashed:return False
    data=await r.hgetall(f"session:data:{hashed}"); p=r.pipeline(transaction=True); p.delete(f"session:data:{hashed}",ref_key); p.zrem("sessions:active",ref)
    if data.get("user_id"):p.zrem(f"user:sessions:{data['user_id']}",ref)
    await p.execute(); return True
async def revoke_user_sessions(user_id):
    for ref in await r.zrange(f"user:sessions:{user_id}",0,-1): await revoke_session(ref)