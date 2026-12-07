# =============================================================================
# scripts/generer_images.py
# Fabrique les images d'ECG à partir de PTB-XL, puis le fichier index :
# 1. lit PTB-XL et calcule l'étiquette de chaque ECG (tri_ecg/donnees.py) ;
# 2. tire le type d'image de chaque ECG : scan, photo, photo annotée (tri_ecg/generation.py) ;
# 3. fait dessiner chaque ECG par ECG-Image-Kit, puis réduit l'image (tri_ecg/images.py) ;
# 4. écrit le fichier index, une ligne par image (tri_ecg/index.py).
# =============================================================================
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tri_ecg.donnees import charger_ptbxl
from tri_ecg.generation import GENERATEUR, GRAINE, REGLAGES, tirer_reglages
from tri_ecg.images import reduire_image
from tri_ecg.index import chemin_image, ecrire_index

dossier_ptbxl = sys.argv[1]
generateur = os.path.abspath(os.path.join(sys.argv[2], GENERATEUR))
dossier_images = sys.argv[3]
dossier_travail = os.path.join(dossier_images, "travail")

# 1. Les ECG gardés, avec leur étiquette normal (0) / anormal (1) et leur pli
tableau = charger_ptbxl(dossier_ptbxl).sort_values("ecg_id")

# 2. Un type d'image tiré au hasard pour chaque ECG : 20 % de A, 60 % de B, 20 % de C
tableau["reglage"] = tirer_reglages(len(tableau))

# Pour un essai : quelques ECG seulement
if len(sys.argv) > 4:
    tableau = tableau.sample(n=int(sys.argv[4]), random_state=GRAINE).sort_values("ecg_id")

# 3. Une image par ECG
nb_faits = 0
for ligne in tableau.itertuples():
    # Le signal de l'ECG, seul dans un dossier d'entrée
    entree = os.path.abspath(os.path.join(dossier_travail, "entree"))
    sortie = os.path.abspath(os.path.join(dossier_travail, "sortie"))
    shutil.rmtree(dossier_travail, ignore_errors=True)
    os.makedirs(entree)
    for extension in [".dat", ".hea"]:
        shutil.copy(os.path.join(dossier_ptbxl, ligne.filename_hr + extension), entree)

    # ECG-Image-Kit dessine l'ECG sur du papier millimétré, avec les défauts de son type d'image
    commande = [sys.executable, generateur, "-i", entree, "-o", sortie, "-se", str(GRAINE + ligne.ecg_id)]
    commande = commande + REGLAGES[ligne.reglage]
    subprocess.run(commande, check=True, capture_output=True)

    # L'image, réduite à 1 024 pixels de large, rangée dans le dossier de son pli
    chemin = chemin_image(ligne.strat_fold, ligne.ecg_id)
    destination = os.path.join(dossier_images, chemin)
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    for fichier in os.listdir(sortie):
        if fichier.endswith(".png"):
            reduire_image(os.path.join(sortie, fichier), destination)
    nb_faits = nb_faits + 1

    print(nb_faits, "/", len(tableau), ":", chemin, "réglage", ligne.reglage)

shutil.rmtree(dossier_travail, ignore_errors=True)

# 4. Le fichier index : une ligne par image
nb_lignes = ecrire_index(tableau, dossier_images)
print("Fichier index :", nb_lignes, "lignes")
