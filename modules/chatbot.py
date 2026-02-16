"""
========================================
CHATBOT - GOSHEN SERVICES (SIMULATION)
========================================

MODE SIMULATION :
- Aucune clé API OpenAI
- Aucun appel externe
- Compatible avec main.py
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

# ---------------------------------------
# ROUTER
# ---------------------------------------
router = APIRouter(
    prefix="/chat",
    tags=["Chatbot"]
)

# ---------------------------------------
# MODÈLE DE DONNÉES
# ---------------------------------------
class ChatRequest(BaseModel):
    question: str


# ---------------------------------------
# ENDPOINT CHATBOT (SIMULÉ)
# ---------------------------------------
@router.post("")
async def chat_with_bot(data: ChatRequest):

    if not data.question.strip():
        raise HTTPException(status_code=400, detail="La question est vide")

    # ---------------------------------------
    # RÉPONSE SIMULÉE
    # ---------------------------------------
    simulated_answer = (
        "Bonjour 👋\n\n"
        "Vous êtes en contact avec le **service client de Goshen Multiservices**.\n\n"
        "Nous intervenons dans les domaines suivants :\n"
        "• 🏗️ BTP & Génie civil\n"
        "• 📊 Comptabilité & Gestion\n"
        "• 💻 Solutions informatiques\n\n"
        "👉 Merci de préciser votre besoin afin que nous puissions mieux vous accompagner."
    )

    return {
        "success": True,
        "answer": simulated_answer
    }