# =============================================================================
# src/tri_ecg/donnees.py
# Lit la fiche des ECG de PTB-XL (ptbxl_database.csv) et ramène les codes de diagnostic
# aux 5 grandes catégories (NORM, MI, STTC, CD, HYP), puis en tire l'étiquette :
# 0 = normal, 1 = anormal. Les ECG sans catégorie sont écartés : 21 388 gardés sur 21 799.
# Le pli de chaque ECG (strat_fold, 1 à 10) vient de PTB-XL : le découpage se fait par patient.
# Appelé par scripts/generer_images.py.
# =============================================================================
import ast
import os

import pandas as pd


# Ramène les codes d'un ECG à ses grandes catégories (NORM, MI, STTC, CD, HYP)
def trouver_categories(codes, classe_par_code):
    categories = set()
    for code in codes:
        if code in classe_par_code:
            categories.add(classe_par_code[code])
    return categories


# 0 = normal, 1 = anormal, None = sans catégorie (ECG exclu)
def calculer_etiquette(categories):
    if len(categories) == 0:
        return None
    if categories == {"NORM"}:
        return 0
    return 1


# Renvoie les ECG gardés, avec leur étiquette
def charger_ptbxl(dossier):
    tableau = pd.read_csv(os.path.join(dossier, "ptbxl_database.csv"))
    enonces = pd.read_csv(os.path.join(dossier, "scp_statements.csv"), index_col=0)
    enonces = enonces[enonces["diagnostic"] == 1]
    classe_par_code = enonces["diagnostic_class"].to_dict()

    etiquettes = []
    for texte_codes in tableau["scp_codes"]:
        codes = ast.literal_eval(texte_codes)
        categories = trouver_categories(codes, classe_par_code)
        etiquettes.append(calculer_etiquette(categories))
    tableau["etiquette"] = etiquettes

    gardes = tableau[tableau["etiquette"].notna()].copy()
    gardes["etiquette"] = gardes["etiquette"].astype(int)
    return gardes
