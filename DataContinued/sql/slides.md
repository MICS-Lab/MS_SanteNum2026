---
title: |
  SQL\
  Querying a hospital data warehouse
subtitle: "Digital Health, Mastère Spécialisé · 2026"
author: "Paul Dubois"
date: "Lecture and exercises"
---

# 1. Databases

## One table for everything?

![](img/flat_table.png)

::: notes
The first idea is often one big table, like a spreadsheet: one row per stay, with
everything about the patient and the unit on the same row.
Look at what it costs. MARTIN has three stays, so his name and birth date are written
three times; "Cardiologie" is written each time someone goes there. In the real file,
3562 patients have 4552 stays and 7476 unit movements: the same facts copied thousands
of times.
Copies drift apart. Someone corrects a typo in one row and not in the others, or types
the date again and gets it wrong: which birth date of MARTIN is true? The table cannot
tell. Changing a fact means finding every copy (and missing one), and a fact can only
exist when there is a row for it: a unit with no stay yet cannot be recorded at all.
:::

## Several tables, linked by keys

![](img/split_tables.png)

::: notes
The fix: one table per kind of thing, patients, stays, units, and each fact written in
exactly one place. A stay no longer copies the name and birth date of its patient: it
keeps only `PAT_ID`, a reference to the row of the patient. Same for the unit, with
`UF_CODE`.
Correct MARTIN's birth date once, in `T_PATIENT`, and all his stays see the correction,
because they only point to him. The tables are smaller, and a contradiction cannot
happen any more.
The price: to see a stay with the name of its patient, you have to put the tables back
together. That is exactly what a JOIN does, and why half of SQL is about joins.
This design rule has a name, normalisation: split the data so that every fact is
stored once. Hospital software and data warehouses are all built this way.
:::

## Tables, rows, keys

![](img/keys.png)

::: notes
A table has columns with a type, and rows. A primary key identifies one row: one
patient has one `PAT_ID`. A foreign key points to a row of another table: each stay
has the `PAT_ID` of its patient, each movement the `SEJ_NUM` of its stay.
One patient, many stays; one stay, many movements (the units the patient went
through). This is how all the files are built, and joins follow these arrows.
Note the NULL: an unknown sex is not 'U' or '', it is the absence of a value.
:::

## Opening the warehouse in DBeaver

1. Install **DBeaver Community** (dbeaver.io), free and open source
2. *Database*, *New Database Connection*, **SQLite**, then choose `sql/data/gam.sqlite` (accept the driver download)
3. Open an SQL editor on the connection (`Ctrl+]`)
4. Run the statement under the cursor: `Ctrl+Enter`; the whole script: `Alt+X`

::: notes
DBeaver is a database client: it connects to almost any database (SQLite, PostgreSQL,
Oracle, DuckDB...), shows the tables, and runs queries. The same skills transfer to
the client of any hospital.
Encourage students to open a few tables (double click, then the *Data* tab) before any
query: looking at ten rows answers half the questions about formats.
:::


# 2. Reading a table

## SELECT, FROM, WHERE

```sql
SELECT PAT_ID, PAT_NOM, PAT_DNAISS
FROM T_PATIENT
WHERE PAT_SEXE = 'F'
  AND PAT_DNAISS LIKE '%/1950'
ORDER BY PAT_NOM
LIMIT 10;
```

`count(*)` counts rows, `count(DISTINCT x)` distinct values.

::: notes
The skeleton of every query. `SELECT` the columns (`*` for all), `FROM` a table,
`WHERE` a condition on each row (`=`, `<>`, `<`, `IN (...)`, `BETWEEN`, `LIKE` with
`%` for any text and `_` for one character), `ORDER BY` to sort, `LIMIT` to keep the
first rows.
Text is between single quotes. SQL keywords are case insensitive; by convention they
are written in capitals.
Here `PAT_DNAISS` is text in `dd/mm/yyyy`, so `LIKE '%/1950'` finds a year. We come
back to dates at the end.
:::

## NULL is not a value

```sql
SELECT count(*) FROM T_PATIENT
WHERE PAT_SEXE = NULL;     -- always 0

SELECT count(*) FROM T_PATIENT
WHERE PAT_SEXE IS NULL;    -- the right way

SELECT count(*) FROM T_PATIENT
WHERE PAT_SEXE <> 'F';     -- NULLs left out
```


Any comparison with NULL is neither true nor false: the row is dropped.

::: notes
NULL means "unknown". Is an unknown sex equal to NULL? Unknown. Is it different from
'F'? Unknown too. WHERE keeps only the rows where the condition is true, so the NULLs
silently disappear from both `= 'F'` and `<> 'F'`.
`IS NULL`, `IS NOT NULL`, and `coalesce(x, 'unknown')` to replace them.
`count(*)` counts rows, `count(col)` counts the non NULL values of `col`, and `avg`,
`sum` ignore NULLs. This is behind several exercises.
:::

# 3. Aggregating

## GROUP BY

![](img/group_by.png)

::: notes
GROUP BY makes one group per distinct value, and the aggregate functions (`count`,
`sum`, `avg`, `min`, `max`) compute one value per group.
Every column of SELECT must be either in the GROUP BY or inside an aggregate. SQLite
is lenient and accepts other columns (it picks a value from one row of the group);
most databases refuse. Do not rely on it.
:::

## HAVING, and the most frequent value

```sql
-- care units with more than 500 movements
SELECT UF_CODE, count(*) AS n
FROM T_MOUVEMENT
GROUP BY UF_CODE
HAVING count(*) > 500
ORDER BY n DESC;
```


`WHERE` filters rows before the groups, `HAVING` filters the groups.

::: notes
ORDER BY can use the alias (`n`), because it runs after SELECT.
The "most frequent value" pattern is GROUP BY, ORDER BY count DESC, LIMIT 1. Ties
are a trap: LIMIT 1 hides a second value with the same count. Look at the first few
rows, not only the first one.
:::

# 4. Joining

## INNER JOIN and FULL OUTER JOIN

![](img/joins_inner_full.png)

::: notes
A join puts side by side the rows of two tables that satisfy the ON condition,
usually a foreign key equal to a primary key.
The example has two strays: patient 00000001 has no stay, and stay 000000012 points to
a patient 00009999 who is not in the patient table (in a real warehouse, a patient
deleted or merged in one program and not in the other).
The two extremes. INNER JOIN (or just JOIN) keeps only the pairs that match: both
strays disappear. FULL OUTER JOIN keeps everything: the matches, the patient without a
stay and the stay without a patient, with NULLs where the other side is missing. It is
the tool for comparing two sources ("which identifiers are in one program and not in
the other?").
A join can multiply rows: patient 00002244 has two stays, so appears twice. This is
why many questions need `count(DISTINCT ...)`.
:::

## RIGHT JOIN and LEFT JOIN

![](img/joins_right_left.png)

::: notes
Between the two extremes, keep the strays of one side only.
RIGHT JOIN keeps every row of the right table (the joined one): the stay of the unknown
patient is kept, with NULL for everything that comes from `patients`.
LEFT JOIN keeps every row of the left table (the one after FROM): the patient without a
stay is kept, with NULL for the stay. That is how you find what is missing, with
`WHERE s.SEJ_NUM IS NULL` ("patients without any stay").
A RIGHT JOIN is a LEFT JOIN with the two tables swapped, and most people write it that
way: LEFT JOIN is the one you will see everywhere.
SQLite accepts RIGHT and FULL OUTER JOIN since version 3.39 (2022). Older versions only
have INNER and LEFT, which is why older tutorials write a FULL JOIN as two LEFT JOINs
glued with UNION.
:::

## The order of the clauses
![](img/query_order.png)

::: notes
You write SELECT first, but the database reads FROM first: it takes the table, filters
the rows, makes the groups, filters the groups, and only then computes the columns of
SELECT.
This explains two classic errors: a column alias of SELECT cannot be used in WHERE
(it does not exist yet), and an aggregate such as `count(*)` cannot be in WHERE (the
groups do not exist yet): that is what HAVING is for.
:::

## The exercises

- Answer to each question is one number
- Make the query in DBeaver, then copy the number and the query


_(In the notebook: the number in the **Answer** cell, the query in the **SQL** cell below it)_

::: notes
The notebook is only a place to hand in: the work happens in DBeaver. Under each
question there are two cells: a Markdown cell where the number goes, after
**Answer:**, and an SQL cell where the query is pasted, as copied from DBeaver.
The SQL cells do not run in the notebook, and nothing checks the answers there: the
reference numbers and queries are in the solutions notebook.
Encourage students to save their DBeaver scripts too: a query that works is worth
keeping.
:::
