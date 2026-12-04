import os
MONGODB_URL=os.getenv("MONGODB_URL","mongodb://localhost:27017")
MONGODB_DATABASE=os.getenv("MONGODB_DATABASE","nexora")
REDIS_URL=os.getenv("REDIS_URL","redis://localhost:6379/0")
SESSION_TTL=int(os.getenv("SESSION_TTL","1800"))
COOKIE_SECURE=os.getenv("COOKIE_SECURE","false").lower()=="true"
COOKIE_NAME="nexora_session"
FRONTEND_DIR=os.path.abspath(os.path.join(os.path.dirname(__file__),"../../frontend"))
ADMIN_EMAIL=os.getenv("ADMIN_EMAIL","")
ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD","")