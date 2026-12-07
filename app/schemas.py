# =============================================================================
# app/schemas.py
# Les réponses de l'API, décrites avec Pydantic : FastAPI les vérifie et les affiche
# dans la documentation interactive (/docs). Utilisé par app/main.py.
# =============================================================================
from pydantic import BaseModel


class Statut(BaseModel):
    statut: str
    version_modele: str


class LigneHistorique(BaseModel):
    numero: int
    date: str
    score: float
    prioritaire: bool
    mode: str
    seuil: float
    duree_ms: float
    version_modele: str


class Prediction(BaseModel):
    numero: int
    score: float
    prioritaire: bool
    mode: str
    seuil: float
    version_modele: str
    duree_ms: float
    avertissement: str
