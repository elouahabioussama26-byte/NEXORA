from motor.motor_asyncio import AsyncIOMotorClient
from app.config import MONGODB_URL,MONGODB_DATABASE
client=AsyncIOMotorClient(MONGODB_URL)
db=client[MONGODB_DATABASE]
users=db["users"]
departments=db["departments"]
login_history=db["login_history"]
async def initialize_mongodb():
    await users.create_index("email",unique=True)
    await departments.create_index("nom",unique=True)
    await login_history.create_index("date")