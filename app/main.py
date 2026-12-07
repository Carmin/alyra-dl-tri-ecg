# =============================================================================
# app/main.py
# L'API de tri des ECG (FastAPI) :
#   GET  /status                contrôle de santé, avec la version du modèle
#   POST /predict               reçoit une image et un mode ; renvoie le score, le seuil, la décision et la durée
#   GET  /historique            la liste des ECG analysés
#   GET  /historique/{n}/image  l'image d'un ECG de la liste
# Chaque prédiction est notée dans le journal (durée, version du modèle, mode).
# Appelée par l'interface (app/interface.py), ou par tout logiciel qui envoie une image (voir README.md).
# =============================================================================
import io
import logging
import time
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from PIL import Image

from app import historique
from app.modele import VERSION_MODELE, predire
from app.modes import MODE_PAR_DEFAUT, SEUILS
from app.schemas import LigneHistorique, Prediction, Statut

AVERTISSEMENT = (
    "Prototype de formation, pas un dispositif médical : "
    "ne remplace pas la lecture d'un cardiologue."
)

# Journal des prédictions : le score, le mode, la durée et la version du modèle
logging.basicConfig(level=logging.INFO)
journal = logging.getLogger("tri_ecg")

# La table de la liste des ECG, créée au démarrage si besoin
historique.creer_table()

app = FastAPI(
    title="Tri d'ECG",
    description="Dit si une photo d'ECG est à regarder en priorité. " + AVERTISSEMENT,
    version="0.1",
)


@app.get("/status", response_model=Statut)
def status():
    return Statut(statut="ok", version_modele=VERSION_MODELE)


# Le mode choisit le seuil de tri : prudent (par défaut), équilibré ou économe
@app.post("/predict", response_model=Prediction)
def predict(
    image: UploadFile = File(...),
    mode: Literal["prudent", "equilibre", "econome"] = Form(MODE_PAR_DEFAUT),
):
    debut = time.perf_counter()
    contenu = image.file.read()

    # Refuser ce qui n'est pas une image JPEG ou PNG lisible
    try:
        format_image = Image.open(io.BytesIO(contenu)).format
        Image.open(io.BytesIO(contenu)).verify()
    except Exception:
        raise HTTPException(status_code=400, detail="Le fichier envoyé n'est pas une image lisible.")
    if format_image == "JPEG":
        type_image = "image/jpeg"
    elif format_image == "PNG":
        type_image = "image/png"
    else:
        raise HTTPException(status_code=400, detail="Seules les images JPEG et PNG sont acceptées.")

    score = predire(contenu)
    seuil = SEUILS[mode]
    prioritaire = score >= seuil
    duree_ms = (time.perf_counter() - debut) * 1000

    journal.info(
        "prediction score=%.3f mode=%s prioritaire=%s duree_ms=%.1f version=%s",
        score, mode, prioritaire, duree_ms, VERSION_MODELE,
    )

    # Ajouter l'ECG à la liste et garder son image (pas le nom du fichier)
    numero = historique.ajouter(contenu, type_image, score, prioritaire, mode, seuil, duree_ms, VERSION_MODELE)

    return Prediction(
        numero=numero,
        score=score,
        prioritaire=prioritaire,
        mode=mode,
        seuil=seuil,
        version_modele=VERSION_MODELE,
        duree_ms=duree_ms,
        avertissement=AVERTISSEMENT,
    )


# La liste des ECG analysés, le plus récent en premier
@app.get("/historique", response_model=list[LigneHistorique])
def liste_historique():
    return historique.lister()


# L'image d'un ECG de la liste
@app.get("/historique/{numero}/image")
def image_historique(numero: int):
    trouve = historique.lire_image(numero)
    if trouve is None:
        raise HTTPException(status_code=404, detail="Aucune image pour cet ECG.")

    contenu, type_image = trouve
    return Response(content=contenu, media_type=type_image)
