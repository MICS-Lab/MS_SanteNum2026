## Error types {.legend}

- **Format errors** (20 kinds): the value cannot be read as it is. Fix them first.
- **Logical errors** (11 kinds): the value reads, but contradicts the rest of the row or another row.
- **Dots, top right:** the files with the error: green `easy_logic`, blue `easy`, orange `hard_logic`, red `hard`.

## Format: date separator {errors="date_separator"}

- **What:** different separator
- **Examples:**
  - `20-01-1958`
  - `21.08.2001`
  - `06 11 1967`
- **Fix:** replace `-`, `.` and spaces with `/`

## Format: ISO date {errors="date_iso"}

- **What:** the year first, as in a database.
- **Examples:**
  - `1939-08-19`
  - `2023-11-08`
- **Fix:** parse a second time with the format `%Y-%m-%d`.

## Format: two-digit year {errors="two_digit_year"}

- **What:** the century is missing.
- **Examples:**
  - `22/10/43`
  - `24/08/11`
- **Fix:** pick the century that keeps the row plausible: dates in order, none after `31/12/2023`, patient aged 16 or more.

## Format: Excel serial date {errors="date_excel_serial"}

- **What:** a number of days, as Excel stores dates.
- **Examples:**
  - `37650`
  - `44938`
- **Fix:** `30/12/1899` + that many days: `37650` is `29/01/2003`.

## Format: month name {errors="date_month_name"}

- **What:** the month written in French.
- **Examples:**
  - `6 juillet 1995`
  - `27 mai 2022`
- **Fix:** map the French month names to `01` to `12`.

## Format: month and day swapped {errors="date_month_day_swap"}

- **What:** `MM/DD/YYYY`, as in the US.
- **Examples:**
  - `03/28/1993`
  - `08/20/1997`
- **Fix:** a "month" above 12 is the day: swap the two.

## Format: unit in the cell {errors="number_unit"}

- **What:** the unit typed with the number.
- **Examples:**
  - `55kgs`
  - `182 cm`
  - `9.9mm`
- **Fix:** keep the number, drop the unit, after checking it is the expected one.

## Format: approximation {errors="number_approx"}

- **What:** a word or a sign before the number.
- **Examples:**
  - `env. 158`
  - `environ 92`
  - `~185`
- **Fix:** drop the prefix, keep the number.

## Format: height in metres {errors="height_in_metres"}

:::::: {.columns}
::: {.column}
- **What:** metres in a column of centimetres.
- **Examples:**
  - `1.60`
  - `1.78`
- **Fix:** below 3, multiply by 100.
:::
::: {.column}
![](img/sol_height_metres.png)
:::
::::::

::: notes
In amber, the heights swapped with the weights: a logical error, seen in the same plot.
:::

## Format: weight in pounds {errors="weight_in_pounds"}

:::::: {.columns}
::: {.column}
- **What:** pounds, with the unit written.
- **Examples:**
  - `127.9 lbs`
  - `178.6 lbs`
- **Fix:** divide by 2.20462 and round: `127.9 lbs` is `58`.
:::
::: {.column}
![](img/sol_weight_pounds.png)
:::
::::::

::: notes
The weights in pounds overlap the valid weights: the plot alone does not find them, the
text "lbs" does. In amber, the weights swapped with the heights.
:::

## Format: cigarettes for packs {errors="packs_as_cigarettes"}

:::::: {.columns}
::: {.column}
- **What:** cigarettes a day in the packs a day column.
- **Examples:**
  - `20`
  - `15`
  - `25`
- **Fix:** divide by 20, and check against `nb de paquets/an`.
:::
::: {.column}
![](img/sol_packs_cigarettes.png)
:::
::::::

## Format: oui / non {errors="yes_no_variant"}

- **What:** another spelling of `oui` or `non`.
- **Examples:** 
  - `non` for `Non`
  - `ouI`
  - `n`
  - `1`
- **Fix:** lower case, then map to the spelling of the column: `Oui`/`Non`, or `oui`/`non` for `cas sporadique`.

## Format: sex {errors="sex_variant"}

- **What:** another spelling of `F` or `M`.
- **Examples:**
  - `femme` · `Fem` 
  - `Homme` · `H` · `masculin`
- **Fix:** map to `F` and `M`.

<!-- 
## Format: hypertension {errors="hta_variant"}

- **What:** another spelling of the HTA status.
- **Examples:**
  - `NON`· `Pas d'HTA`
  - `HTA tt` · `HTA de grossesse`
- **Fix:** map to `Non`, `HTA traitée`, `HTA non traitée` or `HTA gravidique`.

## Format: artery synonym {errors="location_synonym"}

- **What:** another name of the artery.
- **Examples:** `Acom` · `MCA` · `carotide` · `sylvienne`
- **Fix:** map to the abbreviations of the column: `AComA`, `ACM`, `ACI`...

## Format: kinship spelling {errors="kinship_variant"}

- **What:** capitals or missing accents.
- **Examples:** `FRERE` · `PÈRE` · `Fils`
- **Fix:** lower case, restore the accents: `frère`, `père`, `fils`.
-->

## Format: lost leading zeros {errors="id_leading_zero"}

- **What:** Excel read the identifier as a number.
- **Examples:**
  - `9230` for `09230`
  - `272` for `00272`
- **Fix:** pad with zeros to 5 digits.

## Format: lookalike letter {errors="id_lookalike"}

- **What:** a letter in place of the digit it looks like.
- **Examples:**
  - `5190I`
  - `8S949`
  - `B0902`
  - `6800Z`
- **Fix:** `O` and `o` → `0`, `l` and `I` → `1`, `Z` → `2`, `S` → `5`, `B` → `8`.

## Format: stray spaces {errors="whitespace"}

- **What:** leading, trailing, doubled or no-break spaces.
- **Examples:**
  - `0.0␣␣`
  - `AComA␣␣`
- **Fix:** replace the no-break spaces, then strip.

## Logical: weight and height swapped {errors="weight_height_swap"}

:::::: {.columns}
::: {.column}
- **Example:** 53963: 156 kg, 58 cm.
- **Detect:** weight above height.
- **Fix:** swap them.
:::
::: {.column}
![](img/sol_weight_height.png)
:::
::::::

## Logical: born after the diagnosis {errors="birth_diagnosis_swap"}

:::::: {.columns}
::: {.column}
- **Example:** 72215: born 19/11/2021, diagnosed 25/12/1979.
- **Detect:** negative age at diagnosis.
- **Fix:** swap the two dates.
:::
::: {.column}
![](img/sol_birth_diagnosis.png)
:::
::::::

## Logical: treated before the diagnosis {errors="diagnosis_treatment_swap"}

:::::: {.columns}
::: {.column}
- **Example:** 51901: diagnosed 08/03/2001, treated 06/03/2001.
- **Detect:** treatment date before the diagnosis.
- **Fix:** swap the two dates.
:::
::: {.column}
![](img/sol_diagnosis_treatment.png)
:::
::::::

## Logical: treatment flags that disagree {errors="treatment_flag_contradiction"}

:::::: {.columns}
::: {.column}
- **Example:** `Traité = Non`, but `TTT 1 = Oui` and a treatment date.
- **Detect:** Traité, TTT 1 and the date do not agree.
- **Fix:** majority vote of the three.
:::
::: {.column}
![](img/sol_treatment_flags.png)
:::
::::::

## Logical: fewer aneurysms than described {errors="aneurysm_count_too_low"}

:::::: {.columns}
::: {.column}
- **Example:** 3 aneurysms, but AIC 1 to 4 described.
- **Detect:** count below the AIC blocks filled in.
- **Fix:** use the number of blocks.
:::
::: {.column}
![](img/sol_aneurysm_count.png)
:::
::::::

## Logical: fewer relatives than listed {errors="relative_count_too_low"}

:::::: {.columns}
::: {.column}
- **Example:** 1 affected relative, but mère and sœur listed.
- **Detect:** count below the relatives listed.
- **Fix:** use the number listed.
:::
::: {.column}
![](img/sol_relative_count.png)
:::
::::::

::: notes
A count above the number listed is valid: only 3 relatives fit in the columns.
:::

## Logical: sporadic, but familial {errors="sporadic_flag_contradiction"}

:::::: {.columns}
::: {.column}
- **Example:** `sporadique = oui`, but the père is affected.
- **Detect:** oui with a relative listed, or relatives in the cohort.
- **Fix:** set it to non.
:::
::: {.column}
![](img/sol_sporadic.png)
:::
::::::

::: notes
A non without visible evidence is valid: the affected relative may be of the second
degree, which is not listed in this layout.
:::

## Logical: pack-years counted in cigarettes {errors="pack_years_inconsistent"}

:::::: {.columns}
::: {.column}
- **Example:** 1.75 packs a day for 36 years, 1260 pack-years.
- **Detect:** 20 times packs a day × years.
- **Fix:** recompute packs a day × years: 63.
:::
::: {.column}
![](img/sol_pack_years.png)
:::
::::::

<!-- 
## Logical: proband chains {errors="proband_chain"}

- **Example:** `05846` points to `14604`, a relative, whose own proband is `59149`.
- **Detect:** a proband who is not their own proband.
- **Fix:** follow the chain to the index case, after fixing the identifiers.

::: notes
Fix the identifiers first (zeros, lookalike letters), or the chain breaks: 59149's own
N°propositus is written S9149 in the hard file.
:::
-->

## Logical: proband chains {errors="proband_chain"}

![](img/sol_proband_chain.png)

## Logical: duplicate patients {errors="duplicate_exact duplicate_reformatted"}

![](img/sol_duplicates.png)

::: notes
Detect: PATIENT is not unique. drop_duplicates finds the exact copies, the reformatted
ones only once the formats are fixed. Fix: keep one row per patient.
:::
