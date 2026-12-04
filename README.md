# NEXORA Management System

NEXORA est une application interne de gestion des utilisateurs et de sécurisation des sessions.

## Architecture conservée

- Frontend : HTML, CSS et JavaScript.
- Backend : FastAPI.
- MongoDB : collections `users`, `departments` et `login_history`.
- Redis : sessions, expiration TTL, index global et index par utilisateur.
- Rôles : `admin`, `it` et `rh`.

## Prérequis

- Python 3.10 ou supérieur
- MongoDB en fonctionnement
- Redis en fonctionnement

## Installation

Depuis la racine du dépôt :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Dans le même terminal que celui utilisé pour démarrer FastAPI, définissez :

```bash
export MONGODB_URL="mongodb://localhost:27017"
export MONGODB_DATABASE="nexora"
export REDIS_URL="redis://localhost:6379/0"
export SESSION_TTL="1800"
export COOKIE_SECURE="false"
export ADMIN_EMAIL="admin@nexora.local"
export ADMIN_PASSWORD="Choose-A-Strong-Password"
```

Remplacez le mot de passe d'exemple par un mot de passe personnel et robuste. Ne publiez jamais ces valeurs.

Au premier démarrage, le compte Admin est créé si l'adresse n'existe pas déjà. L'adresse interne `.local` est acceptée par le formulaire de connexion. Si aucun Admin n'existe et que les deux variables Admin sont absentes, le démarrage affiche maintenant une erreur explicite.

## Démarrage

```bash
uvicorn app.main:app --app-dir backend --reload
```

Ouvrir http://127.0.0.1:8000 et se connecter avec l'adresse et le mot de passe définis ci-dessus.

## Tests

Redis doit être démarré pour les tests de sessions :

```bash
PYTHONPATH=backend pytest -q
```

Les tests couvrent le hachage du token, 20 sessions simultanément actives et le refus d'un token après révocation.

## Sécurité des sessions

- Le navigateur reçoit un cookie HttpOnly.
- Redis stocke le hash SHA-256 du token, jamais le token en clair.
- Les mots de passe sont hachés avec bcrypt.
- Les sessions expirent après la période d'inactivité définie par `SESSION_TTL`.
- La révocation supprime les données Redis de la session et son index.
- En production, utilisez HTTPS et définissez `COOKIE_SECURE=true`.

## Périmètre des espaces

- Admin : sessions, utilisateurs, départements et historique des connexions.
- IT : état de FastAPI, MongoDB et Redis, ainsi que les derniers événements de connexion.
- RH : vues des postes ouverts et des candidatures. Les schémas MongoDB des postes et des candidatures ne figurent pas dans le modèle de données fourni ; ces vues restent donc vides jusqu'à définition de ces données.
