#!/usr/bin/env python3
"""Simulate a clean intracranial-aneurysm cohort shaped like the ICAN biocollection.

The target statistics come from DataCuration/: the exercise text (its numbers are
copied as constants below), birth_year_counts.tsv and hta_numeric_stats.tsv.
Everything is fake and seeded, so the output is reproducible anywhere.

This is the *clean* ground truth: every value is valid, consistent and filled in.
Missing values, typos and logical errors are meant to be injected afterwards, from
this file, by corrupt_data_curation.py.

Model, in the order it is built:

1. Families. Two thirds of the patients are sporadic singletons. For each familial
   case a pedigree is grown around the index case: three generations of ancestors,
   their other children, and descendants down to great-grandchildren, so every
   kinship label (père, cousine germaine maternelle, grand-oncle paternel...) comes
   from a real path in a tree. Affected relatives are drawn to match the documented
   counts of affected relatives; some of them, and a few unaffected first-degree
   relatives (screening, 0 aneurysm), are enrolled with the index case as proband.
2. Individuals: birth dates follow birth_year_counts.tsv (days uniform in the year),
   heights depend on sex, weights come from a log-normal BMI so they follow height.
3. Risk factors: HTA becomes more frequent with age, HTA gravidique is for women
   only, and tobacco and alcohol follow the per-HTA statistics of
   hta_numeric_stats.tsv, tied together by a Gaussian copula on the documented
   Spearman matrix. Nobody smokes or drinks before 18.
4. Aneurysms: the count distribution is the documented one, more aneurysms and more
   ruptures for smokers and hypertensive patients, treatment after diagnosis.

"AIC X TTT k" is read as "k-th treatment session of aneurysm X": TTT 1 is Oui exactly
when the aneurysm is treated, TTT 2 and TTT 3 are retreatments.

By default the relatives are written as in the ICAN export: the count of affected
first-degree relatives and the first three of them, nothing on the second degree.
With --all-relatives, 15 relative columns for each degree, and the second-degree count.

Usage: make_data_curation.py [--all-relatives] [outdir]      (default: DataCuration/data)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

SOURCE = Path(__file__).resolve().parent

N_PATIENTS = 4051
FAMILIAL_SHARE = 1 / 3
FEMALE_SHARE_CASES = 0.65  # aneurysms are more frequent in women

EXTRACTION = np.datetime64("2023-12-31")
LAST_BIRTH_YEAR = 2004  # later counts of birth_year_counts.tsv are documented outliers
MIN_AGE = 16  # the biocollection only includes people aged 16 or more
ADULT = 18  # nobody smokes or drinks before this age
YEAR = 365.25

# from the exercise text
FIRST_DEGREE_COUNTS = {1: 417, 2: 116, 3: 29, 4: 3, 5: 3, 6: 1}
SECOND_DEGREE_COUNTS = {1: 212, 2: 48, 3: 8, 4: 2, 7: 1}
ANEURYSM_COUNTS = {1: 2232, 2: 637, 3: 242, 4: 103, 5: 29, 6: 19, 7: 9}  # 7 is "7+"
UNAFFECTED_IN_COHORT = 326
DIAGNOSIS_AGE = (51.46, 13.02)
HTA_COUNTS = {
    "HTA gravidique": 17,
    "HTA non traitée": 114,
    "HTA traitée": 1130,
    "Non": 2322,
}
SPEARMAN = {
    ("alcool", "paquets"): 0.05,
    ("alcool", "annees"): 0.03,
    ("paquets", "annees"): 0.20,
}

# family model, tuned so the generated counts land near the documented ones
P_FIRST_DEGREE = (
    0.80  # familial index cases with at least one affected 1st-degree relative
)
P_ALSO_SECOND = 0.10  # ...who also have an affected relative of 2nd degree or more
P_ENROL_AFFECTED = 0.45
P_SCREEN = 0.24  # an unaffected 1st-degree relative is enrolled for screening

FIRST_DEGREE = {(1, 0), (0, 1), (1, 1)}
KINSHIP = {  # (steps up to the common ancestor, steps down) -> (masculine, feminine)
    (1, 0): ("père", "mère"),
    (0, 1): ("fils", "fille"),
    (1, 1): ("frère", "sœur"),
    (2, 0): ("grand-père", "grand-mère"),
    (0, 2): ("petit-fils", "petite-fille"),
    (2, 1): ("oncle", "tante"),
    (1, 2): ("neveu", "nièce"),
    (2, 2): ("cousin germain", "cousine germaine"),
    (3, 0): ("arrière-grand-père", "arrière-grand-mère"),
    (0, 3): ("arrière-petit-fils", "arrière-petite-fille"),
    (3, 1): ("grand-oncle", "grand-tante"),
    (1, 3): ("petit-neveu", "petite-nièce"),
    (3, 2): ("oncle à la mode de Bretagne", "tante à la mode de Bretagne"),
    (2, 3): ("neveu à la mode de Bretagne", "nièce à la mode de Bretagne"),
    (3, 3): ("cousin issu de germain", "cousine issue de germain"),
}
LOCATIONS = {
    "ACM": 0.30,
    "AComA": 0.25,
    "ACI": 0.18,
    "AComP": 0.10,
    "Tronc basilaire": 0.06,
    "ACA": 0.05,
    "PICA": 0.03,
    "Vertébrale": 0.03,
}
N_RELATIVE_COLUMNS = 15
N_RELATIVE_COLUMNS_ICAN = 3  # first-degree relatives listed without --all-relatives


def years(n: float) -> np.timedelta64:
    return np.timedelta64(round(n * YEAR), "D")


def age(birth: np.datetime64, at: np.datetime64) -> float:
    return (at - birth) / np.timedelta64(1, "D") / YEAR


def year_of(date: np.datetime64) -> int:
    return int(date.astype("datetime64[Y]").astype(int)) + 1970


def shares(counts: dict) -> tuple[np.ndarray, np.ndarray]:
    values = np.array(list(counts))
    weights = np.array(list(counts.values()), dtype=float)
    return values, weights / weights.sum()


def exact_sample(rng: np.random.Generator, counts: dict, n: int) -> np.ndarray:
    """n values whose frequencies are the documented ones, up to rounding."""
    values, p = shares(counts)
    k = np.floor(p * n).astype(int)
    k[np.argsort(p * n - k)[::-1][: n - k.sum()]] += 1
    return rng.permutation(np.repeat(values, k))


def by_rank(latent: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Give the smallest value to the smallest latent, and so on (copula step)."""
    out = np.empty_like(values)
    out[np.argsort(latent, kind="stable")] = np.sort(values)
    return out


def zscore(x: np.ndarray) -> np.ndarray:
    return (x - x.mean()) / x.std() if len(x) > 1 and x.std() > 0 else x * 0.0


# ---------------------------------------------------------------- families


@dataclass
class Person:
    sex: str
    birth: np.datetime64
    parents: list[int] = field(default_factory=list)  # blood parents only
    affected: bool = False


class BirthSampler:
    """Birth dates following birth_year_counts.tsv, uniform within each year.

    Relatives are born where their pedigree puts them (often long ago), so once the
    families are built, `top_up` makes the remaining sporadic cases fill whatever
    the families left short of the documented distribution.
    """

    def __init__(self, rng: np.random.Generator) -> None:
        counts = pd.read_csv(SOURCE / "birth_year_counts.tsv", sep="\t")
        counts = counts[counts["year"] <= LAST_BIRTH_YEAR]
        self.rng = rng
        self.years = counts["year"].to_numpy()
        self.target = counts["count"].to_numpy() / counts["count"].sum()
        self.p = self.target

    def top_up(self, taken: list[np.datetime64], total: int) -> None:
        got = pd.Series([year_of(b) for b in taken]).value_counts()
        missing = np.maximum(
            self.target * total - got.reindex(self.years, fill_value=0).to_numpy(), 0
        )
        self.p = missing / missing.sum()

    def __call__(self) -> np.datetime64:
        """A birth date old enough to have been diagnosed in the cohort."""
        while True:
            year = int(self.rng.choice(self.years, p=self.p))
            start = np.datetime64(f"{year}-01-01")
            length = (np.datetime64(f"{year + 1}-01-01") - start).astype(int)
            birth = start + np.timedelta64(int(self.rng.integers(length)), "D")
            if birth <= EXTRACTION - years(MIN_AGE + 1):
                return birth

    def diagnosis_mean(self) -> float:
        """Mean of the untruncated diagnosis age, so the truncated ages average right.

        Nobody is diagnosed after the extraction date, which cuts the ages of the
        younger generations short; the normal is shifted up to compensate.
        """
        normal = NormalDist()
        mean, sd = DIAGNOSIS_AGE
        ceiling = (
            EXTRACTION.astype("datetime64[Y]").astype(int) + 1970 - self.years - 0.5
        )

        def truncated(mu: float) -> float:
            a = np.array([normal.cdf((MIN_AGE - mu) / sd)] * len(ceiling))
            b = np.array([normal.cdf((c - mu) / sd) for c in ceiling])
            pa = np.array([normal.pdf((MIN_AGE - mu) / sd)] * len(ceiling))
            pb = np.array([normal.pdf((c - mu) / sd) for c in ceiling])
            means = mu + sd * (pa - pb) / np.maximum(b - a, 1e-12)
            return float((means * self.target).sum())

        low, high = mean, mean + 30
        for _ in range(40):
            mid = (low + high) / 2
            low, high = (mid, high) if truncated(mid) < mean else (low, mid)
        return (low + high) / 2


def fertility(birth: np.datetime64) -> float:
    year = year_of(birth)
    return 2.7 if year < 1945 else 2.2 if year < 1970 else 1.8


class Family:
    """A pedigree grown around an index case, who is always person 0."""

    def __init__(
        self, rng: np.random.Generator, sex: str, birth: np.datetime64
    ) -> None:
        self.rng = rng
        self.people = [Person(sex, birth)]
        self._grow()
        self.ancestors = self._ancestors()

    def add(self, sex: str, birth: np.datetime64, parents: list[int]) -> int:
        self.people.append(Person(sex, birth, parents))
        return len(self.people) - 1

    def _child_birth(self, mother: np.datetime64) -> np.datetime64:
        return mother + years(self.rng.uniform(18, 42))

    def _descend(self, parent: int, depth: int) -> None:
        """Children of a blood relative, and theirs while depth allows."""
        birth = self.people[parent].birth
        for _ in range(self.rng.poisson(fertility(birth))):
            child_birth = birth + years(self.rng.uniform(20, 42))
            if child_birth > EXTRACTION:
                continue
            child = self.add(self.rng.choice(["M", "F"]), child_birth, [parent])
            if depth > 1:
                self._descend(child, depth - 1)

    def _grow(self) -> None:
        rng = self.rng
        # the direct line: parents, grandparents, great-grandparents
        frontier = [0]
        for level in range(1, 4):
            parents = []
            for child in frontier:
                birth = self.people[child].birth
                father = self.add("M", birth - years(rng.uniform(20, 45)), [])
                mother = self.add("F", birth - years(rng.uniform(18, 42)), [])
                self.people[child].parents = [father, mother]
                parents += [father, mother]
            line, frontier = frontier, parents
            # the other children of each couple, and their descendants, kept
            # within cousins issus de germain (up + down <= 5, down <= 3)
            for child in line:
                father, mother = self.people[child].parents
                depth = min(3, 5 - level)
                for _ in range(
                    rng.poisson(max(fertility(self.people[mother].birth) - 1, 0.3))
                ):
                    birth = self._child_birth(self.people[mother].birth)
                    if birth > EXTRACTION:
                        continue
                    sibling = self.add(rng.choice(["M", "F"]), birth, [father, mother])
                    if depth > 1:
                        self._descend(sibling, depth - 1)
        self._descend(0, 3)  # children, grandchildren, great-grandchildren

    def _ancestors(self) -> list[dict[int, int]]:
        memo: dict[int, dict[int, int]] = {}

        def up(i: int) -> dict[int, int]:
            if i not in memo:
                out: dict[int, int] = {}
                for p in self.people[i].parents:
                    out[p] = 1
                    for a, d in up(p).items():
                        out[a] = min(out.get(a, 99), d + 1)
                memo[i] = out
            return memo[i]

        return [up(i) for i in range(len(self.people))]

    def relation(self, x: int, y: int) -> tuple[int, int, str | None] | None:
        """(steps up, steps down, side) from x to y, None if not blood relatives."""
        ax = {x: 0, **self.ancestors[x]}
        ay = {y: 0, **self.ancestors[y]}
        common = ax.keys() & ay.keys()
        if not common:
            return None
        a = min(common, key=lambda c: (ax[c] + ay[c], ax[c]))
        up, down = ax[a], ay[a]
        side = None
        if up >= 2:
            for p in self.people[x].parents:
                if self.ancestors[p].get(a) == up - 1:
                    side = "paternel" if self.people[p].sex == "M" else "maternel"
                    break
        return up, down, side

    def label(self, x: int, y: int) -> str:
        up, down, side = self.relation(x, y)
        feminine = self.people[y].sex == "F"
        if (up, down) in KINSHIP:
            name = KINSHIP[up, down][feminine]
        elif down == 0:
            name = "arrière-" * (up - 2) + ("grand-mère" if feminine else "grand-père")
        elif up == 0:
            name = "arrière-" * (down - 2) + (
                "petite-fille" if feminine else "petit-fils"
            )
        else:
            name = "cousine éloignée" if feminine else "cousin éloigné"
        if side and up >= 2:
            name += f" {side}{'le' if feminine else ''}"
        return name

    def can_be_affected(self, i: int) -> bool:
        """Diagnosable: imaging existed in their lifetime, and they are adult today."""
        birth = self.people[i].birth
        return year_of(birth) >= 1870 and birth <= EXTRACTION - years(20)


def enrollable(birth: np.datetime64) -> bool:
    return np.datetime64("1900-01-01") <= birth <= EXTRACTION - years(MIN_AGE)


def diagnosis_date(
    rng: np.random.Generator, birth: np.datetime64, mean: float
) -> np.datetime64:
    """Diagnosed as an adult, before the extraction date."""
    ceiling = age(birth, EXTRACTION)
    for _ in range(100):
        a = rng.normal(mean, DIAGNOSIS_AGE[1])
        if MIN_AGE <= a <= ceiling:
            return birth + years(a)
    return birth + years(rng.uniform(MIN_AGE, ceiling))


def familial(
    rng: np.random.Generator, births: BirthSampler, diagnosis_mean: float
) -> tuple[Family, list[dict]]:
    """One familial case: its pedigree, and the rows of its enrolled members."""
    index_birth = births()
    sex = "F" if rng.random() < FEMALE_SHARE_CASES else "M"
    fam = Family(rng, sex, index_birth)
    people = fam.people
    people[0].affected = True

    first, second = [], []
    for j in range(1, len(people)):
        r = fam.relation(0, j)
        if r and fam.can_be_affected(j):
            (first if r[:2] in FIRST_DEGREE else second).append((j, r[0] + r[1]))

    def draw(counts: dict) -> int:
        values, p = shares(counts)
        return int(rng.choice(values, p=p))

    has_first = bool(first) and rng.random() < P_FIRST_DEGREE
    n1 = draw(FIRST_DEGREE_COUNTS) if has_first else 0
    n2 = (
        draw(SECOND_DEGREE_COUNTS)
        if not has_first or rng.random() < P_ALSO_SECOND
        else 0
    )
    for pool, n in ((first, n1), (second, n2)):
        if pool and n:
            ids = np.array([j for j, _ in pool])
            w = np.array([1.0 / d**2 for _, d in pool])
            for j in rng.choice(
                ids, size=min(n, len(ids)), replace=False, p=w / w.sum()
            ):
                people[j].affected = True

    index_diag = diagnosis_date(rng, index_birth, diagnosis_mean)
    enrolled = {0: index_diag}
    for j in range(1, len(people)):
        if not enrollable(people[j].birth):
            continue
        if people[j].affected and rng.random() < P_ENROL_AFFECTED:
            enrolled[j] = diagnosis_date(rng, people[j].birth, diagnosis_mean)
        elif not people[j].affected and (j, 1) in first and rng.random() < P_SCREEN:
            # screened after the index case was diagnosed, as an adult
            date = max(
                index_diag + years(rng.uniform(0, 5)), people[j].birth + years(MIN_AGE)
            )
            if date <= EXTRACTION:
                enrolled[j] = date
    affected = [j for j, p in enumerate(people) if p.affected]

    rows = []
    for i, date in enrolled.items():
        kin1, kin2 = [], []
        for j in affected:
            if j != i and fam.relation(i, j):
                (kin1 if fam.relation(i, j)[:2] in FIRST_DEGREE else kin2).append(
                    fam.label(i, j)
                )
        rows.append(
            {
                "node": i,
                "sexe": people[i].sex,
                "birth": people[i].birth,
                "affected": people[i].affected,
                "ref_date": date,
                "kin1": list(rng.permutation(kin1)),
                "kin2": list(rng.permutation(kin2)),
            }
        )
    return fam, rows


def build_people(rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The enrolled individuals, plus every pedigree they come from."""
    births = BirthSampler(rng)
    mean = births.diagnosis_mean()
    rows, tree = [], []
    family = 0
    while len(rows) < N_PATIENTS * FAMILIAL_SHARE:
        fam, members = familial(rng, births, mean)
        for row in members:
            row["family"] = family
        rows += members
        enrolled = {row["node"] for row in members}
        for j, p in enumerate(fam.people):
            father = next((q for q in p.parents if fam.people[q].sex == "M"), None)
            mother = next((q for q in p.parents if fam.people[q].sex == "F"), None)
            tree.append(
                {
                    "family": family,
                    "node": j,
                    "sexe": p.sex,
                    "birth": p.birth,
                    "father": father,
                    "mother": mother,
                    "affected": p.affected,
                    "enrolled": j in enrolled,
                    "relation_to_index": "index" if j == 0 else fam.label(0, j),
                }
            )
        family += 1
    births.top_up([row["birth"] for row in rows], N_PATIENTS)
    while len(rows) < N_PATIENTS:
        birth = births()
        rows.append(
            {
                "family": family,
                "node": 0,
                "sexe": "F" if rng.random() < FEMALE_SHARE_CASES else "M",
                "birth": birth,
                "affected": True,
                "ref_date": diagnosis_date(rng, birth, mean),
                "kin1": [],
                "kin2": [],
            }
        )
        family += 1

    people = pd.DataFrame(rows)
    people["family_size"] = people.groupby("family")["node"].transform("size")
    people["sporadic"] = (people["kin1"].str.len() + people["kin2"].str.len()) == 0
    ids = rng.choice(100_000, size=len(people), replace=False)
    people["PATIENT"] = [f"{i:05d}" for i in ids]
    index = people[people["node"] == 0].set_index("family")["PATIENT"]
    people["N°propositus"] = people["family"].map(index)
    people = people.sample(frac=1, random_state=rng.integers(2**32)).reset_index(
        drop=True
    )

    tree = pd.DataFrame(tree).astype({"father": "Int64", "mother": "Int64"})
    patient_of = people.set_index(["family", "node"])["PATIENT"]
    tree["PATIENT"] = tree.set_index(["family", "node"]).index.map(patient_of.get)
    return people, tree


# ---------------------------------------------------------------- individuals


def add_body(rng: np.random.Generator, df: pd.DataFrame) -> None:
    n = len(df)
    female = (df["sexe"] == "F").to_numpy()
    height = np.where(female, rng.normal(161.5, 6.3, n), rng.normal(174.5, 7.0, n))
    height = np.clip(height, 140, 200)
    # BMI is independent of height, so weight follows height; it grows a little with age
    bmi = np.exp(
        rng.normal(np.log(24.7) + 0.003 * (df["age"].to_numpy() - 50), 0.19, n)
    )
    df["taille (cm)"] = np.round(height).astype(int)
    df["poids (kg)"] = np.clip(np.round(bmi * (height / 100) ** 2), 40, 160).astype(int)


def add_hta(rng: np.random.Generator, df: pd.DataFrame) -> None:
    n = len(df)
    shares_ = {k: v / sum(HTA_COUNTS.values()) for k, v in HTA_COUNTS.items()}
    chronic_share = shares_["HTA traitée"] + shares_["HTA non traitée"]
    # the older, the more likely to be hypertensive
    score = 0.08 * df["age"].to_numpy() + rng.logistic(size=n)
    chronic = by_rank(score, np.arange(n)) >= n * (1 - chronic_share)
    treated = rng.random(n) < shares_["HTA traitée"] / chronic_share
    hta = np.where(chronic, np.where(treated, "HTA traitée", "HTA non traitée"), "Non")
    # pregnancy-induced hypertension: women only, mostly younger ones
    eligible = np.flatnonzero(
        ~chronic & (df["sexe"] == "F").to_numpy() & (df["age"] >= 20).to_numpy()
    )
    w = np.exp(-(df["age"].to_numpy()[eligible] - 35) / 15)
    pick = rng.choice(
        eligible,
        size=round(shares_["HTA gravidique"] * n),
        replace=False,
        p=w / w.sum(),
    )
    hta[pick] = "HTA gravidique"
    df["hypertension arterielle"] = hta


def lognormal_alcohol(row: pd.Series) -> tuple[float, float]:
    """(mu, sigma) of the drinkers' glasses per day, from mean, zero share and Q3."""
    p0 = row["pct_zero"] / 100
    q = (0.75 - p0) / (1 - p0)
    xq = max(row["Q3"] / 84, 0.1)  # one glass a day is 7 x 12 g a week
    mean = row["moyenne"] / (1 - p0) / 84
    z = NormalDist().inv_cdf(q)
    sigma = z + np.sqrt(z**2 + 2 * max(np.log(mean / xq), 0))
    return np.log(xq) - z * sigma, sigma


def heap_glasses(rng: np.random.Generator, glasses: np.ndarray) -> np.ndarray:
    """People answer in whole or half glasses, rarely more precisely."""
    u = rng.random(len(glasses))
    out = np.where(
        u < 0.6,
        np.maximum(np.round(glasses), 1),
        np.where(
            u < 0.9, np.maximum(np.round(glasses * 2) / 2, 0.5), np.round(glasses, 1)
        ),
    )
    return np.clip(np.maximum(out, 0.1), 0.1, 21)


def heap_packs(rng: np.random.Generator, packs: np.ndarray) -> np.ndarray:
    """Cigarettes a day rounded to 5 most of the time, 20 cigarettes a pack."""
    cigarettes = packs * 20
    cigarettes = np.where(
        rng.random(len(packs)) < 0.8, np.round(cigarettes / 5) * 5, np.round(cigarettes)
    )
    return np.clip(cigarettes, 1, 80) / 20


def add_habits(rng: np.random.Generator, df: pd.DataFrame) -> None:
    stats = pd.read_csv(SOURCE / "hta_numeric_stats.tsv", sep="\t").set_index(
        ["hta", "variable"]
    )
    n = len(df)
    alcohol = np.zeros(n)
    packs = np.zeros(n)
    duration = np.zeros(n)

    r = {
        k: 2 * np.sin(np.pi * v / 6) for k, v in SPEARMAN.items()
    }  # Spearman -> Pearson
    age_weight = 0.6  # years of smoking also follow age
    s = np.sqrt(1 - age_weight**2)
    corr = np.array(
        [
            [1, r["alcool", "paquets"], r["alcool", "annees"] / s],
            [r["alcool", "paquets"], 1, r["paquets", "annees"] / s],
            [r["alcool", "annees"] / s, r["paquets", "annees"] / s, 1],
        ]
    )
    chol = np.linalg.cholesky(corr)

    for group in HTA_COUNTS:
        members = np.flatnonzero((df["hypertension arterielle"] == group).to_numpy())
        ages = df["age"].to_numpy()[members]
        adult = ages >= ADULT

        a = stats.loc[(group, "alcool")]
        mu, sigma = lognormal_alcohol(a)
        drinks = adult & (rng.random(len(members)) >= a["pct_zero"] / 100)
        glasses = np.where(
            drinks, heap_glasses(rng, np.exp(rng.normal(mu, sigma, len(members)))), 0
        )
        values = np.round(glasses * 84, 1)

        p = stats.loc[(group, "paquets_jour")]
        smokes = (ages >= ADULT + 1) & (
            rng.random(len(members)) < p["N_renseignes"] / p["N_total"]
        )
        smokers = members[smokes]
        k = len(smokers)
        alcohol[members] = values
        if k == 0:
            continue

        latent = rng.standard_normal((k, 3)) @ chol.T
        latent[:, 2] = age_weight * zscore(ages[smokes]) + s * latent[:, 2]

        alcohol[smokers] = by_rank(latent[:, 0], values[smokes])

        # log-normal with the documented mean, its spread taken from the IQR
        spread = max(np.log(p["Q3"] / p["Q1"]) / 1.349, 0.25)
        draw = heap_packs(
            rng, np.exp(rng.normal(np.log(p["moyenne"]) - spread**2 / 2, spread, k))
        )
        packs[smokers] = by_rank(latent[:, 1], np.minimum(draw, 5))

        y = stats.loc[(group, "annees_tabac")]
        draw = np.clip(rng.normal(y["moyenne"], y["ecart_type"], k), 1, 60)
        draw = np.where(rng.random(k) < 0.5, np.round(draw / 5) * 5, np.round(draw))
        draw = by_rank(latent[:, 2], np.maximum(draw, 1))
        duration[smokers] = np.maximum(
            np.minimum(draw, np.floor(ages[smokes] - ADULT)), 1
        )

    df["quantite alcool par semaine (g)"] = alcohol
    df["nb de paquets/jour"] = packs
    df["duree en annees"] = duration.astype(int)
    df["nb de paquets/an"] = np.round(packs * duration, 2)


# ---------------------------------------------------------------- aneurysms


def fmt(dates: pd.Series) -> pd.Series:
    return pd.to_datetime(dates).dt.strftime("%d/%m/%Y")


def add_aneurysms(rng: np.random.Generator, df: pd.DataFrame) -> list[str]:
    n = len(df)
    affected = df["affected"].to_numpy()
    k = int(affected.sum())
    smoking = zscore(df["nb de paquets/an"].to_numpy())
    hta = (
        df["hypertension arterielle"]
        .isin(["HTA traitée", "HTA non traitée"])
        .to_numpy()
    )
    female = (df["sexe"] == "F").to_numpy()

    risk = 0.3 * smoking + 0.4 * hta + 0.2 * female + rng.standard_normal(n)
    counts = exact_sample(rng, ANEURYSM_COUNTS, k)
    counts[counts == 7] = rng.choice(
        [7, 8, 9], size=(counts == 7).sum(), p=[0.6, 0.3, 0.1]
    )
    count = np.zeros(n, dtype=int)
    count[affected] = by_rank(risk[affected], counts)
    df["nb d anevrismes"] = count

    diagnosis = df["ref_date"].where(df["affected"])
    df["date du 1er diagnostic"] = diagnosis
    ruptured = affected & (
        rng.random(n) < 1 / (1 + np.exp(-(-0.9 + 0.35 * smoking + 0.4 * hta)))
    )
    # mostly discovered at rupture, otherwise ruptured some time after
    delay = np.where(rng.random(n) < 0.8, 0, rng.exponential(2 * YEAR, n)).astype(int)
    rupture = diagnosis + pd.to_timedelta(delay, unit="D")
    rupture = rupture.where(rupture <= EXTRACTION, diagnosis)
    df["date de rupture"] = rupture.where(ruptured)

    columns = []
    blocks = {}
    for x in range(1, count.max() + 1):
        has = count >= x
        size = np.exp(rng.normal(np.log(5.5), 0.5, n)) * np.where(
            ruptured & (x == 1), 1.3, 1
        )
        rompu = ruptured & (x == 1)
        p_treat = np.where(rompu, 0.95, 0.6 if x == 1 else 0.45)
        days = np.where(rompu, rng.exponential(2, n), rng.exponential(120, n)).astype(
            int
        )
        date = df["date de rupture"].where(rompu, diagnosis) + pd.to_timedelta(
            days, unit="D"
        )
        treated = has & (rng.random(n) < p_treat) & (date <= EXTRACTION).to_numpy()
        second = treated & (rng.random(n) < 0.12)
        third = second & (rng.random(n) < 0.25)

        def yes(mask: np.ndarray, has: np.ndarray = has) -> np.ndarray:
            return np.where(has, np.where(mask, "Oui", "Non"), None)

        prefix = f"AIC {x} "
        block = {
            "Grand axe mm": np.where(has, np.round(np.clip(size, 1.5, 40), 1), np.nan),
            "Localisation": np.where(
                has,
                rng.choice(list(LOCATIONS), size=n, p=list(LOCATIONS.values())),
                None,
            ),
            "Rompu": yes(rompu),
            "Traité": yes(treated),
            "date de TTT": fmt(date.where(treated)),
            "TTT 1 (Oui/Non)": yes(treated),
            "TTT 2 (Oui/Non)": yes(second),
            "TTT 3 (Oui/Non)": yes(third),
        }
        for name, values in block.items():
            blocks[prefix + name] = values
            columns.append(prefix + name)
    for name, values in blocks.items():
        df[name] = values
    return columns


# ---------------------------------------------------------------- output


def relatives(df: pd.DataFrame, source: str, degree: str, n: int) -> list[str]:
    df[f"Nb apparentés atteints ({degree})"] = df[source].str.len()
    columns = [f"Nb apparentés atteints ({degree})"]
    for i in range(n):
        name = f"Apparenté atteint {i + 1} ({degree})"
        df[name] = df[source].map(lambda kin, i=i: kin[i] if i < len(kin) else None)
        columns.append(name)
    return columns


def build(out: Path, all_relatives: bool = False) -> None:
    rng = np.random.default_rng(20261019)
    df, tree = build_people(rng)
    df["age"] = (
        df["ref_date"] - df["birth"]
    ).dt.days / YEAR  # at diagnosis or inclusion

    add_body(rng, df)
    add_hta(rng, df)
    add_habits(rng, df)
    aic = add_aneurysms(rng, df)
    df["cas sporadique"] = np.where(df["sporadic"], "oui", "non")
    df["date de naissance"] = fmt(df["birth"])
    if all_relatives:
        first = relatives(df, "kin1", "1er degré", N_RELATIVE_COLUMNS)
        second = relatives(df, "kin2", "2ème degré ou plus", N_RELATIVE_COLUMNS)
    else:
        first = relatives(df, "kin1", "1er degré", N_RELATIVE_COLUMNS_ICAN)
        second = []

    columns = (
        [
            "PATIENT",
            "N°propositus",
            "sexe",
            "date de naissance",
            "poids (kg)",
            "taille (cm)",
            "cas sporadique",
        ]
        + first
        + second
        + [
            "quantite alcool par semaine (g)",
            "nb de paquets/jour",
            "duree en annees",
            "nb de paquets/an",
            "hypertension arterielle",
        ]
    )
    cohort = df[columns].copy()
    cohort["date du 1er diagnostic"] = fmt(df["date du 1er diagnostic"])
    cohort["date de rupture"] = fmt(df["date de rupture"])
    cohort["nb d anevrismes"] = df["nb d anevrismes"]
    cohort = pd.concat([cohort, df[aic]], axis=1)

    out.mkdir(parents=True, exist_ok=True)
    cohort.to_csv(out / "cohort_clean.csv", index=False)
    tree["birth"] = fmt(tree["birth"])
    tree.to_csv(out / "family_trees.csv", index=False)
    print(
        f"{len(df)} patients, {df['family'].nunique()} families, "
        f"{(df['family_size'] > 1).sum()} in a family of 2+, {len(tree)} people in pedigrees"
    )
    print(f"{out}: cohort_clean.csv {cohort.shape}, family_trees.csv {tree.shape}")
    print("compare with the exercise text: stats_data_curation.py")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("outdir", nargs="?", type=Path, default=SOURCE.parent / "data")
    parser.add_argument(
        "--all-relatives",
        action="store_true",
        help="15 relative columns per degree, and the second-degree relatives",
    )
    args = parser.parse_args()
    build(args.outdir, args.all_relatives)


if __name__ == "__main__":
    main()
