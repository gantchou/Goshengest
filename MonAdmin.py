from fastapi import FastAPI, HTTPException, status, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from asyncpg import Pool, create_pool
from dotenv import load_dotenv
import os

# =========================
# Chargement des variables d'environnement
# =========================
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL n'est pas défini dans le fichier .env.")

# =========================
# Initialisation de FastAPI
# =========================
app = FastAPI()

# =========================
# Configuration CORS
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# Modèles Pydantic
# =========================
class AdminLogin(BaseModel):
    username: str
    password: str

class Emplacement(BaseModel):
    numero: Optional[int] = None
    nom: str
    description: str
    longitude: Optional[float]
    latitude: Optional[float]

class AccessPoint(BaseModel):
    mac_address: str
    nom: str
    ssid: str
    frequence: float
    description: str
    longitude: Optional[float]
    latitude: Optional[float]

# =========================
# Pool de connexions PostgreSQL
# =========================
db_pool: Pool = None

@app.on_event("startup")
async def startup_event():
    """Initialisation du pool de connexions à la base de données."""
    global db_pool
    try:
        db_pool = await create_pool(DATABASE_URL)
        print("Connexion au pool PostgreSQL établie.")
    except Exception as e:
        print(f"Erreur lors de l'initialisation : {e}")
        raise RuntimeError("Impossible d'établir la connexion à la base de données.")

@app.on_event("shutdown")
async def shutdown_event():
    """Fermeture du pool de connexions."""
    global db_pool
    if db_pool:
        await db_pool.close()
        print("Connexion PostgreSQL fermée.")

# Dépendance pour obtenir une connexion
async def get_db_connection():
    if not db_pool:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Connexion à la base de données non initialisée."
        )
    async with db_pool.acquire() as connection:
        yield connection

# =========================
# AUTHENTIFICATION (Admin)
# =========================
@app.post("/login")
async def login(credentials: AdminLogin, conn=Depends(get_db_connection)):
    """
    Authentifie un administrateur via la procédure stockée sp_login_admin.
    """
    try:
        result = await conn.fetchrow(
            "CALL sp_login_admin($1, $2)",
            credentials.username,
            credentials.password
        )
        if result:
            return {"message": "Connexion réussie", "nom": result["nom"]}
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Nom d'utilisateur ou mot de passe incorrect."
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la connexion : {e}")

@app.get("/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token")
    return {"message": "Déconnexion réussie"}

# =========================
# SERVICES (Emplacements)
# =========================
@app.get("/services_list", response_model=List[Emplacement])
async def list_services(conn=Depends(get_db_connection)):
    """
    Récupère la liste des services via sp_list_services().
    """
    try:
        rows = await conn.fetch("CALL sp_list_services()")
        return [
            {
                "numero": row["numero"],
                "nom": row["nom"],
                "description": row["description"],
                "longitude": float(row["longitude"]) if row["longitude"] else None,
                "latitude": float(row["latitude"]) if row["latitude"] else None,
            }
            for row in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur récupération services : {e}")

@app.post("/services_add", status_code=status.HTTP_201_CREATED)
async def add_service(emplacement: Emplacement, conn=Depends(get_db_connection)):
    """
    Ajoute un service via la procédure sp_add_service().
    """
    try:
        await conn.execute(
            "CALL sp_add_service($1, $2, $3, $4)",
            emplacement.nom,
            emplacement.description,
            emplacement.longitude,
            emplacement.latitude
        )
        return {"message": "Service ajouté avec succès"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur ajout service : {e}")

@app.put("/services_mod/{service_id}")
async def update_service(service_id: int, emplacement: Emplacement, conn=Depends(get_db_connection)):
    """
    Met à jour un service via sp_update_service().
    """
    try:
        await conn.execute(
            "CALL sp_update_service($1, $2, $3, $4, $5)",
            service_id,
            emplacement.nom,
            emplacement.description,
            emplacement.longitude,
            emplacement.latitude
        )
        return {"message": "Service mis à jour"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur modification service : {e}")

@app.delete("/services_del/{service_id}")
async def delete_service(service_id: int, conn=Depends(get_db_connection)):
    """
    Supprime un service via sp_delete_service().
    """
    try:
        await conn.execute("CALL sp_delete_service($1)", service_id)
        return {"message": "Service supprimé"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur suppression service : {e}")

# =========================
# POINTS D'ACCES (Access Points)
# =========================
@app.get("/access_points_list", response_model=List[AccessPoint])
async def list_access_points(conn=Depends(get_db_connection)):
    """
    Récupère la liste des points d'accès via sp_list_access_points().
    """
    try:
        rows = await conn.fetch("CALL sp_list_access_points()")
        return [
            {
                "mac_address": row["mac_address"],
                "nom": row["nom"],
                "ssid": row["ssid"],
                "frequence": float(row["frequence"]) if row["frequence"] else 0.0,
                "description": row["description"],
                "longitude": float(row["longitude"]) if row["longitude"] else None,
                "latitude": float(row["latitude"]) if row["latitude"] else None,
            }
            for row in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur récupération APs : {e}")

@app.post("/access_points_add", status_code=status.HTTP_201_CREATED)
async def add_access_point(ap: AccessPoint, conn=Depends(get_db_connection)):
    """
    Ajoute un point d'accès via la procédure sp_add_access_point().
    """
    try:
        await conn.execute(
            "CALL sp_add_access_point($1, $2, $3, $4, $5, $6, $7)",
            ap.mac_address,
            ap.nom,
            ap.ssid,
            ap.frequence,
            ap.description,
            ap.longitude,
            ap.latitude
        )
        return {"message": "Point d'accès ajouté avec succès"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur ajout point d'accès : {e}")

@app.put("/access_points_mod/{mac_address}")
async def update_access_point(mac_address: str, ap: AccessPoint, conn=Depends(get_db_connection)):
    """
    Met à jour un point d'accès via sp_update_access_point().
    """
    try:
        await conn.execute(
            "CALL sp_update_access_point($1, $2, $3, $4, $5, $6, $7, $8)",
            mac_address,       # ancienne MAC
            ap.mac_address,    # nouvelle MAC
            ap.nom,
            ap.ssid,
            ap.frequence,
            ap.description,
            ap.longitude,
            ap.latitude
        )
        return {"message": "Point d'accès modifié"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur modification point d'accès : {e}")

@app.delete("/access_points_del/{mac_address}")
async def delete_access_point(mac_address: str, conn=Depends(get_db_connection)):
    """
    Supprime un point d'accès via sp_delete_access_point().
    """
    try:
        await conn.execute("CALL sp_delete_access_point($1)", mac_address)
        return {"message": "Point d'accès supprimé"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur suppression point d'accès : {e}")