# =============================================================================
# src/tri_ecg/index.py
# Écrit le fichier index, index.csv : une ligne par image, avec chemin, ecg_id, patient_id,
# etiquette, pli et reglage. C'est la forme tabulaire du jeu d'images : elle relie chaque image
# à sa réponse (normal / anormal) et à son pli.
# Écrit par scripts/generer_images.py ; lu par pretraitement.creer_dataset, le notebook
# et les scripts de vérification.
# =============================================================================
import os

NOM_FICHIER = "index.csv"


# Le chemin d'une image, rangée dans le dossier de son pli : pli_09/12345.jpg
def chemin_image(pli, ecg_id):
    nom_pli = "pli_" + str(pli).zfill(2)
    return nom_pli + "/" + str(ecg_id).zfill(5) + ".jpg"


# Écrit le fichier index des ECG dont l'image existe, et renvoie son nombre de lignes.
# ecg_ptbxl : une ligne par ECG de PTB-XL (lue par charger_ptbxl), avec son étiquette
# et le type de son image (ajouté par le script de génération)
def ecrire_index(ecg_ptbxl, dossier_images):
    lignes_gardees = []
    chemins = []
    for position, (pli, ecg_id) in enumerate(zip(ecg_ptbxl["strat_fold"], ecg_ptbxl["ecg_id"])):
        chemin = chemin_image(pli, ecg_id)
        if os.path.exists(os.path.join(dossier_images, chemin)):
            lignes_gardees.append(position)
            chemins.append(chemin)

    index = ecg_ptbxl.iloc[lignes_gardees][["ecg_id", "patient_id", "etiquette", "strat_fold", "reglage"]].copy()
    index.insert(0, "chemin", chemins)
    index = index.rename(columns={"strat_fold": "pli"})
    index.to_csv(os.path.join(dossier_images, NOM_FICHIER), index=False)
    return len(index)
