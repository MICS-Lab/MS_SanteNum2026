---
title: |
  Images médicales 3D\
  DICOM et NIfTI
subtitle: "Santé numérique, Mastère Spécialisé · 2026"
author: "Paul Dubois"
date: "Cours et exercices"
---

# 1. Qu'est-ce qu'une image 3D ?

## Un volume est un tableau 3D

![](img/three_planes.png)

::: notes
Un scanner ou une IRM est une pile d'images 2D, et en Python, cela devient un tableau numpy avec
trois axes. Chaque cellule est un voxel (un pixel de volume), avec une intensité.
Celle-ci est l'angiographie cérébrale que nous ouvrons dans les exercices : 350 x 448 x 144 voxels.
Trois façons de la couper, trois noms que les médecins utilisent au quotidien : axial (vu des pieds),
coronal (vu de face), sagittal (vu de côté).
Notez l'aspect : les voxels font 0,47 mm de large mais 0,7 mm d'épaisseur. Ce ne sont pas des cubes, donc
une coupe dessinée avec des pixels carrés est étirée. La taille du voxel fait partie de l'image,
pas un détail.
:::

## Trois choses font une image

- **Le tableau** : les intensités, `shape = (350, 448, 144)`
- **La taille du voxel** : quelle est la taille d'un voxel, en mm (`0.47 x 0.47 x 0.70`)
- **L'orientation** : où se trouve le tableau dans le patient (gauche ou droite, avant ou arrière, tête ou pieds)

::: notes
Toute la leçon porte sur ces trois éléments et sur la manière dont chaque format de fichier les stocke.
Une capture d'écran PNG ne conserve que le tableau (et perd également les intensités, puisqu'il est en 8
bits). C'est pourquoi nous n'échangeons jamais d'images médicales au format JPEG ou PNG.
La question de l'orientation n'est pas académique : opérer du mauvais côté est un événement connu,
documenté, un « never event » en chirurgie. Un logiciel qui retourne une image sans le dire
y contribue.
:::

# 2. DICOM, le standard hospitalier

## DICOM : le patient, puis l'étude, puis la série

![](img/dicom_hierarchy.png)

::: notes
DICOM (Digital Imaging and COmmunications in Medicine) est à la fois un format de fichier et un
protocole réseau. Chaque scanner, chaque PACS (archives d'images hospitalières), chaque
la station d'observation le parle. Il date des années 1980 et 1990 et reste encore le seul
format qui sort d'un scanner.
La hiérarchie : un patient a des études (un examen, une visite), chaque étude a des séries
(une acquisition : avec et sans contraste, deux séquences IRM différentes), chacune
la série a des instances. Pour la tomodensitométrie et la plupart des IRM, une instance correspond à un fichier et un fichier correspond à
une coupe.
Chaque niveau possède un identifiant unique (UID), une longue chaîne de chiffres avec des points. Ceux
Les UID permettent au PACS de relier les fichiers entre eux, et non les noms de fichiers.
:::

## Dans un fichier DICOM

```default
Modality              'CT'
PatientName           ''
PatientID             'LIDC-IDRI-0001'
SliceThickness        '2.500000'
ImagePositionPatient  [-166, -172, -208]
PixelSpacing          [0.703, 0.703]
RescaleIntercept      '-1024'
PixelData             524288 values
```

Un en-tête de balises (89 dans ce fichier), puis les pixels d'**une** coupe.

::: notes
Quelques balises du CT que nous utilisons dans le notebook. Chaque balise possède un numéro, (groupe, élément),
par exemple (0010,0010) pour PatientName, un mot clé, un type (la chaîne de code VR : CS,
Nom de la personne PN, chaîne décimale DS...) et une valeur ; pydicom imprime les quatre, la diapositive
conserve le mot clé et la valeur (positions arrondies au mm).
Choses à signaler. PatientName est vide : ce CT est issu d'une recherche publique
archives et a été anonymisé. Dans un dossier d'hôpital, cette ligne porte le vrai nom,
tout comme la date de naissance, le médecin référent, parfois l'établissement.
ImagePositionPatient est la position de cette coupe en mm : c'est l'orientation
informations. PixelSpacing est la taille du voxel dans le plan, SliceThickness la troisième.
RescaleIntercept : les entiers stockés ne sont pas encore des unités Hounsfield, vous devez postuler
pente et interception.
:::

## Les fichiers DICOM ne sont pas en ordre

![](img/slice_order.png)

::: notes
Les 133 fichiers de ce CT s'appellent 00000001.dcm à 00000133.dcm, et le nom du fichier
ne dit rien sur l'endroit où se trouve la coupe : triez-les par nom et le volume est un
jeu de cartes mélangé.
Le seul ordre fiable est ImagePositionPatient (ou, de manière moins fiable, InstanceNumber).
Chaque outil de conversion trie les coupes par position ; si vous empilez les coupes DICOM par
main, tu dois le faire aussi. C'est l'exercice 2 du cahier.
:::

## Désidentification

Un en-tête DICOM peut contenir : nom, date de naissance, sexe, identifiant du patient, numéro d'accession, dates, médecin référent, institution, parfois du texte gravé dans les pixels.

- Avant toute utilisation en recherche, ces balises sont supprimées ou remplacées (DICOM PS3.15 définit des profils pour cela)
- `PatientIdentityRemoved = 'YES'` et `DeidentificationMethod` disent que c'est fait
- Les UID sont également remplacés : ils peuvent être retracés jusqu'à l'hôpital

::: notes
Le RGPD s'applique : un fichier DICOM provenant d'un hôpital est une donnée de santé personnelle. Supprimer le nom
n'est pas suffisant. Les dates combinées à un âge et à une maladie rare permettent d’identifier quelqu’un ;
le numéro d'accession renvoie au système d'information de l'hôpital.
Les fichiers LIDC ont fait l'objet d'un processus de désidentification, et ils le disent dans
l'en-tête. Dans le notebook, les étudiants listent les champs d'identification et vérifient ce qui
y reste.
Mentionnez également le texte gravé : les échographies et certaines captures d'écran portent le nom écrit dans
les pixels eux-mêmes, qu'aucune modification de balise ne supprime.
:::

# 3. NIfTI, le format de recherche

## Un fichier au lieu d'un dossier

![](img/dicom_vs_nifti.png)

::: notes
NIfTI (Neuroimaging Informatics Technology Initiative, 2004) a été conçu par le
communauté de neuroimagerie pour l'analyse, pas pour l'hôpital. Un fichier, `.nii` ou
compressé `.nii.gz`, avec un en-tête de 348 octets suivi de l'ensemble du tableau.
Ce que l'en-tête conserve : la forme, le type de données, la taille du voxel et l'affine
(diapositive suivante). Ce que cela laisse tomber : presque tout le reste, y compris l’identité du patient.
C'est pratique pour la recherche et le partage, et c'est pourquoi des ensembles de données comme celui-ci
que nous utilisons (OpenNeuro, le Medical Segmentation Decathlon, BraTS) sont distribués dans NIfTI.
dcm2niix (de Chris Rorden, qui a également écrit NiiVue) est le convertisseur standard : il lit
un dossier DICOM, trie les coupes et écrit un NIfTI par série, avec un JSON
side-car contenant les paramètres d’acquisition utiles.
:::

## DICOM ou NIfTI ?

| | DICOM | NIfTI |
|---|---|---|
| Utilisé par | scanners, PACS, l'hôpital | recherche, analyse, IA |
| Fichiers | un par coupe (centaines) | un par volume |
| En-tête | des dizaines à des centaines de tags, identité incluse | taille et orientation du voxel uniquement |
| Python | `pydicom` | `nibabel` |
| Visionneuses | n'importe quelle station hospitalière, 3D Slicer | NiiVue, coupeur 3D, ITK-SNAP, FSLeyes |

::: notes
Vous recevez DICOM de l'hôpital, vous le convertissez en NIfTI pour travailler.
Le pipeline habituel d'un projet d'imagerie : exporter DICOM depuis le PACS, le désidentifier,
convertir en NIfTI avec dcm2niix, puis faire tout le reste (segmentation, mesures,
deep learning) sur les fichiers NIfTI.
D'autres formats existent (NRRD dans 3D Slicer, MHD dans ITK, MGZ dans FreeSurfer), et NiiVue et
Slicer en a lu la plupart. L'idée est toujours la même : un tableau, une taille de voxel, un
orientation.
:::

## L'affine : des voxels aux millimètres

![](img/affine.png)

::: notes
L'affine est une matrice 4 x 4 qui transforme un indice de voxel (i, j, k) en une position
(x, y, z) en millimètres dans le scanner, le système de coordonnées du patient.
Ici c'est presque en diagonale : la diagonale est la taille du voxel, la dernière colonne la
position du premier voxel. Lorsque la tête est inclinée dans le scanner, le bloc 3 x 3
effectue également une rotation.
nibabel le donne comme `img.affine` et `nibabel.affines.apply_affine(affine, ijk)`
l'applique. Le dernier exercice du cahier l'utilise pour localiser l'anévrisme en mm.
Convention : nibabel fonctionne en RAS+ (x vers la Droite, y vers l'Antérieur, z
vers le Supérieur). DICOM utilise LPS+, donc un convertisseur inverse deux signes. C'est un
source classique de bugs gauche/droite.
:::

# 4. Intensités

## Fenêtrage

![](img/windowing.png)

::: notes
Les intensités CT sont des unités Hounsfield : air -1 000, graisse environ -100, eau 0, tissus mous.
20 à 80, os 400 et plus. Ils s'étendent sur 3 000 valeurs ; un écran affiche 256 gris.
Une fenêtre choisit quelle plage de HU est mappée en noir...blanc : tout ce qui se trouve en dessous du
la fenêtre est noire, tout ce qui est au-dessus est blanc. Il s'écrit comme un niveau (le centre)
et une largeur.
La même coupe, quatre fenêtres : la fenêtre pulmonaire montre le parenchyme, les tissus mous
fenêtre sur le cœur et les vaisseaux, l'os sur la colonne vertébrale et les côtes. Le « pas de fenêtre »
la version est inutile, principalement à cause du remplissage -2048 autour du champ circulaire
de vue.
L'IRM n'a pas une telle unité : ses intensités sont relatives et la fenêtre est choisie par
en regardant l'histogramme. C'est ce que nous faisons dans le notebook sur l'angiographie.
:::

## De la 3D à la 2D : la projection à intensité maximale

![](img/mip.png)

::: notes
Lors d'une angiographie à temps de vol (TOF-MRA), le sang qui coule est brillant et tout
le reste est gris. Sur une coupe, vous voyez quelques points ; les vaisseaux traversent les coupes.
Une projection d'intensité maximale (MIP) maintient, le long de chaque rayon traversant le volume, le
voxel le plus brillant. Dans numpy c'est une ligne : `vol.max(axis=1)` projets vers le
devant, `vol.max(axis=0)` vers le côté.
Le résultat est l’image que les radiologues utilisent pour lire une angiographie : le cercle de Willis
apparaît et un anévrisme est un petit renflement brillant sur une artère.
:::

## Masques de segmentation

![](img/overlay.png)

::: notes
Une segmentation est un second volume, de même forme et de même affinité que le
image, qui contient 0 à l’extérieur et 1 (ou un numéro d’étiquette) à l’intérieur de la structure. Ici un
Le radiologue a marqué l'anévrisme du sous-013.
Puisqu'il s'agit simplement d'un tableau de même forme, tout est une opération numpy : le
le nombre de voxels est `mask.sum()`, le volume en mm3 est celui multiplié par le volume de
un voxel, le centre est la moyenne des coordonnées du voxel.
Dans cet ensemble de données, le masque est une sphère dessinée autour de l'anévrisme, et non sa forme exacte.
schéma : le volume que nous calculons est le volume de cette sphère. C'est une propriété de
l'annotation, à connaître avant de signaler un numéro.
:::

# 5. Regarder les images

## NiiVue, dans VS Code

![](img/niivue.png)

::: notes
Capture d'écran : la documentation de l'extension NiiVue (niivue-vscode, licence BSD 2-Clause).
Installer : Extensions (`Ctrl+Shift+X`), rechercher NiiVue, installer. Ouvrez un `.nii.gz` depuis
l'explorateur : il s'ouvre comme un fichier de code. `Ctrl+L` ajoute une superposition (le masque au-dessus de
l'image). `1` axial, `2` sagittal, `3` coronal, `4` rendu 3D, `5` tous. Glisser
avec le bouton droit : fenêtrage ; scroll : changer de coupe. `Ctrl+Shift+H` : l'en-tête.
NiiVue est une visionneuse Web (WebGL), présentée sous forme d'extension VS Code, elle fonctionne donc dans la
même fenêtre que le notebook, et également via SSH sur un serveur distant.
Il lit NIfTI, NRRD et bien d'autres formats, ainsi que DICOM. Pour les exercices : ouvrez
l'angiographie, appuyez sur 4 pour le rendu 3D, puis ajoutez le masque avec Ctrl+L et choisissez une
palette de couleurs rouge pour lui.
:::

## 3D Slicer, l'application complète

![](img/slicer.png)

::: notes
Capture d'écran : notre angiographie (sub-013) et son masque d'anévrisme en rouge, dans les quatre
vues standards à travers l'anévrisme, avec un rendu volumique des vaisseaux.
Gratuit et open source, Windows, macOS, Linux : téléchargement depuis slicer.org. Module DICOM :
Importez les fichiers DICOM, puis Chargez (il trie et assemble les séries). Ajouter des données : ouvrez un
NIfTI, cochez Segmentation pour le masque. Editeur de segments : dessiner, seuiller, faire croître une
segmentation à la main. Volume Rendering et statistiques des segments : vue 3D, volumes en mm3.
3D Slicer est ce qu'une équipe de recherche utilise lorsque NiiVue ne suffit pas : il importe correctement les dossiers
DICOM, convertit entre les formats, dispose d'outils pour segmenter à la main ou
semi-automatique et calcule des statistiques sur les segments.
Deux choses à essayer : importer le dossier LIDC via le module DICOM (et voir qu'il
trouve un patient, une étude, une série), puis chargez l'angiographie avec son masque,
et comparez le volume fourni par les statistiques de segment avec celui calculé dans le notebook.
C'est une grosse application ; le premier lancement est lent et il faut un certain temps
pour s'habituer à l'interface. Le module Bienvenue contient des didacticiels.
:::
