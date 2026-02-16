"""
========================================
BACKEND CHATBOT - GOSHEN SERVICES
========================================

Ce fichier :
- expose une API REST /chat
- reçoit une question du frontend
- appelle l'API ChatGPT
- renvoie la réponse à l'utilisateur

Technos :
- FastAPI
- OpenAI API
"""

from fastapi import FastAPI, HTTPException, APIRouter
from pydantic import BaseModel
import openai
import os
from dotenv import load_dotenv

router = APIRouter(prefix="/chatbot", tags=["chatbot"])

# ---------------------------------------
# Chargement des variables d'environnement
# ---------------------------------------
load_dotenv()

# Récupération de la clé API OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise RuntimeError("❌ Clé API OpenAI manquante dans le fichier .env")

# Configuration de la librairie OpenAI
openai.api_key = OPENAI_API_KEY

# ---------------------------------------
# Initialisation de l'application FastAPI
# ---------------------------------------
app = FastAPI(
    title="Chatbot Service Client - Goshen",
    description="API pour le chatbot FAQ",
    version="1.0.0"
)

# ---------------------------------------
# Modèle de données (entrée utilisateur)
# ---------------------------------------
class ChatRequest(BaseModel):
    """
    Structure des données reçues depuis le frontend
    """
    question: str


# ---------------------------------------
# Endpoint principal du chatbot
# ---------------------------------------
@app.post("/chat")
async def chat_with_gpt(data: ChatRequest):
    """
    Reçoit une question utilisateur et renvoie une réponse générée par ChatGPT
    """

    # Vérification simple
    if not data.question.strip():
        raise HTTPException(status_code=400, detail="La question est vide")

    try:
        # Appel à l'API ChatGPT
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",  # rapide et économique
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Tu es un assistant service client pour Goshen Services & Consulting. "
                        "Tu réponds de façon professionnelle, claire et concise. "
                        "Tu aides les clients sur les services BTP, Comptabilité et IT."
                    )
                },
                {
                    "role": "user",
                    "content": data.question
                }
            ],
            temperature=0.5,  # réponses stables et professionnelles
            max_tokens=300
        )

        # Extraction du texte de réponse
        answer = response["choices"][0]["message"]["content"]

        return {
            "success": True,
            "answer": answer
        }

    except Exception as e:
        print("Erreur OpenAI :", e)
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la génération de la réponse"
        )