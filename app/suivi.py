# =============================================================================
# app/suivi.py
# Le suivi du modèle en production : des chiffres tirés de la liste des ECG analysés, comparés
# à ce que donnait le modèle sur les ECG de test (app/reference_suivi.json, écrit par
# scripts/creer_reference_suivi.py). En production, on ne connaît pas la vraie réponse : on suit ce qui
# se mesure sans elle (part en priorité, répartition des scores).
# Utilisé par l'interface (onglet « Suivi du modèle ») et par scripts/creer_reference_suivi.py.
# =============================================================================
import json
import os

NOMBRE_DE_TRANCHES = 10

# À partir de combien d'ECG reçus un écart veut dire quelque chose
MINIMUM_POUR_COMPARER = 20

# Écart (en points de pourcentage) entre la part en priorité reçue et celle du test qui déclenche une alerte
ECART_ALERTE = 0.15


# La part des scores dans chaque tranche
def histogramme(scores):
    comptes = []
    for i in range(NOMBRE_DE_TRANCHES):
        comptes.append(0)

    for score in scores:
        tranche = int(score * NOMBRE_DE_TRANCHES)
        # Un score de 1,0 va dans la dernière tranche
        if tranche == NOMBRE_DE_TRANCHES:
            tranche = NOMBRE_DE_TRANCHES - 1
        comptes[tranche] = comptes[tranche] + 1

    parts = []
    for compte in comptes:
        if len(scores) == 0:
            parts.append(0.0)
        else:
            parts.append(round(compte / len(scores), 3))
    return parts


# Pour chaque mode : le nombre d'ECG reçus et la part envoyée en priorité
def par_mode(lignes):
    resultat = {}
    for ligne in lignes:
        mode = ligne["mode"]
        if mode not in resultat:
            resultat[mode] = {"nombre": 0, "en_priorite": 0}
        resultat[mode]["nombre"] = resultat[mode]["nombre"] + 1
        if ligne["prioritaire"]:
            resultat[mode]["en_priorite"] = resultat[mode]["en_priorite"] + 1

    for mode in resultat:
        resultat[mode]["part_en_priorite"] = resultat[mode]["en_priorite"] / resultat[mode]["nombre"]
    return resultat


# Une alerte de dérive possible pour un mode, ou None
def alerte(mode, chiffres, reference):
    if chiffres["nombre"] < MINIMUM_POUR_COMPARER:
        return None
    attendu = reference["priorite_attendue"][mode]
    ecart = chiffres["part_en_priorite"] - attendu
    if abs(ecart) < ECART_ALERTE:
        return None
    return ecart


def lire_reference():
    chemin = os.path.join(os.path.dirname(__file__), "reference_suivi.json")
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)
