from pydantic import BaseModel
class SessionInfo(BaseModel):
    session_ref:str
    user_id:str
    nom:str
    departement:str|None=None
    ip_address:str|None=None
    user_agent:str|None=None
    created_at:str
    last_activity:str
    expires_at:str