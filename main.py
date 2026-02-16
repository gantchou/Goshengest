from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from modules import auth, dashboard, demandes, devisFactures, projetInterventions, users, chatbot

app = FastAPI(title="Goshen Multiservices API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclusion des routes
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(demandes.router)
app.include_router(devisFactures.router)
app.include_router(projetInterventions.router)
app.include_router(users.router)
app.include_router(chatbot.router)