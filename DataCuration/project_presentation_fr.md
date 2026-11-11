## D'où viennent les données

![](img/generation_fr.png)

::: notes
Le fichier que vous allez nettoyer ressemble à un export d'ICAN, une biocollection
française de patients porteurs d'anévrismes intracrâniens. Il n'est pas réel : aucun
patient n'existe. Les vraies données de santé ne peuvent pas sortir de l'hôpital, nous
avons donc simulé une cohorte.
Trois étapes : partir de ce qui est publié sur la cohorte réelle, inventer des patients
qui suivent ces statistiques, puis abîmer le fichier exprès. Les diapositives suivantes
ouvrent chaque boîte.
Les statistiques simulées ont été comparées aux vraies : part des cas familiaux, nombre
d'apparentés atteints, années de naissance, poids, taille, hypertension, tabac, alcool,
nombre d'anévrismes.
:::

## Construire les familles

![](img/family_fr.png)

::: notes
Un tiers des patients viennent de familles avec plusieurs cas d'anévrisme. Pour chacune,
le programme construit un arbre généalogique autour du cas index, le premier patient de
la famille : parents, grands-parents et arrière-grands-parents, tous leurs autres
enfants, puis les enfants et petits-enfants du cas index. Les symboles suivent la
convention médicale des arbres généalogiques : un carré pour un homme, un rond pour une
femme.
Il décide ensuite qui d'autre dans l'arbre a un anévrisme, de sorte que le nombre
d'apparentés atteints par patient corresponde à la cohorte réelle : la plupart en ont
un, quelques-uns deux ou trois, très peu davantage.
Chaque apparenté est nommé par le chemin qui le relie au cas index : on compte les pas
qui remontent jusqu'à l'ancêtre commun le plus proche, puis les pas qui redescendent.
Une montée, c'est un parent ; une montée et une descente, un frère ou une sœur ; deux
montées et deux descentes, un cousin germain. Le côté (paternel, maternel) vient du
parent par lequel passe le chemin. C'est pourquoi tous les liens de parenté du fichier
sont cohérents : ils ne sont pas tirés d'une liste, ils viennent d'un vrai arbre.
Les apparentés au premier degré sont les parents, les enfants, les frères et sœurs ;
tous les autres sont au deuxième degré ou plus.
Certains apparentés entrent eux-mêmes dans la cohorte, avec le cas index comme
propositus : les atteints, et quelques sains venus pour un dépistage à cause de leurs
antécédents familiaux.
:::

## Relier les variables

![](img/correlation_fr.png)

::: notes
Les vraies variables ne sont pas indépendantes, et la simulation ne doit pas les rendre
indépendantes non plus. Deux techniques.
À gauche : le poids n'est jamais tiré seul. Le programme tire une taille (selon le
sexe), puis un indice de masse corporelle, et calcule le poids à partir des deux. Les
personnes plus grandes sont donc plus lourdes, comme dans la réalité, et aucun patient
n'a une silhouette absurde.
Au milieu et à droite : tabac et alcool. La cohorte réelle nous donne la distribution de
chaque variable (beaucoup ne boivent pas du tout, quelques-uns boivent beaucoup) et la
force de leur lien. Des courbes en cloche corrélées sont faciles à tirer, mais elles
n'ont pas la bonne forme. Donc : on tire d'abord des paires de scores corrélés en
courbe en cloche (au milieu) ; puis on tire les valeurs de chaque variable dans sa
propre distribution réelle, et on donne la plus grande valeur au plus grand score, la
deuxième au deuxième, et ainsi de suite (à droite). Chaque variable garde sa vraie
forme, et les paires gardent les rangs, donc la corrélation.
Les vraies corrélations sont faibles, entre 0,03 et 0,20 ; la figure en utilise une
plus forte pour qu'on la voie.
La même idée sert ailleurs : l'hypertension devient plus fréquente avec l'âge, chacun
de ses groupes a ses propres statistiques de tabac et d'alcool, les années de tabagisme
augmentent avec l'âge, et personne ne fume ni ne boit avant 18 ans.
:::

## Votre mission

- En binôme, choisissez un fichier : **logic**, **easy** ou **hard**
- Chargez-le, tracez-le, trouvez ce qui ne va pas
- Corrigez chaque erreur que vous savez expliquer, et notez ce que vous avez changé
- Vérifiez le résultat : les statistiques ressemblent-elles maintenant à une vraie cohorte ?
- Présentez votre travail en 10 minutes, avec quelques slides : les erreurs trouvées, comment vous les avez détectées, comment vous les avez corrigées

::: notes
Le notebook guide vous accompagne sur le fichier easy : trois graphiques qui ne
marchent pas, les erreurs de parsing qui les bloquent, puis les points étranges qu'ils
montrent une fois réparés.
Ne corrigez jamais une valeur au hasard : chaque erreur de ces fichiers peut être
expliquée et corrigée à partir du fichier lui-même. Si vous ne savez pas expliquer une
valeur, dites-le dans votre présentation plutôt que de la modifier.
Faits utiles : les données ont été extraites le 31/12/2023 ; chaque patient a au moins
16 ans ; un paquet contient 20 cigarettes, et les paquets-années sont les paquets par
jour multipliés par les années de tabagisme.
À la fin, votre fichier nettoyé peut être comparé au fichier propre, cellule par
cellule.
:::
