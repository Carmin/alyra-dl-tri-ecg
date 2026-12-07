# =============================================================================
# app/modes.py
# Les trois modes de tri, choisis par le cardiologue : un ECG dont le score est supérieur ou égal
# au seuil part à regarder en priorité. Seuils exacts mesurés sur le pli 9 avec le modèle livré
# (notebook, chapitre 6) : chacun est le premier seuil qui attrape la part visée des ECG anormaux.
# Utilisé par app/main.py, le notebook et scripts/creer_reference_suivi.py.
# =============================================================================
SEUILS = {
    "prudent": 0.154916,     # 95 % des anormaux attrapés, 49 % de fausses alertes
    "equilibre": 0.295025,   # 90 %, 26 %
    "econome": 0.455626,     # 85 %, 17 %
}

MODE_PAR_DEFAUT = "prudent"
