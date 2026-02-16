from fastapi import APIRouter, HTTPException, Request
from database import get_db_connection
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

router = APIRouter(prefix="/users", tags=["users"])


# =========================
# SCHEMAS
# =========================

class UtilisateurBase(BaseModel):
    nom: str
    email: str
    telephone: Optional[str] = None
    role_id: Optional[int] = None
    photo: Optional[str] = None
    adresse: Optional[str] = None
    actif: bool = True


class UtilisateurCreate(UtilisateurBase):
    mot_de_passe: str


class UtilisateurUpdate(UtilisateurBase):
    pass


class UtilisateurOut(UtilisateurBase):
    id: int
    date_creation: datetime


class LogSystemeOut(BaseModel):
    id: int
    utilisateur_id: Optional[int]
    action: str
    date_action: datetime
    ip: Optional[str]


# =========================
# LOG SYSTEME
# =========================

async def log_action(conn, utilisateur_id: Optional[int], action: str, ip: Optional[str]):
    await conn.execute(
        """
        INSERT INTO logs_systeme (utilisateur_id, action, ip)
        VALUES ($1, $2, $3)
        """,
        utilisateur_id,
        action,
        ip
    )


# =========================
# UTILISATEURS CRUD
# =========================

@router.get("/", response_model=List[UtilisateurOut])
async def get_all_users():
    async with get_db_connection() as conn:
        try:
            rows = await conn.fetch(
                """
                SELECT
                    id, nom, email, telephone, role_id,
                    photo, adresse, actif, date_creation
                FROM utilisateurs
                ORDER BY date_creation DESC
                """
            )
            return [dict(r) for r in rows]
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=UtilisateurOut)
async def create_user(data: UtilisateurCreate, request: Request):
    async with get_db_connection() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO utilisateurs
                (nom, email, telephone, mot_de_passe, role_id, photo, adresse, actif)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
                RETURNING
                    id, nom, email, telephone, role_id,
                    photo, adresse, actif, date_creation
                """,
                data.nom,
                data.email,
                data.telephone,
                data.mot_de_passe,  
                data.role_id,
                data.photo,
                data.adresse,
                data.actif
            )

            await log_action(
                conn,
                row["id"],
                "Création utilisateur",
                request.client.host if request.client else None
            )

            return dict(row)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@router.put("/{user_id}", response_model=UtilisateurOut)
async def update_user(user_id: int, data: UtilisateurUpdate, request: Request):
    async with get_db_connection() as conn:
        try:
            exists = await conn.fetchval(
                "SELECT 1 FROM utilisateurs WHERE id=$1",
                user_id
            )
            if not exists:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            await conn.execute(
                """
                UPDATE utilisateurs SET
                    nom=$1,
                    email=$2,
                    telephone=$3,
                    role_id=$4,
                    photo=$5,
                    adresse=$6,
                    actif=$7
                WHERE id=$8
                """,
                data.nom,
                data.email,
                data.telephone,
                data.role_id,
                data.photo,
                data.adresse,
                data.actif,
                user_id
            )

            await log_action(
                conn,
                user_id,
                "Modification utilisateur",
                request.client.host if request.client else None
            )

            row = await conn.fetchrow(
                """
                SELECT
                    id, nom, email, telephone, role_id,
                    photo, adresse, actif, date_creation
                FROM utilisateurs
                WHERE id=$1
                """,
                user_id
            )

            return dict(row)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{user_id}")
async def delete_user(user_id: int, request: Request):
    async with get_db_connection() as conn:
        try:
            exists = await conn.fetchval(
                "SELECT 1 FROM utilisateurs WHERE id=$1",
                user_id
            )
            if not exists:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            await conn.execute(
                "DELETE FROM utilisateurs WHERE id=$1",
                user_id
            )

            await log_action(
                conn,
                None,
                f"Suppression utilisateur ID {user_id}",
                request.client.host if request.client else None
            )

            return {"message": "Utilisateur supprimé"}
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@router.put("/{user_id}/toggle")
async def toggle_user(user_id: int, request: Request):
    async with get_db_connection() as conn:
        try:
            row = await conn.fetchrow(
                """
                UPDATE utilisateurs
                SET actif = NOT actif
                WHERE id=$1
                RETURNING actif
                """,
                user_id
            )

            if not row:
                raise HTTPException(status_code=404, detail="Utilisateur introuvable")

            await log_action(
                conn,
                user_id,
                "Activation / Désactivation utilisateur",
                request.client.host if request.client else None
            )

            return {"actif": row["actif"]}
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


# =========================
# LOGS SYSTEME
# =========================

@router.get("/logs", response_model=List[LogSystemeOut])
async def get_logs():
    async with get_db_connection() as conn:
        try:
            rows = await conn.fetch(
                """
                SELECT
                    id, utilisateur_id, action, date_action, ip
                FROM logs_systeme
                ORDER BY date_action DESC
                LIMIT 300
                """
            )
            return [dict(r) for r in rows]
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))