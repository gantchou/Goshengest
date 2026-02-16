from fastapi import FastAPI, HTTPException, status, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from asyncpg import Pool, create_pool
from dotenv import load_dotenv
import os

# Chargement des variables d'environnement
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL n'est pas défini dans le fichier .env.")

# Initialisation de FastAPI
app = FastAPI()

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # à restreindre en prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------- Modèles Pydantic ----------------------
class AdminLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None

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

# ---------------------- Pool de connexions ----------------------
db_pool: Pool = None

@app.on_event("startup")
async def startup_event():
    """Initialisation du pool de connexions à la base de données."""
    global db_pool
    try:
        db_pool = await create_pool(DATABASE_URL)
        print("Connexion au pool de la base de données établie.")
    except Exception as e:
        print(f"Erreur lors de l'initialisation de la base de données : {e}")
        raise RuntimeError("Impossible d'établir la connexion à la base de données.")

@app.on_event("shutdown")
async def shutdown_event():
    """Fermeture du pool de connexions à la base de données."""
    global db_pool
    if db_pool:
        await db_pool.close()
        print("Connexion au pool de la base de données fermée.")

# Dépendance pour obtenir une connexion à partir du pool
async def get_db_connection():
    if not db_pool:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Connexion à la base de données non initialisée."
        )
    async with db_pool.acquire() as connection:
        yield connection

# ---------------------- Authentification ----------------------
@app.post("/login")
async def login(credentials: AdminLogin, conn=Depends(get_db_connection)):
    try:
        result = await conn.fetchrow(
            "SELECT nom FROM admin WHERE nom = $1 AND mot_de_passe = $2",
            credentials.username,
            credentials.password,
        )
        if result:
            return {"message": "Connexion réussie", "nom": result["nom"]}
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Nom d'utilisateur ou mot de passe incorrect",
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la tentative de connexion : {e}",
        )

@app.get("/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token")
    return {"message": "Déconnexion réussie"}

# ---------------------- Emplacements (services_list) ----------------------
@app.get("/services_list", response_model=List[Emplacement])
async def list_services(conn=Depends(get_db_connection)):
    """Récupérer la liste des emplacements/services."""
    try:
        rows = await conn.fetch("SELECT numero, nom, description, longitude, latitude FROM emplacement ORDER BY numero ASC")
        return [
            {
                "numero": row["numero"],
                "nom": row["nom"],
                "description": row["description"],
                # robustesse si NULL en BDD
                "longitude": float(row["longitude"]) if row["longitude"] is not None else None,
                "latitude": float(row["latitude"]) if row["latitude"] is not None else None,
            }
            for row in rows
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la récupération des services : {e}",
        )

@app.post("/services_add", status_code=status.HTTP_201_CREATED)
async def add_service(emplacement: Emplacement, conn=Depends(get_db_connection)):
    """Ajouter un emplacement (le numéro peut être généré automatiquement via SERIAL/IDENTITY)."""
    try:
        result = await conn.fetchrow(
            """
            INSERT INTO emplacement (nom, description, longitude, latitude)
            VALUES ($1, $2, $3, $4)
            RETURNING numero
            """,
            emplacement.nom,
            emplacement.description,
            emplacement.longitude,
            emplacement.latitude
        )
        if result:
            return {"message": "Service ajouté avec succès", "numero": result["numero"]}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de l'ajout du service.",
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de l'ajout du service : {e}",
        )

@app.put("/services_mod/{service_id}")
async def update_service(service_id: int, emplacement: Emplacement, conn=Depends(get_db_connection)):
    """Modifier un emplacement (update direct SQL pour éviter un mismatch de procédure)."""
    try:
        result = await conn.execute(
            """
            UPDATE emplacement
               SET nom = $1,
                   description = $2,
                   longitude = $3,
                   latitude  = $4
             WHERE numero = $5
            """,
            emplacement.nom,
            emplacement.description,
            emplacement.longitude,
            emplacement.latitude,
            service_id
        )
        # asyncpg renvoie une chaîne du type "UPDATE 1"
        if result and result.startswith("UPDATE") and result.split(" ")[1] == "1":
            return {"message": "Service modifié"}
        else:
            raise HTTPException(status_code=404, detail="Service non trouvé")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur : {e}")

@app.delete("/services_del/{service_id}")
async def delete_service(service_id: int, conn=Depends(get_db_connection)):
    """Supprimer un emplacement."""
    try:
        result = await conn.execute("DELETE FROM emplacement WHERE numero = $1", service_id)
        if result and result.startswith("DELETE") and result.split(" ")[1] == "1":
            return {"message": "Service supprimé"}
        else:
            raise HTTPException(status_code=404, detail="Service non trouvé")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur : {e}")

# ---------------------- Points d'accès ----------------------
@app.get("/access_points_list", response_model=List[AccessPoint])
async def list_access_points(conn=Depends(get_db_connection)):
    """Récupérer la liste des points d'accès."""
    try:
        rows = await conn.fetch(
            """
            SELECT mac_address, nom, ssid, frequence, description, longitude, latitude
              FROM access_points
             ORDER BY mac_address ASC
            """
        )
        # Mapping frequence (db) -> frequence (API)
        return [
            {
                "mac_address": row["mac_address"],
                "nom": row["nom"],
                "ssid": row["ssid"],
                "frequence": float(row["frequence"]) if row["frequence"] is not None else 0.0,
                "description": row["description"],
                "longitude": float(row["longitude"]) if row["longitude"] is not None else None,
                "latitude": float(row["latitude"]) if row["latitude"] is not None else None,
            }
            for row in rows
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la récupération des points d'accès : {e}",
        )

@app.post("/access_points_add", status_code=status.HTTP_201_CREATED)
async def add_access_point(access_point: AccessPoint, conn=Depends(get_db_connection)):
    """Ajouter un point d'accès."""
    try:
        print(f"Ajout d'un point d'accès : {access_point.dict()}")
        result = await conn.fetchrow(
            """
            INSERT INTO access_points (mac_address, nom, ssid, frequence, description, longitude, latitude)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING mac_address
            """,
            access_point.mac_address,
            access_point.nom,
            access_point.ssid,
            access_point.frequence,  # API -> DB frequence
            access_point.description,
            access_point.longitude,
            access_point.latitude,
        )
        if result:
            return {"message": "Point d'accès ajouté avec succès", "mac_address": result["mac_address"]}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de l'ajout du point d'accès.",
            )
    except Exception as e:
        print(f"Erreur : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de l'ajout du point d'accès : {e}",
        )

@app.put("/access_points_mod/{mac_address}")
async def update_access_point(mac_address: str, ap: AccessPoint, conn=Depends(get_db_connection)):
    """Modifier un point d'accès (update direct SQL pour éviter mismatch procédure)."""
    try:
        result = await conn.execute(
            """
            UPDATE access_points
               SET mac_address = $1,
                   nom         = $2,
                   ssid        = $3,
                   frequence   = $4,
                   description = $5,
                   longitude   = $6,
                   latitude    = $7
             WHERE mac_address = $8
            """,
            ap.mac_address,
            ap.nom,
            ap.ssid,
            ap.frequence,   # API -> DB frequence
            ap.description,
            ap.longitude,
            ap.latitude,
            mac_address     # ancienne MAC dans l'URL
        )
        if result and result.startswith("UPDATE") and result.split(" ")[1] == "1":
            return {"message": "Point d'accès modifié"}
        else:
            raise HTTPException(status_code=404, detail="Point d'accès non trouvé")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur : {e}")

@app.delete("/access_points_del/{mac_address}")
async def delete_access_point(mac_address: str, conn=Depends(get_db_connection)):
    """Supprimer un point d'accès."""
    try:
        result = await conn.execute("DELETE FROM access_points WHERE mac_address = $1", mac_address)
        if result and result.startswith("DELETE") and result.split(" ")[1] == "1":
            return {"message": "Point d'accès supprimé"}
        else:
            raise HTTPException(status_code=404, detail="Point d'accès non trouvé")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur : {e}")