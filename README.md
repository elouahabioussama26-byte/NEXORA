# NEXORA Management System

Plateforme interne de gestion des utilisateurs et de sécurisation des sessions.

## Architecture

- Frontend : HTML, CSS et JavaScript (connexion unique, Admin, IT et RH).
- Backend : FastAPI.
- MongoDB : collections users, departments et login_history.
- Redis : sessions, TTL, index global et index par utilisateur.

## Installation

Python 3.10+, MongoDB et Redis sont requis.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Configurer les variables d'environnement :

```bash
export MONGODB_URL="mongodb://localhost:27017"
export MONGODB_DATABASE="nexora"
export REDIS_URL="redis://localhost:6379/0"
export SESSION_TTL="1800"
export ADMIN_EMAIL="admin@nexora.local"
export ADMIN_PASSWORD="ChangeThisPassword123!"
```

Le compte Admin initial est créé au démarrage si les deux variables ADMIN sont définies et si le compte n'existe pas. Remplacez le mot de passe d'exemple.

Démarrer depuis la racine :

```bash
uvicorn app.main:app --app-dir backend --reload
```

Ouvrir http://127.0.0.1:8000

## Tests

```bash
PYTHONPATH=backend pytest -q
```

En production, utiliser HTTPS et définir COOKIE_SECURE=true. Le navigateur reçoit un cookie HttpOnly ; seul le hash SHA-256 du token est stocké dans Redis. Les mots de passe sont hachés avec bcrypt.