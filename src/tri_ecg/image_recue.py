# =============================================================================
# src/tri_ecg/image_recue.py
# Prépare une photo reçue par l'application exactement comme une image d'entraînement :
# 1. réduite à 1 024 pixels de large en JPEG, comme à la génération (images.py) ;
# 2. réduite à la taille du réseau, passée en nombres à virgule et normalisée,
#    comme dans creer_dataset (pretraitement.py).
# Appelé par app/modele.py et par le notebook (vraies images).
# =============================================================================
import io

import tensorflow as tf
from PIL import Image, ImageOps

from tri_ecg.images import reduire_en_jpeg
from tri_ecg.pretraitement import convertir_en_reels, decoder_et_reduire, normaliser_mobilenet


def preparer_image_recue(contenu, hauteur, largeur):
    photo = Image.open(io.BytesIO(contenu))

    # Une photo de téléphone peut être enregistrée couchée, avec une consigne de rotation : on l'applique
    # (les images générées n'en ont pas, rien ne change pour elles)
    photo = ImageOps.exif_transpose(photo)

    # 1. Comme à la génération
    jpeg = reduire_en_jpeg(photo)

    # 2. Comme à l'entraînement (l'étiquette ne sert pas ici)
    image = decoder_et_reduire(jpeg, hauteur, largeur)
    image, etiquette = convertir_en_reels(image, None)
    image, etiquette = normaliser_mobilenet(image, None)

    # Un paquet d'une seule image : le réseau attend (paquet, hauteur, largeur, 3)
    paquet = tf.expand_dims(image, 0)

    return paquet
