# =============================================================================
# scripts/deployer.ps1
# Met l'application en ligne sur Google Cloud Run : construit l'image Docker, l'envoie dans Artifact Registry,
# puis déploie deux services, l'API puis l'interface.
# Aucune instance au repos : après une pause, le premier appel réveille le service.
# =============================================================================

param([string]$etiquette = "faux-modele")

# Arrête le script si la dernière commande (docker, gcloud) a échoué
function verifier($etape) {
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Échec :" $etape
        exit 1
    }
}

$projet = "cardiovigie"
$region = "europe-west1"
$image = "$region-docker.pkg.dev/$projet/cardiovigie/tri-ecg-app:$etiquette"

# 1. Construire l'image
docker build -t tri-ecg-app (Join-Path $PSScriptRoot "..")
verifier "construction de l'image"
docker tag tri-ecg-app $image

# 2. L'envoyer dans le dépôt d'images du projet (Artifact Registry)
docker push $image
verifier "envoi de l'image"

# 3. L'API : la commande par défaut de l'image
# Aucune instance quand personne ne s'en sert, une au plus
# 1 Gio de mémoire : TensorFlow et le modèle
gcloud run deploy cardiovigie-api `
    --image $image `
    --project $projet --region $region `
    --port 8000 --memory 1Gi `
    --min-instances 0 --max-instances 1 `
    --allow-unauthenticated
verifier "déploiement de l'API"

# 4. L'adresse de l'API, que l'interface doit connaître
$adresse_api = gcloud run services describe cardiovigie-api --project $projet --region $region --format "value(status.url)"
Write-Host "Adresse de l'API :" $adresse_api

# 5. L'interface : même image, commande Streamlit
# timeout de 3600 s : Streamlit garde une connexion ouverte avec le navigateur
gcloud run deploy cardiovigie-interface `
    --image $image `
    --project $projet --region $region `
    --port 8501 --memory 512Mi `
    --min-instances 0 --max-instances 1 --timeout 3600 `
    --command streamlit `
    --args "run,app/interface.py,--server.port,8501,--server.address,0.0.0.0" `
    --set-env-vars "ADRESSE_API=$adresse_api" `
    --allow-unauthenticated
verifier "déploiement de l'interface"

$adresse_interface = gcloud run services describe cardiovigie-interface --project $projet --region $region --format "value(status.url)"
Write-Host "Application en ligne :" $adresse_interface
