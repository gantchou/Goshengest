from fastapi import APIRouter
from database import get_db_connection

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/stats")
async def get_dashboard_stats():
    """
    Retourne les statistiques du dashboard :
    - Nombre de projets en cours
    - Nombre de demandes en cours
    - Nombre d'interventions en cours
    """
    async with get_db_connection() as conn:
        # Compter les projets en cours
        projets_count = await conn.fetchval(
            "SELECT COUNT(*) FROM projets WHERE statut = 'en_cours'"
        )
        # Compter les demandes en attente
        demandes_count = await conn.fetchval(
            "SELECT COUNT(*) FROM demandes WHERE statut = 'en_attente'"
        )
        # Compter les interventions en cours
        interventions_count = await conn.fetchval(
            "SELECT COUNT(*) FROM interventions WHERE statut = 'en_cours'"
        )

    return {
        "projets_en_cours": projets_count,
        "demandes_en_cours": demandes_count,
        "interventions_en_cours": interventions_count
    }