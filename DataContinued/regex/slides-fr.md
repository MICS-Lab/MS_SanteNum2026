---
title: |
  Expressions régulières\
  Recherche de texte libre
subtitle: "Santé numérique, Mastère Spécialisé · 2026"
author: "Paul Dubois"
date: "Révision et exercices"
---

## La plupart des données de santé sont sous forme de texte

- Lettres de sortie, rapports opératoires, rapports d'imagerie, notes d'infirmière
- Doses tapées à la main : `1 g`, `1g`, `1000 mg`, `1,5 g`
- Dates en trois formats dans le même fichier...

Une expression régulière décrit la **forme** de ce que vous recherchez : "des chiffres, peut-être une virgule et plus de chiffres, puis une unité".

::: notes
Dans un entrepôt de données hospitalier, la plupart des informations sur un patient se trouvent dans des documents,
pas dans des tables : le diagnostic est codé pour la facturation, mais la dose effectivement administrée, la
taille de la tumeur, les antécédents de tabagisme sont dans le texte.
Les expressions régulières sont le premier outil pour extraire des valeurs structurées de ce texte :
trouver, extraire, valider, remplacer. C'est aussi ainsi que vous pseudonymisez une note avant qu'elle
quitte l'hôpital (dernier exercice).
Ils ne comprennent pas le langage : pour "aucun signe de pneumonie", une regex trouve
"pneumonie". La négation et le contexte ont besoin du TAL (NLP), qui est un autre cours.
:::

## Les éléments de base

```default
abc              the text abc
.                any character (\. for a dot)

[aeiou] [02468]  one character of the class
[0-9] [a-z]      one character of the class

\d \w \s         digit, word character, space

* + ?            0 or more, 1 or more, 0 or 1
{2} {2,4}        exactly 2, from 2 to 4

^ $              start, end
(...)            a group

a|b              a or b
```

::: notes
Cette liste contient toute la syntaxe dont vous avez besoin pour les exercices. `^` à l'intérieur d'une classe signifie
« pas » ; `\w` est un caractère de mot (une lettre, un chiffre ou `_`).
Deux pièges dès le départ. Le point correspond à n'importe quoi, donc `12.5` correspond également à `12x5` :
écrivez `12\.5`. Et un quantificateur s'applique à ce qui se trouve juste avant : `ab+` est a suivi
d'un ou plusieurs b, `(ab)+` est ab répété.
Dans Python 3, `\w` et `\d` comprennent Unicode : `\w` correspond à `é`, ce que vous voulez
dans le texte français.
:::

## Lire un motif

![](img/anatomy.png)

::: notes
Lisez un motif de gauche à droite, élément par élément, comme sur la diapositive.
`\d+` un ou plusieurs chiffres. `(,\d+)?` un groupe optionnel, une virgule suivie de chiffres : le
`?` s'applique à l'ensemble du groupe. `\s?` un espace facultatif, car les gens tapent `40mg` aussi
souvent que `40 mg`. Puis l'unité, une parmi quatre.
Chaque paire de parenthèses est un groupe, et `findall` renvoie les groupes : ici trois par
correspondance, `('1', '', 'g')`, celui du milieu étant la partie décimale. Pour obtenir uniquement le nombre
et l'unité, écrivez le groupe intérieur `(?:,\d+)`, un groupe qui ne capture pas.
Encore un raffinement pour les exercices : `\b` à la fin, pour que `g` ne corresponde pas au
début d'un mot tel que `gélule`.
:::

## Gourmand ou paresseux

![](img/greedy_lazy.png)

::: notes
Une phrase, un même objectif (les doses entre parenthèses), trois motifs, trois réponses.
Gourmand, `\(.*mg\)` : par défaut, `*` et `+` prennent autant de caractères que possible,
tant que le motif correspond. La correspondance commence à la première parenthèse et se
termine au **dernier** `mg)`, en avalant tout ce qui est entre les deux : une seule
correspondance, inutilisable.
Paresseux, `\(.*?mg\)` : un `?` après le quantificateur lui fait prendre aussi peu de
caractères que possible. Mais « le moins possible **tant que tout le motif correspond** »,
et non « ne jamais franchir une parenthèse » : depuis la première parenthèse, `si douleur`
ne se termine pas par `mg`, donc `.*?` continue de s'étendre au-delà du `)` jusqu'à
atteindre `mg)`. La première correspondance est encore trop longue ; la seconde,
`(100 mg)`, est juste.
Classe négative, `\([^)]*mg\)` : « une parenthèse ouvrante, tout sauf une parenthèse
fermante, puis `mg)` ». Elle ne peut pas franchir un `)`, donc la correspondance qui part
de `(si douleur` échoue, et le moteur trouve `(40 mg)` et `(100 mg)` : la bonne réponse.
Une deuxième différence entre les deux derniers : `.` ne correspond pas à un saut de ligne
(sauf avec `re.DOTALL`), alors que `[^)]` si. Sur une note où une parenthèse s'étend sur
deux lignes, `\(.*?\)` ne trouve rien et `\([^)]*\)` la trouve.
Règle pratique : quand vous savez quel caractère termine le morceau, écrivez « tout sauf
ce caractère ».
:::


## En Python : le module `re`

```python
import re

note = "furosémide 40mg x1/j, paracétamol 1 g x3/j"
pattern = r"(\d+(?:,\d+)?)\s?(mg|g|UI|mL)\b"

re.findall(pattern, note)
# [('40', 'mg'), ('1', 'g')]

re.sub(r"\d+", "#", note)
# "furosémide #mg x#/j, paracétamol # g x#/j"
```

::: notes
`search` trouve la première correspondance n'importe où et renvoie un objet Match (`.group()`,
`.group(1)`, `.start()`), ou None. `findall` renvoie chaque correspondance : des chaînes si le
motif n'a pas de groupe, des tuples s'il en a plusieurs. `finditer` donne les objets Match.
`sub` remplace, et le remplacement peut utiliser les groupes (`\1`, ou une fonction).
`fullmatch` est celui qui valide un format : `search` accepterait "xxI10xx".
Le préfixe `r` : sans lui, Python lit `\b` comme un caractère de retour arrière avant même que le moteur
d'expressions régulières ne le voie. Options (flags) : `re.IGNORECASE` et `re.VERBOSE` pour écrire un long
motif sur plusieurs lignes avec commentaires.
:::

## Groupes nommés et conseils

```python
TA = r"TA (?P<sys>\d{2,3})/(?P<dia>\d{2,3})"
m = re.search(TA, "TA 140/77 mmHg")
m.group("sys"), m.group("dia")   # ('140', '77')
```


- Testez sur des exemples
- Construisez le motif étape par étape
- Essayez-le sur **regex101.com**

::: notes
`(?P<name>...)` donne un nom à un groupe ; il rend un long motif lisible et nomme les
colonnes de `str.extract` directement.
`str.extract` conserve la première correspondance de chaque ligne, `str.extractall` chaque correspondance (une ligne
par correspondance, avec un deuxième niveau d'index). Les lignes sans correspondance obtiennent NaN, c'est ainsi que vous
trouvez les notes qui manquent à votre motif.

Le workflow qui fonctionne : écrire un motif simple, extraire, compter les NaN, en regarder
cinq, étendre le motif, recommencer. N'écrivez jamais le motif complet en une seule fois.
regex101 dispose également d'un débogueur et d'une liste de tests ; c'est le moyen le plus rapide de comprendre
un motif trouvé en ligne (ou écrit par un assistant IA).
:::
