from motor.motor_asyncio import AsyncIOMotorClient

from app.config import MONGODB_DATABASE, MONGODB_URL


client = AsyncIOMotorClient(
    MONGODB_URL,
    serverSelectionTimeoutMS=5000,
)
database = client[MONGODB_DATABASE]

users = database["users"]
departments = database["departments"]
login_history = database["login_history"]


async def initialize_mongodb():
    await client.admin.command("ping")
    await users.create_index("email", unique=True)
    await departments.create_index("nom", unique=True)
    await login_history.create_index("date")
