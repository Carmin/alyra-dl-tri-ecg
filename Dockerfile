# =============================================================================
# Dockerfile
# L'image de l'application : la même image sert à l'API et à l'interface.
# Construite par compose.yaml (en local, le plan B) et par scripts/deployer.ps1 (en ligne).
# =============================================================================
FROM python:3.13-slim

WORKDIR /appli

# Les dépendances d'abord : Docker les garde en cache tant que la liste ne change pas
COPY app/requirements.txt app/requirements.txt
RUN pip install --no-cache-dir -r app/requirements.txt

# Puis le code : l'application, le prétraitement partagé avec l'entraînement, et le modèle livré
COPY app/ app/
COPY src/ src/
COPY modeles/modele_cnn_final.keras modeles/

# Python cherche aussi le paquet tri_ecg dans src/
ENV PYTHONPATH=/appli/src

# L'interface sans les menus de développeur de Streamlit (relancer, enregistrer l'écran…)
ENV STREAMLIT_CLIENT_TOOLBAR_MODE=minimal

# Par défaut, l'image lance l'API ; l'interface change cette commande (voir compose.yaml)
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
