# =============================================================================
# app/historique.py
# La liste des ECG analysés, rangée dans un petit fichier de base de données SQLite (date, score,
# mode, décision, durée, version du modèle), et les images reçues, rangées dans un dossier
# (un fichier par ECG, nommé par son numéro).
# Prototype de démonstration.
# Utilisé par app/main.py.
# =============================================================================
import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

# Les emplacements : réglables, pour que les tests utilisent les leurs
CHEMIN_BASE = os.environ.get("CHEMIN_HISTORIQUE", "historique.sqlite")
DOSSIER_IMAGES = os.environ.get("DOSSIER_IMAGES_RECUES", "images_recues")


def ouvrir():
    connexion = sqlite3.connect(CHEMIN_BASE)
    connexion.row_factory = sqlite3.Row
    return connexion


# Crée la table et le dossier des images s'ils n'existent pas encore
def creer_table():
    os.makedirs(DOSSIER_IMAGES, exist_ok=True)

    connexion = ouvrir()
    connexion.execute(
        """
        CREATE TABLE IF NOT EXISTS ecg (
            numero INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            score REAL,
            prioritaire INTEGER,
            seuil REAL,
            duree_ms REAL,
            version_modele TEXT,
            type_image TEXT,
            mode TEXT
        )
        """
    )
    connexion.commit()
    connexion.close()


def chemin_image(numero):
    return os.path.join(DOSSIER_IMAGES, str(numero))


# Ajoute un ECG analysé et range son image ; renvoie son numéro
def ajouter(contenu, type_image, score, prioritaire, mode, seuil, duree_ms, version_modele):
    maintenant = datetime.now(ZoneInfo("Europe/Paris"))
    date = maintenant.strftime("%Y-%m-%d %H:%M:%S")

    connexion = ouvrir()
    curseur = connexion.execute(
        "INSERT INTO ecg (date, score, prioritaire, mode, seuil, duree_ms, version_modele, type_image) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (date, score, prioritaire, mode, seuil, duree_ms, version_modele, type_image),
    )
    numero = curseur.lastrowid
    connexion.commit()
    connexion.close()

    with open(chemin_image(numero), "wb") as fichier:
        fichier.write(contenu)

    return numero


# Tous les ECG analysés, le plus récent en premier
def lister():
    connexion = ouvrir()
    resultats = connexion.execute("SELECT * FROM ecg ORDER BY numero DESC").fetchall()
    connexion.close()

    lignes = []
    for resultat in resultats:
        ligne = {
            "numero": resultat["numero"],
            "date": resultat["date"],
            "score": resultat["score"],
            "prioritaire": bool(resultat["prioritaire"]),
            "mode": resultat["mode"],
            "seuil": resultat["seuil"],
            "duree_ms": resultat["duree_ms"],
            "version_modele": resultat["version_modele"],
        }
        lignes.append(ligne)
    return lignes


# L'image d'un ECG et son type ; None si elle n'existe pas
def lire_image(numero):
    connexion = ouvrir()
    resultat = connexion.execute("SELECT type_image FROM ecg WHERE numero = ?", (numero,)).fetchone()
    connexion.close()

    if resultat is None or not os.path.exists(chemin_image(numero)):
        return None

    with open(chemin_image(numero), "rb") as fichier:
        contenu = fichier.read()
    return contenu, resultat["type_image"]
