import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from app.config import SESSION_TTL
from app.database.mongodb import departments
from app.database.redis import client as redis_client


ACTIVE_KEY = "sessions:active"
SESSION_DATA_PREFIX = "session:data:"
SESSION_REF_PREFIX = "session:ref:"
USER_SESSIONS_PREFIX = "user:sessions:"
INDEX_TTL = SESSION_TTL * 2

REVOKE_ONE_SCRIPT = """
local token_hash = redis.call('GET', KEYS[1])
if not token_hash then
    return 0
end

local data_key = ARGV[1] .. token_hash
local user_id = redis.call('HGET', data_key, 'user_id')

redis.call('DEL', data_key, KEYS[1])
redis.call('ZREM', KEYS[2], ARGV[3])

if user_id then
    redis.call('ZREM', ARGV[2] .. user_id, ARGV[3])
end

return 1
"""

REVOKE_USER_SCRIPT = """
local refs = redis.call('ZRANGE', KEYS[1], 0, -1)

for _, session_ref in ipairs(refs) do
    local ref_key = ARGV[1] .. session_ref
    local token_hash = redis.call('GET', ref_key)

    if token_hash then
        redis.call('DEL', ARGV[2] .. token_hash, ref_key)
    end

    redis.call('ZREM', KEYS[2], session_ref)
end

redis.call('DEL', KEYS[1])
return #refs
"""


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now():
    return datetime.now(timezone.utc)


def _iso(value):
    return value.isoformat()


async def create_session(user, ip_address="", user_agent=""):
    token = secrets.token_urlsafe(40)
    hashed_token = token_hash(token)
    session_ref = uuid.uuid4().hex

    now = _now()
    expires_at = now + timedelta(seconds=SESSION_TTL)
    department_name = ""

    if user.get("departement"):
        department = await departments.find_one({"_id": user["departement"]})
        if department:
            department_name = department.get("nom", "")

    session_data = {
        "user_id": str(user["_id"]),
        "nom": user.get("nom", ""),
        "email": user.get("email", ""),
        "role": user.get("role", ""),
        "departement": department_name,
        "ip_address": ip_address,
        "user_agent": user_agent,
        "created_at": _iso(now),
        "last_activity": _iso(now),
        "expires_at": _iso(expires_at),
        "session_ref": session_ref,
    }

    data_key = SESSION_DATA_PREFIX + hashed_token
    ref_key = SESSION_REF_PREFIX + session_ref
    user_key = USER_SESSIONS_PREFIX + str(user["_id"])
    timestamp = now.timestamp()

    pipeline = redis_client.pipeline(transaction=True)
    pipeline.hset(data_key, mapping=session_data)
    pipeline.expire(data_key, SESSION_TTL)
    pipeline.set(ref_key, hashed_token, ex=SESSION_TTL)
    pipeline.zadd(user_key, {session_ref: timestamp})
    pipeline.expire(user_key, INDEX_TTL)
    pipeline.zadd(ACTIVE_KEY, {session_ref: timestamp})
    pipeline.expire(ACTIVE_KEY, INDEX_TTL)
    await pipeline.execute()

    return token


async def get_session(token):
    hashed_token = token_hash(token)
    data_key = SESSION_DATA_PREFIX + hashed_token
    session_data = await redis_client.hgetall(data_key)

    if not session_data:
        return None

    session_ref = session_data.get("session_ref")
    if not session_ref:
        return None

    ref_key = SESSION_REF_PREFIX + session_ref
    if await redis_client.get(ref_key) != hashed_token:
        return None

    now = _now()
    expires_at = now + timedelta(seconds=SESSION_TTL)
    timestamp = now.timestamp()
    user_key = USER_SESSIONS_PREFIX + session_data["user_id"]

    pipeline = redis_client.pipeline(transaction=True)
    pipeline.hset(
        data_key,
        mapping={
            "last_activity": _iso(now),
            "expires_at": _iso(expires_at),
        },
    )
    pipeline.expire(data_key, SESSION_TTL)
    pipeline.expire(ref_key, SESSION_TTL)
    pipeline.zadd(user_key, {session_ref: timestamp})
    pipeline.expire(user_key, INDEX_TTL)
    pipeline.zadd(ACTIVE_KEY, {session_ref: timestamp})
    pipeline.expire(ACTIVE_KEY, INDEX_TTL)
    await pipeline.execute()

    session_data["last_activity"] = _iso(now)
    session_data["expires_at"] = _iso(expires_at)
    return session_data


async def list_sessions():
    active_refs = await redis_client.zrange(ACTIVE_KEY, 0, -1)
    result = []

    for session_ref in active_refs:
        ref_key = SESSION_REF_PREFIX + session_ref
        hashed_token = await redis_client.get(ref_key)

        if not hashed_token:
            await redis_client.zrem(ACTIVE_KEY, session_ref)
            continue

        data_key = SESSION_DATA_PREFIX + hashed_token
        session_data = await redis_client.hgetall(data_key)

        if not session_data:
            await redis_client.zrem(ACTIVE_KEY, session_ref)
            continue

        result.append(session_data)

    return result


async def revoke_session(session_ref: str) -> bool:
    result = await redis_client.eval(
        REVOKE_ONE_SCRIPT,
        2,
        SESSION_REF_PREFIX + session_ref,
        ACTIVE_KEY,
        SESSION_DATA_PREFIX,
        USER_SESSIONS_PREFIX,
        session_ref,
    )
    return bool(result)


async def revoke_user_sessions(user_id: str):
    return await redis_client.eval(
        REVOKE_USER_SCRIPT,
        2,
        USER_SESSIONS_PREFIX + user_id,
        ACTIVE_KEY,
        SESSION_REF_PREFIX,
        SESSION_DATA_PREFIX,
    )
