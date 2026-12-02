---
title: |
  SQL\
  Interroger un entrepôt de données hospitalier
subtitle: "Santé numérique, Mastère Spécialisé · 2026"
author: "Paul Dubois"
date: "Cours et exercices"
---

# 1. Bases de données

## Une table pour tout ?

![](img/flat_table.png)

::: notes
La première idée est souvent une seule grande table, comme un tableur : une ligne par
séjour, avec tout ce qui concerne le patient et l'unité sur la même ligne.
Regardez ce que cela coûte. MARTIN a trois séjours, donc son nom et sa date de naissance
sont écrits trois fois ; « Cardiologie » est réécrit chaque fois que quelqu'un y passe.
Dans le vrai fichier, 3562 patients ont 4552 séjours et 7476 mouvements : les mêmes faits
copiés des milliers de fois.
Les copies finissent par diverger. Quelqu'un corrige une faute dans une ligne et pas dans
les autres, ou retape la date et se trompe : quelle date de naissance de MARTIN est la
bonne ? La table ne peut pas le dire. Modifier un fait oblige à retrouver chaque copie (et
on en oublie une), et un fait n'existe que s'il y a une ligne pour le porter : une unité
qui n'a encore aucun séjour ne peut pas être enregistrée.
:::


## Plusieurs tables, liées par des clés

![](img/split_tables.png)

::: notes
La solution : une table par type d'objet (patients, séjours, unités), et chaque fait écrit
à un seul endroit. Un séjour ne recopie plus le nom et la date de naissance de son
patient : il garde seulement `PAT_ID`, une référence vers la ligne du patient. De même
pour l'unité, avec `UF_CODE`.
Corrigez une fois la date de naissance de MARTIN, dans `T_PATIENT`, et tous ses séjours
voient la correction, puisqu'ils ne font que pointer vers lui. Les tables sont plus
petites, et une contradiction ne peut plus se produire.
Le prix à payer : pour voir un séjour avec le nom de son patient, il faut rassembler les
tables. C'est exactement ce que fait un JOIN, et c'est pourquoi la moitié de SQL parle de
jointures.
Cette règle de conception a un nom, la normalisation : découper les données pour que
chaque fait soit stocké une seule fois. Les logiciels hospitaliers et les entrepôts de
données sont tous construits ainsi.
:::


## Tables, lignes, clés

![](img/keys.png)

::: notes
Une table a des colonnes, chacune avec un type, et des lignes. Une clé primaire
identifie une ligne : un patient a un seul `PAT_ID`. Une clé étrangère pointe vers une
ligne d'une autre table : chaque séjour porte le `PAT_ID` de son patient, chaque
mouvement le `SEJ_NUM` de son séjour.
Un patient, plusieurs séjours ; un séjour, plusieurs mouvements (les unités par
lesquelles le patient est passé). Tous les fichiers sont construits ainsi, et les
jointures suivent ces flèches.
Remarquez le NULL : un sexe inconnu n'est ni 'U' ni '', c'est l'absence de valeur.
:::

## Ouverture de l'entrepôt dans DBeaver

1. Installez **DBeaver Community** (dbeaver.io), gratuit et open source
2. *Base de données*, *Nouvelle connexion à la base de données*, **SQLite**, puis choisissez `sql/data/gam.sqlite` (acceptez le téléchargement du pilote)
3. Ouvrez un éditeur SQL sur la connexion (`Ctrl+]`)
4. Exécutez l'instruction sous le curseur : `Ctrl+Enter` ; le script entier : `Alt+X`

::: notes
DBeaver est un client de bases de données : il se connecte à presque toutes (SQLite,
PostgreSQL, Oracle, DuckDB...), montre les tables et exécute des requêtes. Ce qu'on y
apprend sert avec le client de n'importe quel hôpital.
Encouragez les étudiants à ouvrir quelques tables (double clic, puis l'onglet *Données*)
avant toute requête : regarder dix lignes répond à la moitié des questions de format.
:::


# 2. Lire une table

## SELECT, FROM, WHERE

```sql
SELECT PAT_ID, PAT_NOM, PAT_DNAISS
FROM T_PATIENT
WHERE PAT_SEXE = 'F'
  AND PAT_DNAISS LIKE '%/1950'
ORDER BY PAT_NOM
LIMIT 10;
```

`count(*)` compte les lignes, `count(DISTINCT x)` les valeurs distinctes.

::: notes
Le squelette de toute requête. `SELECT` les colonnes (`*` pour toutes), `FROM` une
table, `WHERE` une condition sur chaque ligne (`=`, `<>`, `<`, `IN (...)`, `BETWEEN`,
`LIKE` avec `%` pour n'importe quel texte et `_` pour un caractère), `ORDER BY` pour
trier, `LIMIT` pour garder les premières lignes.
Le texte s'écrit entre apostrophes. Les mots clés SQL ne distinguent pas majuscules et
minuscules ; par convention, on les écrit en majuscules.
Ici `PAT_DNAISS` est un texte au format `dd/mm/yyyy`, donc `LIKE '%/1950'` trouve une
année. On revient sur les dates à la fin.
:::

## NULL n'est pas une valeur

```sql
SELECT count(*) FROM T_PATIENT
WHERE PAT_SEXE = NULL;     -- always 0

SELECT count(*) FROM T_PATIENT
WHERE PAT_SEXE IS NULL;    -- the right way

SELECT count(*) FROM T_PATIENT
WHERE PAT_SEXE <> 'F';     -- NULLs left out
```


Toute comparaison avec NULL n'est ni vraie ni fausse : la ligne est supprimée.

::: notes
NULL veut dire « inconnu ». Un sexe inconnu est-il égal à NULL ? Inconnu. Est-il
différent de 'F' ? Inconnu aussi. WHERE ne garde que les lignes où la condition est
vraie, donc les NULL disparaissent sans bruit de `= 'F'` comme de `<> 'F'`.
`IS NULL`, `IS NOT NULL`, et `coalesce(x, 'inconnu')` pour les remplacer.
`count(*)` compte les lignes, `count(col)` les valeurs non NULL de `col`, et `avg`,
`sum` ignorent les NULL. Plusieurs exercices reposent là dessus.
:::

# 3. Agrégation

## GROUP BY

![](img/group_by.png)

::: notes
GROUP BY fait un groupe par valeur distincte, et les fonctions d'agrégation (`count`,
`sum`, `avg`, `min`, `max`) calculent une valeur par groupe.
Chaque colonne du SELECT doit être soit dans le GROUP BY, soit dans un agrégat. SQLite
est tolérant et accepte d'autres colonnes (il prend la valeur d'une ligne du groupe) ;
la plupart des bases refusent. Ne comptez pas dessus.
:::

## HAVING, et la valeur la plus fréquente

```sql
-- care units with more than 500 movements
SELECT UF_CODE, count(*) AS n
FROM T_MOUVEMENT
GROUP BY UF_CODE
HAVING count(*) > 500
ORDER BY n DESC;
```


`WHERE` filtre les lignes avant les groupes, `HAVING` filtre les groupes.

::: notes
ORDER BY peut utiliser l'alias (`n`), car il s'exécute après SELECT.
Le schéma de la « valeur la plus fréquente » : GROUP BY, ORDER BY count DESC, LIMIT 1.
Les ex æquo sont un piège : LIMIT 1 cache une deuxième valeur avec le même compte.
Regardez les premières lignes, pas seulement la première.
:::

# 4. Jointures

## INNER JOIN et FULL OUTER JOIN

![](img/joins_inner_full.png)

::: notes
Une jointure met côte à côte les lignes de deux tables qui satisfont la condition ON,
le plus souvent une clé étrangère égale à une clé primaire.
L'exemple a deux intrus : le patient 00000001 n'a aucun séjour, et le séjour 000000012
renvoie à un patient 00009999 absent de la table des patients (dans un vrai entrepôt,
un patient supprimé ou fusionné dans un logiciel et pas dans l'autre).
Les deux extrêmes. INNER JOIN (ou simplement JOIN) ne garde que les paires qui
correspondent : les deux intrus disparaissent. FULL OUTER JOIN garde tout : les
correspondances, le patient sans séjour et le séjour sans patient, avec des NULL là où
l'autre côté manque. C'est l'outil pour comparer deux sources (« quels identifiants
sont dans un logiciel et pas dans l'autre ? »).
Une jointure peut multiplier les lignes : le patient 00002244 a deux séjours, il
apparaît donc deux fois. C'est pourquoi beaucoup de questions demandent
`count(DISTINCT ...)`.
:::

## RIGHT JOIN et LEFT JOIN

![](img/joins_right_left.png)

::: notes
Entre les deux extrêmes : garder les intrus d'un seul côté.
RIGHT JOIN garde toutes les lignes de la table de droite (celle qu'on joint) : le séjour
du patient inconnu est gardé, avec NULL pour tout ce qui vient de `patients`.
LEFT JOIN garde toutes les lignes de la table de gauche (celle du FROM) : le patient
sans séjour est gardé, avec NULL pour le séjour. C'est ainsi qu'on trouve ce qui manque,
avec `WHERE s.SEJ_NUM IS NULL` (« les patients sans aucun séjour »).
Un RIGHT JOIN est un LEFT JOIN avec les deux tables inversées, et c'est ainsi que la
plupart des gens l'écrivent : LEFT JOIN est celui qu'on rencontre partout.
SQLite accepte RIGHT et FULL OUTER JOIN depuis la version 3.39 (2022). Les versions plus
anciennes n'ont que INNER et LEFT, d'où les vieux tutoriels qui écrivent un FULL JOIN
comme deux LEFT JOIN réunis par UNION.
:::

## L'ordre des clauses
![](img/query_order.png)

::: notes
On écrit SELECT en premier, mais la base lit FROM en premier : elle prend la table,
filtre les lignes, fait les groupes, filtre les groupes, et seulement ensuite calcule
les colonnes du SELECT.
Cela explique deux erreurs classiques : un alias défini dans le SELECT ne peut pas
servir dans le WHERE (il n'existe pas encore), et un agrégat comme `count(*)` ne peut
pas être dans le WHERE (les groupes n'existent pas encore) : c'est le rôle de HAVING.
:::

## Les exercices

- La réponse à chaque question est un nombre
- Faire la requête dans DBeaver, puis copier le nombre et la requête


_(Dans le notebook : le nombre dans la cellule **Réponse**, la requête dans la cellule **SQL** en dessous)_

::: notes
Le notebook sert seulement à rendre le travail : tout se fait dans DBeaver. Sous chaque
question, deux cellules : une cellule Markdown pour le nombre, après **Réponse :**, et
une cellule SQL où l'on colle la requête, telle que copiée depuis DBeaver.
Les cellules SQL ne s'exécutent pas dans le notebook, et rien n'y vérifie les réponses :
les nombres et les requêtes de référence sont dans le corrigé.
Encouragez les étudiants à garder aussi leurs scripts DBeaver : une requête qui marche
mérite d'être conservée.
:::
