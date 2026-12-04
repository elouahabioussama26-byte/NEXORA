from datetime import datetime, timezone

from app.database.mongodb import login_history


async def record_login(
    email: str,
    user_id=None,
    ip: str = "",
    user_agent: str = "",
    success: bool = False,
    reason: str = "",
):
    event = {
        "userId": user_id,
        "email": email,
        "ip": ip,
        "userAgent": user_agent,
        "succes": success,
        "raison": reason,
        "date": datetime.now(timezone.utc),
    }
    await login_history.insert_one(event)
