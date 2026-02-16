from fastapi import APIRouter, HTTPException, status
from database import get_db_connection
from pydantic import BaseModel
import uuid

router = APIRouter(prefix="/auth", tags=["auth"])


# =========================
# SCHEMAS
# =========================

class UserCreate(BaseModel):
    nom: str
    email: str
    mot_de_passe: str
    role_id: int


class UserLogin(BaseModel):
    username: str   
    password: str


# =========================
# REGISTER
# =========================
@router.post("/register")
async def register_user(user: UserCreate):
    async with get_db_connection() as conn:
        try:
            await conn.execute(
                """
                INSERT INTO utilisateurs (nom, email, mot_de_passe, role_id)
                VALUES ($1, $2, $3, $4)
                """,
                user.nom,
                user.email,
                user.mot_de_passe,
                user.role_id,
            )
            return {"message": "Utilisateur créé avec succès"}
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))


# =========================
# LOGIN
# =========================
@router.post("/login")
async def login_user(credentials: UserLogin):
    async with get_db_connection() as conn:
        user = await conn.fetchrow(
            """
            SELECT id, nom, email, role_id
            FROM utilisateurs
            WHERE email = $1 AND mot_de_passe = $2 AND actif = true
            """,
            credentials.username,
            credentials.password,
        )

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou mot de passe incorrect",
            )

        # Fake token (à remplacer plus tard par JWT)
        token = str(uuid.uuid4())

        return {
            "token": token,
            "user": {
                "id": user["id"],
                "nom": user["nom"],
                "email": user["email"],
                "role_id": user["role_id"],
            },
        }


# =========================
# LOGOUT
# =========================
@router.get("/logout")
async def logout():
    return {"message": "Déconnexion réussie"}