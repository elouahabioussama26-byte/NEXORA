from datetime import datetime, timedelta, timezone

import bcrypt

from app.database.mongodb import users
from app.services.audit_service import record_login
from app.services.session_service import create_session


def hash_password(value: str) -> str:
    password_bytes = value.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Le mot de passe ne peut pas dépasser 72 octets.")

    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return password_hash.decode("utf-8")


def verify_password(value: str, hashed_value: str) -> bool:
    password_bytes = value.encode("utf-8")

    if len(password_bytes) > 72:
        return False

    try:
        return bcrypt.checkpw(password_bytes, hashed_value.encode("utf-8"))
    except (ValueError, TypeError, AttributeError):
        return False


async def authenticate(email: str, password: str, ip: str, user_agent: str):
    user = await users.find_one({"email": email.lower()})

    if not user:
        await record_login(
            email,
            ip=ip,
            user_agent=user_agent,
            reason="identifiants incorrects",
        )
        return None

    now = datetime.now(timezone.utc)
    blocked_until = user.get("compteBloqueJusqua")

    if blocked_until and blocked_until.tzinfo is None:
        blocked_until = blocked_until.replace(tzinfo=timezone.utc)

    if user.get("statut") != "actif" or (blocked_until and blocked_until > now):
        await record_login(
            email,
            user["_id"],
            ip,
            user_agent,
            False,
            "compte désactivé ou bloqué",
        )
        return None

    if not verify_password(password, user.get("password", "")):
        failed_attempts = int(user.get("tentativesEchouees", 0)) + 1
        changes = {"tentativesEchouees": failed_attempts}

        if failed_attempts >= 5:
            changes["tentativesEchouees"] = 0
            changes["compteBloqueJusqua"] = now + timedelta(minutes=10)

        await users.update_one({"_id": user["_id"]}, {"$set": changes})
        await record_login(
            email,
            user["_id"],
            ip,
            user_agent,
            False,
            "mot de passe incorrect",
        )
        return None

    await users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "tentativesEchouees": 0,
                "compteBloqueJusqua": None,
                "derniereConnexion": now,
            }
        },
    )

    await record_login(
        email,
        user["_id"],
        ip,
        user_agent,
        True,
        "connexion réussie",
    )

    token = await create_session(user, ip, user_agent)
    return user, token
