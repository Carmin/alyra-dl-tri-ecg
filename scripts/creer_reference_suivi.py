# =============================================================================
# scripts/creer_reference_suivi.py
# Calcule ce que donne le modèle livré sur les ECG de test (pli 10) et l'écrit dans
# app/reference_suivi.json :
# - la répartition des scores en 10 tranches ;
# - la part d'ECG envoyés en priorité dans chaque mode.
# L'onglet Suivi du modèle (app/suivi.py) compare les ECG reçus à cette référence.
# =============================================================================
import json
import os
import sys

import keras
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from app.modes import SEUILS
from app.suivi import histogramme
from tri_ecg.pretraitement import creer_dataset

dossier_images = sys.argv[1]
chemin_modele = sys.argv[2]

index = pd.read_csv(os.path.join(dossier_images, "index.csv"))
index_test = index[index["pli"] == 10]

modele = keras.models.load_model(chemin_modele)
test = creer_dataset(index_test, dossier_images, False, False, hauteur=448, largeur=576)
scores = modele.predict(test, verbose=0).ravel().tolist()

priorite_attendue = {}
for mode in SEUILS:
    nombre_en_priorite = 0
    for score in scores:
        if score >= SEUILS[mode]:
            nombre_en_priorite = nombre_en_priorite + 1
    priorite_attendue[mode] = round(nombre_en_priorite / len(scores), 3)

reference = {
    "source": "ECG de test (pli 10), " + str(len(scores)) + " images générées",
    "histogramme": histogramme(scores),
    "priorite_attendue": priorite_attendue,
}

with open(os.path.join(os.path.dirname(__file__), "..", "app", "reference_suivi.json"), "w", encoding="utf-8") as fichier:
    json.dump(reference, fichier, ensure_ascii=False, indent=2)

print(reference)
