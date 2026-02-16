from fastapi import APIRouter, HTTPException
from database import get_db_connection
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date

router = APIRouter(
    prefix="/projetInterventions",
    tags=["Projets & Interventions"]
)

# =========================
# SCHEMAS PROJETS
# =========================
class ProjetCreate(BaseModel):
    nom: str
    description: Optional[str] = None
    client_id: Optional[int] = None
    technicien_id: Optional[int] = None
    date_debut: Optional[date] = None
    date_fin: Optional[date] = None
    budget: Optional[float] = None

class ProjetOut(BaseModel):
    id: int
    nom: str
    description: Optional[str]
    client_id: Optional[int]
    technicien_id: Optional[int]
    date_debut: Optional[date]
    date_fin: Optional[date]
    statut: str
    budget: Optional[float]
    date_creation: datetime

# =========================
# SCHEMAS INTERVENTIONS
# =========================
class InterventionCreate(BaseModel):
    demande_id: int
    technicien_id: int

class InterventionOut(BaseModel):
    id: int
    demande_id: int
    technicien_id: int
    date_debut: Optional[datetime]
    date_fin: Optional[datetime]
    rapport: Optional[str]
    statut: str


# =====================================================
# ===================== PROJETS ========================
# =====================================================

@router.post("/projets")
async def creer_projet(data: ProjetCreate):
    async with get_db_connection() as conn:
        await conn.execute("""
            INSERT INTO projets
            (nom, description, client_id, technicien_id, date_debut, date_fin, budget)
            VALUES ($1,$2,$3,$4,$5,$6,$7)
        """,
        data.nom, data.description, data.client_id,
        data.technicien_id, data.date_debut,
        data.date_fin, data.budget)
        return {"message": "Projet créé avec succès"}

@router.get("/projets-list", response_model=List[ProjetOut])
async def lister_projets():
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT * FROM projets ORDER BY date_creation DESC"
        )
        return [dict(r) for r in rows]

@router.put("/projets/{id}")
async def modifier_projet(id: int, data: ProjetCreate):
    async with get_db_connection() as conn:
        await conn.execute("""
            UPDATE projets SET
            nom=$1, description=$2, client_id=$3, technicien_id=$4,
            date_debut=$5, date_fin=$6, budget=$7
            WHERE id=$8
        """,
        data.nom, data.description, data.client_id,
        data.technicien_id, data.date_debut,
        data.date_fin, data.budget, id)
        return {"message": "Projet modifié"}

@router.put("/projets/{id}/statut")
async def changer_statut_projet(id: int, statut: str):
    async with get_db_connection() as conn:
        await conn.execute(
            "UPDATE projets SET statut=$1 WHERE id=$2",
            statut, id
        )
        return {"message": "Statut mis à jour"}

@router.delete("/projets/{id}")
async def supprimer_projet(id: int):
    async with get_db_connection() as conn:
        await conn.execute("DELETE FROM projets WHERE id=$1", id)
        return {"message": "Projet supprimé"}


# =====================================================
# ================= INTERVENTIONS =====================
# =====================================================

@router.get("/interventions", response_model=List[InterventionOut])
async def lister_interventions():
    async with get_db_connection() as conn:
        rows = await conn.fetch(
            "SELECT * FROM interventions ORDER BY id DESC"
        )
        return [dict(r) for r in rows]

@router.post("/interventions")
async def creer_intervention(data: InterventionCreate):
    async with get_db_connection() as conn:
        await conn.execute("""
            INSERT INTO interventions (demande_id, technicien_id)
            VALUES ($1,$2)
        """, data.demande_id, data.technicien_id)
        return {"message": "Intervention créée"}

@router.put("/interventions/{id}/start")
async def demarrer_intervention(id: int):
    async with get_db_connection() as conn:
        await conn.execute("""
            UPDATE interventions
            SET statut='en_cours', date_debut=NOW()
            WHERE id=$1
        """, id)
        return {"message": "Intervention démarrée"}

@router.put("/interventions/{id}/close")
async def cloturer_intervention(id: int, rapport: str):
    async with get_db_connection() as conn:
        await conn.execute("""
            UPDATE interventions
            SET statut='terminee', date_fin=NOW(), rapport=$1
            WHERE id=$2
        """, rapport, id)
        return {"message": "Intervention clôturée"}

@router.delete("/interventions/{id}")
async def supprimer_intervention(id: int):
    async with get_db_connection() as conn:
        await conn.execute(
            "DELETE FROM interventions WHERE id=$1", id
        )
        return {"message": "Intervention supprimée"}