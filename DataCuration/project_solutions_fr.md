## Types d'erreurs {.legend}

- **Erreurs de format** (20 types) : la valeur ne se lit pas telle quelle. À corriger en premier.
- **Erreurs logiques** (11 types) : la valeur se lit, mais contredit le reste de la ligne ou une autre ligne.
- **Points, en haut à droite :** les fichiers qui ont l'erreur : vert `easy_logic`, bleu `easy`, orange `hard_logic`, rouge `hard`.

## Format : séparateur de date {errors="date_separator"}

- **Quoi :** un autre séparateur
- **Exemples :**
  - `20-01-1958`
  - `21.08.2001`
  - `06 11 1967`
- **Correction :** remplacer `-`, `.` et les espaces par `/`

## Format : date ISO {errors="date_iso"}

- **Quoi :** l'année d'abord, comme dans une base de données.
- **Exemples :**
  - `1939-08-19`
  - `2023-11-08`
- **Correction :** relire avec le format `%Y-%m-%d`.

## Format : année sur deux chiffres {errors="two_digit_year"}

- **Quoi :** le siècle manque.
- **Exemples :**
  - `22/10/43`
  - `24/08/11`
- **Correction :** choisir le siècle qui garde la ligne plausible : dates dans l'ordre, aucune après le `31/12/2023`, patient de 16 ans ou plus.

## Format : date Excel {errors="date_excel_serial"}

- **Quoi :** un nombre de jours, comme Excel stocke les dates.
- **Exemples :**
  - `37650`
  - `44938`
- **Correction :** `30/12/1899` + ce nombre de jours : `37650` donne `29/01/2003`.

## Format : mois en lettres {errors="date_month_name"}

- **Quoi :** le mois écrit en toutes lettres.
- **Exemples :**
  - `6 juillet 1995`
  - `27 mai 2022`
- **Correction :** remplacer les noms des mois par `01` à `12`.

## Format : mois et jour inversés {errors="date_month_day_swap"}

- **Quoi :** `MM/JJ/AAAA`, comme aux États-Unis.
- **Exemples :**
  - `03/28/1993`
  - `08/20/1997`
- **Correction :** un « mois » au-dessus de 12 est le jour : inverser les deux.

## Format : unité dans la cellule {errors="number_unit"}

- **Quoi :** l'unité tapée avec le nombre.
- **Exemples :**
  - `55kgs`
  - `182 cm`
  - `9.9mm`
- **Correction :** garder le nombre, retirer l'unité, après avoir vérifié que c'est la bonne.

## Format : approximation {errors="number_approx"}

- **Quoi :** un mot ou un signe devant le nombre.
- **Exemples :**
  - `env. 158`
  - `environ 92`
  - `~185`
- **Correction :** retirer le préfixe, garder le nombre.

## Format : taille en mètres {errors="height_in_metres"}

:::::: {.columns}
::: {.column}
- **Quoi :** des mètres dans une colonne en centimètres.
- **Exemples :**
  - `1.60`
  - `1.78`
- **Correction :** sous 3, multiplier par 100.
:::
::: {.column}
![](img/sol_height_metres_fr.png)
:::
::::::

::: notes
En orange, les tailles inversées avec les poids : une erreur logique, visible sur le même graphique.
:::

## Format : poids en livres {errors="weight_in_pounds"}

:::::: {.columns}
::: {.column}
- **Quoi :** des livres, avec l'unité écrite.
- **Exemples :**
  - `127.9 lbs`
  - `178.6 lbs`
- **Correction :** diviser par 2,20462 et arrondir : `127.9 lbs` donne `58`.
:::
::: {.column}
![](img/sol_weight_pounds_fr.png)
:::
::::::

::: notes
Les poids en livres recouvrent les poids valides : le graphique seul ne les trouve pas,
le texte « lbs » si. En orange, les poids inversés avec les tailles.
:::

## Format : cigarettes au lieu de paquets {errors="packs_as_cigarettes"}

:::::: {.columns}
::: {.column}
- **Quoi :** des cigarettes par jour dans la colonne des paquets par jour.
- **Exemples :**
  - `20`
  - `15`
  - `25`
- **Correction :** diviser par 20, et vérifier avec `nb de paquets/an`.
:::
::: {.column}
![](img/sol_packs_cigarettes_fr.png)
:::
::::::

## Format : oui / non {errors="yes_no_variant"}

- **Quoi :** une autre écriture de `oui` ou `non`.
- **Exemples :**
  - `non` pour `Non`
  - `ouI`
  - `n`
  - `1`
- **Correction :** mettre en minuscules, puis revenir à l'écriture de la colonne : `Oui`/`Non`, ou `oui`/`non` pour `cas sporadique`.

## Format : sexe {errors="sex_variant"}

- **Quoi :** une autre écriture de `F` ou `M`.
- **Exemples :**
  - `femme` · `Fem`
  - `Homme` · `H` · `masculin`
- **Correction :** ramener à `F` et `M`.

<!--
## Format : hypertension {errors="hta_variant"}

- **Quoi :** une autre écriture du statut HTA.
- **Exemples :**
  - `NON` · `Pas d'HTA`
  - `HTA tt` · `HTA de grossesse`
- **Correction :** ramener à `Non`, `HTA traitée`, `HTA non traitée` ou `HTA gravidique`.

## Format : synonyme d'artère {errors="location_synonym"}

- **Quoi :** un autre nom de l'artère.
- **Exemples :** `Acom` · `MCA` · `carotide` · `sylvienne`
- **Correction :** ramener aux abréviations de la colonne : `AComA`, `ACM`, `ACI`...

## Format : écriture du lien de parenté {errors="kinship_variant"}

- **Quoi :** majuscules ou accents manquants.
- **Exemples :** `FRERE` · `PÈRE` · `Fils`
- **Correction :** minuscules, accents rétablis : `frère`, `père`, `fils`.
-->

## Format : zéros initiaux perdus {errors="id_leading_zero"}

- **Quoi :** Excel a lu l'identifiant comme un nombre.
- **Exemples :**
  - `9230` pour `09230`
  - `272` pour `00272`
- **Correction :** compléter avec des zéros jusqu'à 5 chiffres.

## Format : lettre ressemblante {errors="id_lookalike"}

- **Quoi :** une lettre à la place du chiffre qui lui ressemble.
- **Exemples :**
  - `5190I`
  - `8S949`
  - `B0902`
  - `6800Z`
- **Correction :** `O` et `o` → `0`, `l` et `I` → `1`, `Z` → `2`, `S` → `5`, `B` → `8`.

## Format : espaces parasites {errors="whitespace"}

- **Quoi :** espaces au début, à la fin, doublés ou insécables.
- **Exemples :**
  - `0.0␣␣`
  - `AComA␣␣`
- **Correction :** remplacer les espaces insécables, puis supprimer les espaces en trop.

## Logique : poids et taille inversés {errors="weight_height_swap"}

:::::: {.columns}
::: {.column}
- **Exemple :** 53963 : 156 kg, 58 cm.
- **Détecter :** poids supérieur à la taille.
- **Corriger :** les inverser.
:::
::: {.column}
![](img/sol_weight_height_fr.png)
:::
::::::

## Logique : né après le diagnostic {errors="birth_diagnosis_swap"}

:::::: {.columns}
::: {.column}
- **Exemple :** 72215 : né le 19/11/2021, diagnostiqué le 25/12/1979.
- **Détecter :** âge au diagnostic négatif.
- **Corriger :** inverser les deux dates.
:::
::: {.column}
![](img/sol_birth_diagnosis_fr.png)
:::
::::::

## Logique : traité avant le diagnostic {errors="diagnosis_treatment_swap"}

:::::: {.columns}
::: {.column}
- **Exemple :** 51901 : diagnostiqué le 08/03/2001, traité le 06/03/2001.
- **Détecter :** date de traitement avant le diagnostic.
- **Corriger :** inverser les deux dates.
:::
::: {.column}
![](img/sol_diagnosis_treatment_fr.png)
:::
::::::

## Logique : indicateurs de traitement contradictoires {errors="treatment_flag_contradiction"}

:::::: {.columns}
::: {.column}
- **Exemple :** `Traité = Non`, mais `TTT 1 = Oui` et une date de traitement.
- **Détecter :** Traité, TTT 1 et la date ne concordent pas.
- **Corriger :** vote à la majorité des trois.
:::
::: {.column}
![](img/sol_treatment_flags_fr.png)
:::
::::::

## Logique : moins d'anévrismes que décrits {errors="aneurysm_count_too_low"}

:::::: {.columns}
::: {.column}
- **Exemple :** 3 anévrismes, mais AIC 1 à 4 décrits.
- **Détecter :** nombre inférieur aux blocs AIC remplis.
- **Corriger :** prendre le nombre de blocs.
:::
::: {.column}
![](img/sol_aneurysm_count_fr.png)
:::
::::::

## Logique : moins d'apparentés que listés {errors="relative_count_too_low"}

:::::: {.columns}
::: {.column}
- **Exemple :** 1 apparenté atteint, mais mère et sœur listées.
- **Détecter :** nombre inférieur aux apparentés listés.
- **Corriger :** prendre le nombre listé.
:::
::: {.column}
![](img/sol_relative_count_fr.png)
:::
::::::

::: notes
Un nombre supérieur au nombre listé est valide : seuls 3 apparentés tiennent dans les colonnes.
:::

## Logique : sporadique, mais familial {errors="sporadic_flag_contradiction"}

:::::: {.columns}
::: {.column}
- **Exemple :** `sporadique = oui`, mais le père est atteint.
- **Détecter :** oui avec un apparenté listé, ou des apparentés dans la cohorte.
- **Corriger :** mettre non.
:::
::: {.column}
![](img/sol_sporadic_fr.png)
:::
::::::

::: notes
Un non sans signe visible est valide : l'apparenté atteint peut être au deuxième degré,
qui n'apparaît pas dans cette mise en page.
:::

## Logique : paquets-années comptés en cigarettes {errors="pack_years_inconsistent"}

:::::: {.columns}
::: {.column}
- **Exemple :** 1,75 paquet par jour pendant 36 ans, 1260 paquets-années.
- **Détecter :** 20 fois paquets par jour × années.
- **Corriger :** recalculer paquets par jour × années : 63.
:::
::: {.column}
![](img/sol_pack_years_fr.png)
:::
::::::

<!--
## Logique : chaînes de propositus {errors="proband_chain"}

- **Exemple :** `05846` pointe vers `14604`, un apparenté, dont le propre propositus est `59149`.
- **Détecter :** un propositus qui n'est pas son propre propositus.
- **Corriger :** suivre la chaîne jusqu'au cas index, après avoir corrigé les identifiants.

::: notes
Corriger d'abord les identifiants (zéros, lettres ressemblantes), sinon la chaîne se
casse : le N°propositus de 59149 est écrit S9149 dans le fichier hard.
:::
-->

## Logique : chaînes de propositus {errors="proband_chain"}

![](img/sol_proband_chain_fr.png)

## Logique : patients en double {errors="duplicate_exact duplicate_reformatted"}

![](img/sol_duplicates_fr.png)

::: notes
Détecter : PATIENT n'est pas unique. drop_duplicates trouve les copies exactes, les
copies reformatées seulement une fois les formats corrigés. Corriger : garder une ligne
par patient.
:::
