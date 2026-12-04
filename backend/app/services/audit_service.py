from datetime import datetime,timezone
from app.database.mongodb import login_history
async def record_login(email,user_id=None,ip="",user_agent="",success=False,reason=""):
    await login_history.insert_one({"userId":user_id,"email":email,"ip":ip,"userAgent":user_agent,"succes":success,"raison":reason,"date":datetime.now(timezone.utc)})