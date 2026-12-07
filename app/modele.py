# =============================================================================
# app/modele.py
# Charge une seule fois, au démarrage, le modèle livré : le petit CNN (448 × 576, graine 42).
# predire prépare la photo comme à l'entraînement (tri_ecg/image_recue.py) et renvoie le score
# d'anomalie, entre 0 et 1, sur processeur, sans carte graphique.
# Appelé par app/main.py.
# =============================================================================
import os

import keras
from tri_ecg.image_recue import preparer_image_recue

HAUTEUR = 448
LARGEUR = 576

VERSION_MODELE = "petit-cnn-448x576-graine42-noir-et-blanc"

# Le fichier du modèle, dans projet/modeles/, trouvé à partir de ce fichier-ci :
# l'API marche quel que soit le dossier d'où on la lance
DOSSIER_PROJET = os.path.join(os.path.dirname(__file__), "..")
CHEMIN_MODELE = os.path.join(DOSSIER_PROJET, "modeles", "modele_cnn_final.keras")

# Chargé une seule fois, au démarrage de l'API
modele = keras.models.load_model(CHEMIN_MODELE)


# Le score d'anomalie d'une photo d'ECG, entre 0 et 1
def predire(contenu):

    contenu_prep = preparer_image_recue(contenu, HAUTEUR, LARGEUR)

    proba = modele.predict(contenu_prep, verbose=0)

    return float(proba[0, 0])
