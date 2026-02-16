from fastapi import APIRouter, HTTPException
from database import get_db_connection
from typing import List
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/demandes", tags=["Demandes"])


# =========================
# SCHEMAS
# =========================
class DemandeOut(BaseModel):
    id: int
    client_id: int
    client_nom: str
    role_nom: str
    service_id: int
    service_nom: str
    description: str | None
    adresse: str | None
    photos: list[str] | None
    statut: str
    date_demande: datetime


class ServiceOut(BaseModel):
    id: int
    nom: str


# =========================
# TOUTES LES DEMANDES
# =========================
@router.get("/all", response_model=List[DemandeOut])
async def get_all_demandes():
    async with get_db_connection() as conn:
        try:
            rows = await conn.fetch(
                """
                SELECT 
                    d.id,
                    d.client_id,
                    u.nom AS client_nom,
                    r.nom AS role_nom,
                    d.service_id,
                    s.nom AS service_nom,
                    d.description,
                    d.adresse,
                    d.photos,
                    d.statut,
                    d.date_demande
                FROM demandes d
                JOIN utilisateurs u ON u.id = d.client_id
                JOIN roles r ON r.id = u.role_id
                JOIN services s ON s.id = d.service_id
                ORDER BY d.date_demande DESC
                """
            )
            return [dict(row) for row in rows]
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


# =========================
# DEMANDES EN ATTENTE
# =========================
@router.get("/en-attente", response_model=List[DemandeOut])
async def get_demandes_en_attente():
    async with get_db_connection() as conn:
        try:
            rows = await conn.fetch(
                """
                SELECT 
                    d.id,
                    d.client_id,
                    u.nom AS client_nom,
                    r.nom AS role_nom,
                    d.service_id,
                    s.nom AS service_nom,
                    d.description,
                    d.adresse,
                    d.photos,
                    d.statut,
                    d.date_demande
                FROM demandes d
                JOIN utilisateurs u ON u.id = d.client_id
                JOIN roles r ON r.id = u.role_id
                JOIN services s ON s.id = d.service_id
                WHERE d.statut = 'en_attente'
                ORDER BY d.date_demande DESC
                """
            )
            return [dict(row) for row in rows]
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


# =========================
# VALIDER UNE DEMANDE
# =========================
@router.put("/{id}/valider")
async def valider_demande(id: int):
    async with get_db_connection() as conn:
        try:
            result = await conn.execute(
                """
                UPDATE demandes
                SET statut = 'validée'
                WHERE id = $1
                """,
                id
            )

            if result == "UPDATE 0":
                raise HTTPException(status_code=404, detail="Demande introuvable")

            return {"message": "Demande validée avec succès"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


# =========================
# LISTE DES SERVICES (NOMS)
# =========================
@router.get("/services", response_model=List[ServiceOut])
async def get_services():
    async with get_db_connection() as conn:
        try:
            rows = await conn.fetch(
                """
                SELECT id, nom
                FROM services
                WHERE actif = TRUE
                ORDER BY nom
                """
            )
            return [dict(row) for row in rows]
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))