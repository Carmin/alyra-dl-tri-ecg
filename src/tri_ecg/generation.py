# =============================================================================
# src/tri_ecg/generation.py
# Décrit les trois types d'images qu'ECG-Image-Kit fabrique à partir d'un signal de PTB-XL,
# leurs proportions, et tire le type de chaque ECG :
#   A : un scan propre (20 %)
#   B : une photo, avec plis, rotation, bruit et couleur de la grille (60 %)
#   C : une photo annotée à la main (20 %)
# Appelé par scripts/generer_images.py.
# =============================================================================
import random

GRAINE = 42

# Le script d'ECG-Image-Kit qui dessine une feuille d'ECG, à l'intérieur du dossier de l'outil
GENERATEUR = "codes/ecg-image-generator/gen_ecg_images_from_data_batch.py"

# Les options d'ECG-Image-Kit pour chaque type d'image
PHOTO = ["--wrinkles", "--augment", "-rot", "5", "-noise", "50", "-c", "0.01", "--random_grid_color", "--store_config"]
REGLAGES = {
    "A": [],
    "B": PHOTO,
    "C": PHOTO + ["--hw_text", "-n", "3"],
}
PROPORTIONS = {"A": 0.2, "B": 0.6, "C": 0.2}


# Tire un type d'image pour chaque ECG : 20 % de A, 60 % de B, 20 % de C.
# Graine fixe : les ECG rangés dans le même ordre reçoivent toujours le même type.
def tirer_reglages(nb_ecg):
    tirage = random.Random(GRAINE)
    lettres = list(PROPORTIONS.keys())
    poids = list(PROPORTIONS.values())
    reglages = []
    for i in range(nb_ecg):
        reglages.append(tirage.choices(lettres, weights=poids)[0])
    return reglages
