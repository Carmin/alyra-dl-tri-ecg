# CardioVigie : tri d'ECG par deep learning

Un cardiologue reçoit des photos et des scans d'électrocardiogrammes (ECG), le tracé de l'activité électrique du cœur imprimé sur papier. L'application les trie : à partir de l'image d'un ECG à 12 dérivations, un réseau de neurones donne un **score d'anomalie entre 0 et 1**, et l'ECG passe "à regarder en priorité" au-dessus d'un seuil.

> **Prototype de formation, pas un dispositif médical.** Le tri ne change que l'ordre de lecture : chaque ECG reste lu par un cardiologue.

Projet final du bloc 5 de la certification RNCP 38616 (Alyra).

**Application en ligne** : sur Google Cloud Run, montrée pendant la soutenance.

## Par où commencer

1. [`notebooks/rendu.ipynb`](notebooks/rendu.ipynb) : tout l'entraînement, de la donnée à la note finale (images, code du modèle et de l'entraînement, comparaison des familles, seuils, vraies images, pli 10, mise en production).
2. La chaîne ci-dessous : chaque étape, son code et sa commande.

## La chaîne, de PTB-XL à l'application

```
PTB-XL (signaux + fiche de chaque ECG)
   │  1. étiquette normal / anormal, pli de chaque ECG          src/tri_ecg/donnees.py
   ▼
ECG-Image-Kit : signal → photo de feuille d'ECG, avec défauts
   │  2. types d'images et leurs proportions                    src/tri_ecg/generation.py, images.py
   │  3. le fichier index : chemin, étiquette, pli               src/tri_ecg/index.py
   │     (étapes 1 à 3 lancées par scripts/generer_images.py)
   ▼
4. entraînement : image → 448 × 576 × 3 nombres de -1 à 1      src/tri_ecg/pretraitement.py
   (Kaggle ; voir notebooks/rendu.ipynb)
   ▼
5. seuils des trois modes, sur la validation (pli 9)            notebooks/rendu.ipynb (chapitre 6) → app/modes.py
   ▼
6. application : API + interface, Docker, Cloud Run              app/, src/tri_ecg/image_recue.py, Dockerfile
   ▼
7. suivi en production : ECG reçus comparés au test             app/suivi.py, scripts/creer_reference_suivi.py
```

Tout le code partagé est dans `src/tri_ecg/` : la génération, l'entraînement et l'application l'importent. Une photo reçue par l'application suit donc exactement la même préparation qu'une image d'entraînement.

## En bref

| | |
| --- | --- |
| Données | PTB-XL (21 799 ECG), transformés en images d'ECG papier avec ECG-Image-Kit : 21 388 images, avec plis, ombres, rotation et écriture à la main |
| Cible | normal / anormal (anormal : au moins une des 4 catégories de diagnostic de PTB-XL autres que "normal") |
| Découpage | par patient, avec les plis de PTB-XL : 1 à 8 entraînement, 9 validation, 10 test |
| Familles comparées | référence naïve, petit CNN entraîné de zéro, MobileNetV2 (gelé, fine-tuning partiel et complet, de zéro), ResNet50 gelé |
| Modèle livré | petit CNN (109 889 poids), images de 448 × 576, entraîné de zéro, puis complété pour les scans en noir et blanc |
| Validation (pli 9) | aire ROC 0,919 ; en mode prudent, 95 % des ECG anormaux attrapés |
| Vraies images (pli 9) | 696 photos et scans de vraies feuilles d'ECG (ECG-Image-Database) : aire ROC 0,883 |
| **Note finale (pli 10)** | images générées : aire ROC **0,911**, mode prudent **94,4 %** des ECG anormaux attrapés ; vraies images (107 ECG, 856 images) : aire ROC **0,872**, mode prudent 91 % |
| Prédiction | sur processeur, environ 40 ms par image sur un PC, environ 360 ms en ligne |

## Organisation du dossier

```
notebooks/rendu.ipynb    l'entraînement raconté : données, modèle, comparaison, seuils, vraies images, note finale
src/tri_ecg/             le code partagé
  donnees.py             lecture de PTB-XL, étiquette normal / anormal
  generation.py          types d'images, proportions, tirage
  images.py              réduction des images
  index.py               le fichier index
  pretraitement.py       des images aux paquets de nombres (creer_dataset), augmentation
  image_recue.py         la même préparation pour une photo reçue
scripts/                 les lanceurs, dans l'ordre de la chaîne
  generer_images.py      étapes 1 à 3
  creer_reference_suivi.py   étape 7 (suivi en production)
  deployer.ps1           mise en ligne
app/                     l'application : API (FastAPI), interface (Streamlit), modèle, modes, liste des ECG, suivi
modeles/                 le modèle livré, modele_cnn_final.keras (1,4 Mo) : pas dans le dépôt
Dockerfile, compose.yaml l'image de l'application, et l'application complète en local
requirements-generation.txt   dépendances de la génération (app/requirements.txt : celles de l'application)
```

Chaque fichier commence par un en-tête qui dit ce qu'il fait et qui l'utilise.

## L'application

### Lancer avec Docker

Il faut le fichier du modèle livré. Depuis ce dossier :

```bash
docker compose up --build
```

Puis ouvrir http://localhost:8501. L'API répond sur http://localhost:8000 (documentation interactive : http://localhost:8000/docs). La liste des ECG analysés est gardée dans un volume Docker.

L'interface a deux onglets : **Tri des ECG** (envoyer une photo, lire la décision, retrouver les ECG analysés) et **Suivi du modèle** (volume, temps de réponse, part des ECG envoyés en priorité et répartition des scores, comparés à ce que donnait le modèle sur les ECG de test ; une alerte signale une dérive possible).

### L'API

| Route | Rôle |
| --- | --- |
| `GET /status` | contrôle de santé, avec la version du modèle |
| `POST /predict` | reçoit une image (`image`) et un mode (`mode` : `prudent`, `equilibre` ou `econome`) ; renvoie le score, le seuil, la décision et la durée |
| `GET /historique` | la liste des ECG analysés (date, score, mode, décision, durée, version du modèle) |
| `GET /historique/{numero}/image` | l'image d'un ECG de la liste |

Un logiciel tiers peut envoyer un ECG directement, sans passer par l'interface :

```bash
curl -X POST -F "image=@ecg.jpg" -F "mode=prudent" http://localhost:8000/predict
```

```json
{"numero": 1, "score": 0.9999, "prioritaire": true, "mode": "prudent", "seuil": 0.154916,
 "version_modele": "petit-cnn-448x576-graine42-noir-et-blanc", "duree_ms": 308.0,
 "avertissement": "Prototype de formation, pas un dispositif médical : ne remplace pas la lecture d'un cardiologue."}
```

### Le modèle et les modes

- **Modèle** : petit CNN entraîné de zéro sur des images de 448 × 576 (109 889 poids), au format `.keras` (architecture, poids et réglages en un seul fichier). Prédiction sur processeur, sans carte graphique.
- **Modes** (`app/modes.py`) : chaque seuil est fixé sur la validation (pli 9) pour attraper une part des ECG anormaux. Le cardiologue choisit le mode (prudent par défaut).

| Mode | Seuil | ECG anormaux attrapés (test, pli 10) | ECG normaux en fausse alerte (test) |
| --- | --- | --- | --- |
| Prudent (par défaut) | 0,155 | 94 % | 51 % |
| Équilibré | 0,295 | 89 % | 27 % |
| Économe | 0,456 | 83 % | 16 % |

### Suivi en production

L'onglet Suivi du modèle relit la liste des ECG analysés : nombre d'ECG, temps de réponse, versions du modèle, part des ECG envoyés en priorité dans chaque mode et répartition des scores. Il les compare à ce que donnait le modèle sur les ECG de test (`app/reference_suivi.json`, écrit par `scripts/creer_reference_suivi.py`). À partir de 20 ECG dans un mode, un écart de plus de 15 points sur la part en priorité déclenche une alerte : signe possible d'une dérive des données.


### Déploiement en ligne

`.\scripts\deployer.ps1 <étiquette>`, depuis ce dossier : construit l'image, l'envoie dans Artifact Registry, puis déploie deux services Cloud Run (l'API, et l'interface avec la même image), avec 0 instance au repos et 1 au plus.

## Limites

- Entraîné sur des images générées. Le modèle range moins bien les vraies images (aire ROC 0,872 contre 0,911 sur le pli 10), et fait beaucoup de fausses alertes sur les photos d'un écran (69 % en mode prudent).
- Normal ou anormal seulement.
- Il donne un score à toute image, même si ce n'est pas un ECG : l'application demande de n'envoyer que des ECG.
- L'API en ligne est publique, et la liste des ECG analysés est gardée pour la démonstration. Un vrai produit protégerait l'API et garderait les données sur un hébergement agréé pour les données de santé.

## Données et licences

- PTB-XL : Wagner et al., PhysioNet, licence CC BY 4.0.
- ECG-Image-Kit : Alphanumerics Lab, licence BSD-3.
- ECG-Image-Database : PhysioNet, licence CC BY-ND 4.0 ; utilisée seulement pour le test, aucune image n'est redistribuée.
