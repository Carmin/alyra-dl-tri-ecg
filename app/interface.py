# =============================================================================
# app/interface.py
# L'interface du cardiologue (Streamlit), en deux onglets :
# - Tri des ECG : le cardiologue envoie une photo d'ECG ; l'interface demande la réponse à l'API
#   et affiche le score, la décision du mode choisi et la liste des ECG analysés ;
# - Suivi du modèle : volume, temps de réponse, part en priorité et répartition des scores,
#   comparés aux ECG de test (app/suivi.py).
# Lancement : streamlit run app/interface.py, ou docker compose up.
# =============================================================================
import os

import pandas as pd
import requests
import streamlit as st

# Streamlit lance ce fichier depuis le dossier app/ : suivi.py s'importe directement
from suivi import alerte, histogramme, lire_reference, par_mode

# L'adresse de l'API : sur le PC par défaut, une autre une fois en ligne
ADRESSE_API = os.environ.get("ADRESSE_API", "http://127.0.0.1:8000")

# L'adresse de l'API vue par le navigateur, pour le lien vers sa documentation :
# la même, sauf dans Docker, où http://api:8000 ne marche qu'entre les conteneurs
ADRESSE_API_NAVIGATEUR = os.environ.get("ADRESSE_API_NAVIGATEUR", ADRESSE_API)

# En ligne, l'API s'endort quand personne ne s'en sert : la réveiller prend jusqu'à une minute
# (TensorFlow et le modèle à charger). L'interface l'attend jusqu'à 90 secondes
ATTENTE_API = 90
MESSAGE_API_INDISPONIBLE = "L'API ne répond pas pour l'instant (elle démarre peut-être) : rechargez la page dans un instant."

ORANGE = "#E8590C"
VERT = "#2B8A3E"

# Les trois modes de tri.
# Les chiffres sont ceux du test (pli 10, 2 158 ECG jamais vus) : la meilleure estimation pour de nouveaux ECG.
# Les seuils, eux, ont été fixés sur la validation (pli 9).
NOMS_DES_MODES = {
    "prudent": "Prudent (par défaut)",
    "equilibre": "Équilibré",
    "econome": "Économe",
}
EXPLICATIONS_DES_MODES = {
    "prudent": "94 % des ECG anormaux signalés ; 51 % des normaux signalés à tort",
    "equilibre": "89 % des ECG anormaux signalés ; 27 % des normaux signalés à tort",
    "econome": "83 % des ECG anormaux signalés ; 16 % des normaux signalés à tort",
}


def nom_du_mode(mode):
    return NOMS_DES_MODES[mode]


# Un bandeau de couleur avec un titre et une ligne d'explication
def bandeau(couleur, titre, texte):
    st.markdown(
        f"""
        <div style="background-color:{couleur}; color:white; padding:1.2rem 1.5rem;
                    border-radius:0.6rem; margin:1rem 0;">
            <div style="font-size:1.6rem; font-weight:700;">{titre}</div>
            <div style="font-size:1rem; margin-top:0.3rem;">{texte}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def en_francais(nombre):
    return f"{nombre:.3f}".replace(".", ",")


# Envoie l'image et le mode à l'API ; renvoie le résultat, ou None après avoir affiché l'erreur
def analyser(fichier, mode):
    envoi = {"image": (fichier.name, fichier.getvalue(), fichier.type)}
    try:
        reponse = requests.post(ADRESSE_API + "/predict", files=envoi, data={"mode": mode}, timeout=ATTENTE_API)
    except requests.exceptions.RequestException:
        st.error(MESSAGE_API_INDISPONIBLE)
        return None

    if reponse.status_code != 200:
        st.error("L'API a refusé le fichier : " + reponse.json().get("detail", "erreur inconnue"))
        return None

    return reponse.json()


# La décision, en couleur
def afficher_decision(resultat):
    if resultat["prioritaire"]:
        bandeau(ORANGE, "À regarder en priorité", "Le score d'anomalie dépasse le seuil de tri.")
    else:
        bandeau(VERT, "Non prioritaire", "Le score d'anomalie reste sous le seuil de tri : l'ECG garde sa place dans la file de lecture.")


# Le rappel des erreurs possibles et les chiffres
def afficher_details(resultat):
    # Rappeler que le modèle peut se tromper, dans les deux sens
    st.info(
        "**Le modèle peut se tromper**, dans les deux sens : signaler un ECG normal (fausse alerte), "
        "ou laisser passer un ECG anormal. « Non prioritaire » ne veut pas dire « normal » : "
        "chaque ECG doit être lu par un cardiologue. Le tri ne change que l'ordre de lecture.\n\n"
        "Les annotations écrites à la main sur le tracé gênent un peu le modèle : "
        "plus d'ECG normaux y sont signalés à tort (en mode prudent, 56 %, contre 47 % sans annotation)."
    )

    colonne1, colonne2, colonne3 = st.columns(3)
    colonne1.metric("Score d'anomalie", en_francais(resultat["score"]))
    colonne2.metric("Seuil de tri", en_francais(resultat["seuil"]))
    colonne3.metric("Temps de réponse", f"{resultat['duree_ms']:.0f} ms")
    st.caption("Mode : " + nom_du_mode(resultat["mode"]) + " · Modèle : " + resultat["version_modele"])


# La fenêtre du résultat : la décision en couleur, la photo, puis les détails
@st.dialog("Résultat de l'analyse", width="large")
def fenetre_resultat(image, legende, resultat):
    afficher_decision(resultat)
    st.image(image, caption=legende, width="stretch")
    afficher_details(resultat)


# Rouvre la fenêtre d'un ECG de la liste, avec son image demandée à l'API
def rouvrir(ligne):
    try:
        reponse = requests.get(ADRESSE_API + "/historique/" + str(ligne["numero"]) + "/image", timeout=ATTENTE_API)
    except requests.exceptions.RequestException:
        st.error(MESSAGE_API_INDISPONIBLE)
        return
    if reponse.status_code != 200:
        st.error("Image introuvable pour l'ECG n° " + str(ligne["numero"]) + ".")
        return

    legende = "ECG n° " + str(ligne["numero"]) + ", analysé le " + date_lisible(ligne["date"])
    fenetre_resultat(reponse.content, legende, ligne)


def date_lisible(date):
    jour = date[8:10] + "/" + date[5:7]
    heure = date[11:16]
    return jour + " " + heure


# Les façons de trier la liste
TRI_DATE = "Date, le plus récent d'abord"
TRI_PRIORITE = "Priorité : les ECG à regarder d'abord, le score le plus élevé en tête"


def cle_date(ligne):
    return ligne["numero"]


def cle_priorite(ligne):
    return (ligne["prioritaire"], ligne["score"])


def trier(lignes, tri):
    if tri == TRI_PRIORITE:
        return sorted(lignes, key=cle_priorite, reverse=True)
    return sorted(lignes, key=cle_date, reverse=True)


# Les largeurs des colonnes du tableau
LARGEURS = [0.5, 1.2, 2.4, 0.8, 1.5, 0.5]


# La liste des ECG analysés, demandée à l'API ; None après avoir affiché le problème
def lire_historique():
    try:
        reponse = requests.get(ADRESSE_API + "/historique", timeout=ATTENTE_API)
    except requests.exceptions.RequestException:
        st.caption(MESSAGE_API_INDISPONIBLE)
        return None

    if reponse.status_code != 200:
        st.caption("Liste indisponible : l'API a répondu par une erreur.")
        return None

    return reponse.json()


# La liste des ECG analysés
def afficher_historique():
    st.divider()
    st.subheader("ECG analysés")

    lignes = lire_historique()
    if lignes is None:
        return
    if len(lignes) == 0:
        st.caption("Aucun ECG analysé pour l'instant.")
        return

    tri = st.selectbox("Trier par", [TRI_DATE, TRI_PRIORITE])
    lignes = trier(lignes, tri)

    with st.container(border=True):
        colonnes = st.columns(LARGEURS)
        colonnes[0].markdown("**N°**")
        colonnes[1].markdown("**Date et heure**")
        colonnes[2].markdown("**Résultat**")
        colonnes[3].markdown("**Score**")
        colonnes[4].markdown("**Mode**")

        for ligne in lignes:
            if ligne["prioritaire"]:
                decision = "🟠 À regarder en priorité"
            else:
                decision = "🟢 Non prioritaire"

            colonnes = st.columns(LARGEURS, vertical_alignment="center")
            colonnes[0].write(str(ligne["numero"]))
            colonnes[1].write(date_lisible(ligne["date"]))
            colonnes[2].write(decision)
            colonnes[3].write(en_francais(ligne["score"]))
            colonnes[4].write(nom_du_mode(ligne["mode"]))

            voir = colonnes[5].button(
                "",
                icon=":material/visibility:",
                key="voir_" + str(ligne["numero"]),
                help="Voir l'ECG et son résultat",
            )
            if voir:
                rouvrir(ligne)


def noms_des_tranches():
    noms = []
    for i in range(10):
        debut = f"{i / 10:.1f}".replace(".", ",")
        fin = f"{(i + 1) / 10:.1f}".replace(".", ",")
        noms.append(debut + " à " + fin)
    return noms


def en_pourcentage(part):
    return f"{part * 100:.0f} %"


# Le suivi du modèle en production : ce qu'il reçoit, comparé à ce qu'il donnait sur les ECG de test
def afficher_suivi():
    st.subheader("Suivi du modèle en production")
    st.caption(
        "Ce que le modèle reçoit, comparé à ce qu'il donnait sur 2 158 ECG de test. "
        "Un écart net est le signe d'une dérive des données : les ECG reçus ne ressemblent plus "
        "à ceux de l'entraînement, et il faudra peut-être réentraîner le modèle."
    )

    lignes = lire_historique()
    if lignes is None:
        return
    if len(lignes) == 0:
        st.caption("Aucun ECG analysé pour l'instant.")
        return

    reference = lire_reference()

    # Les chiffres de service : volume, temps de réponse, versions du modèle
    durees = []
    scores = []
    versions = set()
    for ligne in lignes:
        durees.append(ligne["duree_ms"])
        scores.append(ligne["score"])
        versions.add(ligne["version_modele"])

    colonne1, colonne2, colonne3 = st.columns(3)
    colonne1.metric("ECG analysés", len(lignes))
    colonne2.metric("Temps de réponse moyen", f"{sum(durees) / len(durees):.0f} ms")
    colonne3.metric("Temps de réponse le plus long", f"{max(durees):.0f} ms")
    st.caption("Versions du modèle : " + ", ".join(sorted(versions)))

    # La part envoyée en priorité, mode par mode, à côté de celle du test
    st.markdown("**Part des ECG envoyés en priorité**")
    chiffres_par_mode = par_mode(lignes)
    colonnes = st.columns(3)
    numero_colonne = 0
    for mode in NOMS_DES_MODES:
        colonne = colonnes[numero_colonne]
        numero_colonne = numero_colonne + 1
        attendu = reference["priorite_attendue"][mode]

        if mode not in chiffres_par_mode:
            colonne.metric(nom_du_mode(mode), "—")
            colonne.caption(f"Aucun ECG · test : {en_pourcentage(attendu)}")
            continue

        chiffres = chiffres_par_mode[mode]
        colonne.metric(nom_du_mode(mode), f"{en_pourcentage(chiffres['part_en_priorite'])}")
        colonne.caption(f"{chiffres['nombre']} ECG · test : {en_pourcentage(attendu)}")

        ecart = alerte(mode, chiffres, reference)
        if ecart is not None:
            st.warning(
                f"**Dérive possible en mode {nom_du_mode(mode)}** : {en_pourcentage(chiffres['part_en_priorite'])} des ECG "
                f"partent en priorité, contre {en_pourcentage(attendu)} sur les ECG de test. "
                "Les ECG reçus sont peut-être différents (autre type de photo ou de scanner), "
                "ou les patients plus souvent malades : à vérifier avant de réentraîner."
            )

    st.caption("La part attendue dépend aussi des patients : un service où les ECG anormaux sont plus fréquents en aura davantage.")

    # La répartition des scores, à côté de celle du test
    st.markdown("**Répartition des scores d'anomalie (en % des ECG)**")
    tableau = pd.DataFrame(
        {
            "ECG reçus": [part * 100 for part in histogramme(scores)],
            "ECG de test": [part * 100 for part in reference["histogramme"]],
        },
        index=noms_des_tranches(),
    )
    st.bar_chart(tableau, stack=False, color=[ORANGE, "#868E96"])


st.set_page_config(page_title="CardioVigie", page_icon="🫀", layout="centered")

# En-tête
st.title("🫀 CardioVigie")
st.subheader("Tri des ECG : lesquels regarder en priorité ?")
st.warning(
    "**Prototype de formation, pas un dispositif médical.** "
    "Le résultat aide à trier les ECG ; il ne remplace pas la lecture d'un cardiologue."
)

# Le mode de tri : un réglage du service, dans la barre latérale.
st.sidebar.header("Réglages")
mode = st.sidebar.radio(
    "Mode de tri",
    list(NOMS_DES_MODES.keys()),
    format_func=nom_du_mode,
    captions=list(EXPLICATIONS_DES_MODES.values()),
    help="Plus le mode est prudent, moins d'ECG anormaux passent inaperçus, mais plus d'ECG normaux sont signalés à tort. "
    "Chiffres mesurés sur 2 158 ECG de test, jamais vus pendant l'entraînement.",
)

st.sidebar.markdown("[Documentation de l'API](" + ADRESSE_API_NAVIGATEUR + "/docs)")

onglet_tri, onglet_suivi = st.tabs(["Tri des ECG", "Suivi du modèle"])

with onglet_tri:
    # Envoi de la photo
    fichier = st.file_uploader(
        "Photo ou scan d'un ECG 12 dérivations",
        type=["jpg", "jpeg", "png"],
    )
    st.caption("N'envoyez que des photos ou des scans d'ECG 12 dérivations : le modèle donne un score à toute image, même si ce n'est pas un ECG.")
    st.caption("Mode de tri : **" + nom_du_mode(mode) + "** (réglage dans la barre latérale).")

    if fichier is not None:
        # Streamlit relance toute la page à chaque clic : on n'envoie une image qu'une seule fois,
        # sinon le même ECG serait compté plusieurs fois dans la liste
        if st.session_state.get("fichier_analyse") != fichier.file_id:
            st.session_state["fichier_analyse"] = fichier.file_id
            resultat = analyser(fichier, mode)

            # Nouvel ECG : la fenêtre du résultat s'ouvre toute seule
            if resultat is not None:
                legende = "ECG n° " + str(resultat["numero"])
                fenetre_resultat(fichier.getvalue(), legende, resultat)

    afficher_historique()

with onglet_suivi:
    afficher_suivi()
