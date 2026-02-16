from fastapi import APIRouter, HTTPException
from database import get_db_connection
from pydantic import BaseModel
from typing import List
from datetime import datetime

router = APIRouter(prefix="/devisFactures", tags=["devisFactures"])

# =========================
# SCHEMAS
# =========================
class DevisCreate(BaseModel):
    demande_id: int
    montant: float


class DevisOut(BaseModel):
    id: int
    demande_id: int
    client_nom: str
    service_nom: str
    montant: float
    description: str | None
    statut: str
    date_creation: datetime


class FactureOut(BaseModel):
    id: int
    devis_id: int
    montant_total: float
    statut: str
    date_emission: datetime


# =========================
# CRÉER UN DEVIS
# =========================
@router.post("", response_model=dict)
async def creer_devis(data: DevisCreate):
    async with get_db_connection() as conn:
        await conn.execute(
            """
            INSERT INTO devis (demande_id, montant)
            VALUES ($1, $2)
            """,
            data.demande_id,
            data.montant
        )
        return {"message": "Devis créé avec succès"}


# =========================
# LISTE DES DEVIS
# =========================
@router.get("", response_model=List[DevisOut])
async def liste_devis():
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT 
                dv.id,
                dv.demande_id,
                u.nom AS client_nom,
                s.nom AS service_nom,
                dv.montant,
                d.description,
                dv.statut,
                dv.date_creation
            FROM devis dv
            JOIN demandes d ON d.id = dv.demande_id
            JOIN utilisateurs u ON u.id = d.client_id
            JOIN services s ON s.id = d.service_id
            ORDER BY dv.date_creation DESC
            """
        )
        return [dict(r) for r in rows]


# =========================
# ACCEPTER UN DEVIS → FACTURE
# =========================
@router.put("/{id}/accepter")
async def accepter_devis(id: int):
    async with get_db_connection() as conn:
        devis = await conn.fetchrow(
            "SELECT * FROM devis WHERE id=$1", id
        )

        if not devis:
            raise HTTPException(status_code=404, detail="Devis introuvable")

        # Mise à jour du devis
        await conn.execute(
            """
            UPDATE devis 
            SET statut='accepté', date_validation=NOW()
            WHERE id=$1
            """,
            id
        )

        # Création de la facture
        await conn.execute(
            """
            INSERT INTO factures (devis_id, montant_total)
            VALUES ($1, $2)
            """,
            id,
            devis["montant"]
        )

        return {"message": "Devis accepté et facture générée"}


# =========================
# LISTE DES FACTURES
# =========================
@router.get("/factures", response_model=List[FactureOut])
async def liste_factures():
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            """
            SELECT 
                id,
                devis_id,
                montant_total,
                statut,
                date_emission
            FROM factures
            ORDER BY date_emission DESC
            """
        )
        return [dict(r) for r in rows]