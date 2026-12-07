# =============================================================================
# src/tri_ecg/images.py
# Réduit une image à 1 024 pixels de large et l'enregistre en JPEG (qualité 90).
# Les images d'ECG-Image-Kit sortent très grandes : réduites, les 21 388 tiennent en 8 Go.
# Appelé par scripts/generer_images.py pour les images générées, et par tri_ecg/image_recue.py
# pour les photos reçues par l'application : le même chemin.
# =============================================================================
import io

from PIL import Image

LARGEUR_STOCKAGE = 1024
QUALITE_JPEG = 90


# Réduit une image à 1 024 pixels de large en gardant ses proportions ; renvoie le JPEG obtenu.
# Sert à la génération des images et, dans l'application, aux photos reçues
def reduire_en_jpeg(image):
    image = image.convert("RGB")
    hauteur = round(LARGEUR_STOCKAGE * image.height / image.width)
    petite = image.resize((LARGEUR_STOCKAGE, hauteur), Image.LANCZOS)

    tampon = io.BytesIO()
    petite.save(tampon, format="JPEG", quality=QUALITE_JPEG)
    return tampon.getvalue()


# Réduit une image et l'enregistre en JPEG
def reduire_image(source, destination):
    image = Image.open(source)
    contenu = reduire_en_jpeg(image)

    with open(destination, "wb") as fichier:
        fichier.write(contenu)
