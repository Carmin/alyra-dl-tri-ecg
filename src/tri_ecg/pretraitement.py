# =============================================================================
# src/tri_ecg/pretraitement.py
# Transforme les images en paquets de nombres pour le réseau. creer_dataset lit le fichier index,
# puis : lecture et réduction à la taille du réseau (448 × 576 pour le modèle livré), cache,
# mélange et augmentation à l'entraînement seulement, nombres à virgule, pixels ramenés de -1 à 1,
# paquets de 32. Chaque image devient un tableau de hauteur × largeur × 3 nombres.
# Appelé par le notebook (notebooks/rendu.ipynb) et l'entraînement sur Kaggle, et par
# scripts/creer_reference_suivi.py ; tri_ecg/image_recue.py en reprend les étapes pour l'application.
# =============================================================================
import tensorflow as tf

# Taille par défaut ; le notebook peut en demander une autre (hauteur, largeur)
TAILLE_ENTREE = 224
GRAINE = 42
TAILLE_PAQUET = 32


# Décode un JPEG et le réduit à la taille du réseau
def decoder_et_reduire(file, hauteur, largeur):
    tab_jpeg = tf.io.decode_jpeg(file, channels=3)
    tab_jpeg_rz = tf.image.resize(tab_jpeg, [hauteur, largeur], antialias=True)

    # Retour à des entiers de 0 à 255 : 4 fois moins de mémoire dans le cache
    image = tf.saturate_cast(tf.round(tab_jpeg_rz), tf.uint8)

    return image


# Lit une image et la réduit
def lire_image(chemin, etiquette, hauteur=TAILLE_ENTREE, largeur=TAILLE_ENTREE):
    file = tf.io.read_file(chemin)
    image = decoder_et_reduire(file, hauteur, largeur)

    return image, etiquette


# Passe des entiers aux nombres à virgule, pour pouvoir calculer sur les pixels
def convertir_en_reels(image, etiquette):
    image = tf.cast(image, tf.float32)

    return image, etiquette


# Chaque pixel devient noir ou blanc.
# La grille rose devient aussi noire que le tracé.
# Le seuil dépend de l'image : les 20 % de pixels les plus sombres deviennent noirs
PART_DE_NOIR = 0.2


def passer_en_noir_et_blanc(image):
    gris = tf.image.rgb_to_grayscale(image)

    # Le seuil
    pixels_tries = tf.sort(tf.reshape(gris, [-1]))
    nombre_de_pixels = tf.cast(tf.size(pixels_tries), tf.float32)
    position = tf.cast(nombre_de_pixels * PART_DE_NOIR, tf.int32)
    seuil = pixels_tries[position]

    # Sous le seuil : noir (0) ; au-dessus : blanc (255)
    noir_et_blanc = tf.where(gris < seuil, 0.0, 255.0)

    # Le réseau attend 3 canaux : on recopie le gris dans les trois
    return tf.image.grayscale_to_rgb(noir_et_blanc)


# Varie la lumière et le contraste, sans déplacer le tracé.
# Une image sur 5 passe ensuite en noir et blanc, comme un scan en noir et blanc
PROBA_NOIR_ET_BLANC = 0.2


def augmenter_image(image, etiquette):
    image = tf.image.random_brightness(image, 25.5)
    image = tf.image.random_contrast(image, 0.9, 1.1)

    # Ramène de 0 à 255 les pixels qui en sont sortis
    image = tf.clip_by_value(image, 0.0, 255.0)

    # Un tirage entre 0 et 1 : sous 0,2, l'image passe en noir et blanc
    tirage = tf.random.uniform([])
    if tirage < PROBA_NOIR_ET_BLANC:
        image = passer_en_noir_et_blanc(image)

    return image, etiquette


# Chaque modèle pré-entraîné attend ses images préparées comme pendant son pré-entraînement

# MobileNetV2 (et les cnn) : pixels de -1 à 1
def normaliser_mobilenet(image, etiquette):
    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)

    return image, etiquette


# ResNet50 : couleurs dans l'ordre bleu-vert-rouge, moins la moyenne d'ImageNet de chaque couleur
def normaliser_resnet(image, etiquette):
    image = tf.keras.applications.resnet50.preprocess_input(image)

    return image, etiquette


# normaliser : la fonction de normalisation du modèle (MobileNetV2 par défaut)
# hauteur, largeur : la taille des images données au réseau ; graine : le hasard du mélange
def creer_dataset(index, dossier_images, melanger, augmenter, normaliser=normaliser_mobilenet, hauteur=TAILLE_ENTREE, largeur=TAILLE_ENTREE, graine=GRAINE):
    # La lecture à la taille demandée : map ne passe que le chemin et l'étiquette
    def lire_a_la_taille(chemin, etiquette):
        return lire_image(chemin, etiquette, hauteur, largeur)

    # 1. Construire la liste des chemins complets
    chemins = []
    for chemin in index["chemin"]:
        chemins.append(dossier_images + "/" + chemin)

    # 2. Construire la liste des étiquettes
    etiquettes = index["etiquette"].tolist()

    # 3. Créer le dataset à partir des deux listes
    dataset = tf.data.Dataset.from_tensor_slices((chemins, etiquettes))

    # 4. Lire et réduire chaque image
    dataset = dataset.map(lire_a_la_taille, num_parallel_calls=tf.data.AUTOTUNE)

    # 5. Garder en mémoire les images réduites
    dataset = dataset.cache()

    # 6. Mélanger, à l'entraînement seulement
    if melanger:
        dataset = dataset.shuffle(len(chemins), seed=graine)

    # 7. Passer aux nombres à virgule, à chaque passage
    dataset = dataset.map(convertir_en_reels, num_parallel_calls=tf.data.AUTOTUNE)

    # 8. Augmenter les images, à l'entraînement seulement
    if augmenter:
        dataset = dataset.map(augmenter_image, num_parallel_calls=tf.data.AUTOTUNE)

    # 9. Normaliser
    dataset = dataset.map(normaliser, num_parallel_calls=tf.data.AUTOTUNE)

    # 10. Regrouper en paquets
    dataset = dataset.batch(TAILLE_PAQUET)

    # 11. Préparer les paquets suivants pendant que le réseau travaille
    dataset = dataset.prefetch(tf.data.AUTOTUNE)

    return dataset
