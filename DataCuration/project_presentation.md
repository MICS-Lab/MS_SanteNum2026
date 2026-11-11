## Where the data comes from

![](img/generation.png)

::: notes
The file you will clean looks like an export of ICAN, a French biocollection of
patients with intracranial aneurysms. It is not real: no patient in it exists. Real
health data cannot leave the hospital, so we simulated a cohort instead.
Three steps: start from what is published about the real cohort, invent patients that
follow these statistics, then break the file on purpose. The next slides open each box.
The simulated statistics were checked against the real ones: shares of familial cases,
numbers of affected relatives, birth years, weight, height, hypertension, tobacco,
alcohol, number of aneurysms.
:::

## Growing the families

![](img/family.png)

::: notes
A third of the patients come from families with several cases of aneurysm. For each of
them the program grows a family tree around the index case, the first patient of the
family: parents, grandparents and great-grandparents, all their other children, then
the children and grandchildren of the index case. Symbols follow the medical pedigree
convention: a square for a man, a circle for a woman.
Then it decides who else in the tree has an aneurysm, so that the number of affected
relatives per patient matches the real cohort: most have one affected relative, a few
have two or three, very few more.
Every relative is named by the path that joins them to the index case: count the steps
up to the closest common ancestor, then the steps down. One up is a parent, one up and
one down a brother or sister, two up and two down a first cousin. The side (paternel,
maternel) comes from the parent the path goes through. This is why every kinship in the
file is consistent: it is not drawn from a list, it comes from a real tree.
First-degree relatives are parents, children, brothers and sisters; everyone else is
second degree or more.
Some relatives join the cohort themselves, with the index case as their proband: the
affected ones, and a few healthy ones screened because of their family history.
:::

## Linking the variables

![](img/correlation.png)

::: notes
Real variables are not independent, and the simulation must not make them independent
either. Two techniques.
Left: weight is never drawn on its own. The program draws a height (depending on the
sex), then a body mass index, and computes the weight from both. Taller people are
therefore heavier, as in real life, and no patient gets an absurd body shape.
Middle and right: tobacco and alcohol. The real cohort tells us the distribution of
each variable (many people drink nothing, a few drink a lot) and how strongly they go
together. Correlated bell curves are easy to draw, but they have the wrong shape. So:
first draw pairs of correlated bell-curve scores (middle); then draw the values of each
variable from its own real distribution, and give the largest value to the largest
score, the second largest to the second, and so on (right). Each variable keeps its
real shape, and the pairs keep the ranks, hence the correlation.
The real correlations are weak, between 0.03 and 0.20; the plot uses a stronger one so
that it can be seen.
The same idea is used elsewhere: hypertension becomes more frequent with age, its
groups have their own tobacco and alcohol statistics, years of smoking grow with age,
and nobody smokes or drinks before 18.
:::

## Your task

- In pairs, pick a file: **logic**, **easy** or **hard**
- Load it, plot it, find what is wrong
- Fix every error you can explain, and keep track of what you changed
- Check your result: do the statistics now look like a real cohort?
- Present your work in 10 minutes, with a few slides: the errors you found, how you detected them, how you fixed them

::: notes
The guide notebook walks you through the easy file: three plots that do not work, the
parsing errors that break them, then the odd points they show once they work.
Never fix a value by guessing: every error in these files can be explained and fixed
from the file itself. If you cannot explain a value, say so in your presentation rather
than changing it.
Useful facts: the data was extracted on 31/12/2023; every patient is at least 16; a
pack holds 20 cigarettes, and pack-years are packs a day times years of smoking.
At the end your cleaned file can be compared with the clean one, cell by cell.
:::
