---
title: |
  Regular expressions\
  Searching free text
subtitle: "Digital Health, Mastère Spécialisé · 2026"
author: "Paul Dubois"
date: "Review and exercises"
---

## Most health data is text

- Discharge letters, operative reports, imaging reports, nurse notes
- Doses typed by hand: `1 g`, `1g`, `1000 mg`, `1,5 g`
- Dates in three formats in the same file...

A regular expression describes the **shape** of what you look for: "digits, maybe a comma and more digits, then a unit".

::: notes
In a hospital data warehouse, most of the information about a patient is in documents,
not in tables: the diagnosis is coded for billing, but the dose actually given, the
size of the tumour, the smoking history are in the text.
Regular expressions are the first tool to get structured values out of that text:
find, extract, validate, replace. They are also how you pseudonymise a note before it
leaves the hospital (last exercise).
They do not understand language: for "no sign of pneumonia", a regex finds
"pneumonia". Negation and context need NLP, which is another course.
:::

## The building blocks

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
This list is the whole syntax you need for the exercises. `^` inside a class means
"not"; `\w` is a word character (a letter, a digit or `_`).
Two traps from the start. The dot matches anything, so `12.5` also matches `12x5`:
write `12\.5`. And a quantifier applies to what is just before it: `ab+` is a then
one or more b, `(ab)+` is ab repeated.
In Python 3, `\w` and `\d` understand Unicode: `\w` matches `é`, which is what you want
in French text.
:::

## Reading a pattern

![](img/anatomy.png)

::: notes
Read a pattern left to right, piece by piece, as on the slide.
`\d+` one or more digits. `(,\d+)?` an optional group, a comma followed by digits: the
`?` applies to the whole group. `\s?` an optional space, because people type `40mg` as
often as `40 mg`. Then the unit, one among four.
Each pair of parentheses is a group, and `findall` returns the groups: here three per
match, `('1', '', 'g')`, the middle one being the decimal part. To get only the number
and the unit, write the inner group `(?:,\d+)`, a group that does not capture.
One more refinement for the exercises: `\b` at the end, so that `g` does not match the
start of a word such as `gélule`.
:::

## Greedy or lazy

![](img/greedy_lazy.png)

::: notes
One sentence, the same goal (the doses in parentheses), three patterns, three answers.
Greedy, `\(.*mg\)`: by default `*` and `+` take as many characters as they can while
the pattern still matches. The match starts at the first parenthesis and ends at the
**last** `mg)`, swallowing everything in between: one match, useless.
Lazy, `\(.*?mg\)`: `?` after the quantifier makes it take as few characters as
possible. But "as few as possible **while the whole pattern still matches**", not "never
cross a parenthesis": from the first parenthesis, `si douleur` does not end with `mg`,
so `.*?` keeps growing past the `)` until it reaches `mg)`. The first match is still
too long; the second, `(100 mg)`, is right.
Negated class, `\([^)]*mg\)`: "an opening parenthesis, anything but a closing one,
then `mg)`". It cannot cross a `)`, so the match from `(si douleur` fails and the engine
finds `(40 mg)` and `(100 mg)`: the right answer.
A second difference between the last two: `.` does not match a line break (unless
`re.DOTALL`), and `[^)]` does. On a note where a parenthesis spans two lines,
`\(.*?\)` finds nothing and `\([^)]*\)` finds it.
Rule of thumb: when you know which character ends the piece, write "anything but that
character".
:::

## In Python: the `re` module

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
`search` finds the first match anywhere and returns a Match object (`.group()`,
`.group(1)`, `.start()`), or None. `findall` returns every match: strings if the
pattern has no group, tuples if it has several. `finditer` gives the Match objects.
`sub` replaces, and the replacement can use the groups (`\1`, or a function).
`fullmatch` is the one to validate a format: `search` would accept "xxI10xx".
The `r` prefix: without it, Python reads `\b` as a backspace character before the regex
engine ever sees it. Flags: `re.IGNORECASE`, and `re.VERBOSE` to write a long
pattern on several lines with comments.
:::

## Named groups & Tips

```python
TA = r"TA (?P<sys>\d{2,3})/(?P<dia>\d{2,3})"
m = re.search(TA, "TA 140/77 mmHg")
m.group("sys"), m.group("dia")   # ('140', '77')
```


- Test on examples
- Build the pattern step by step
- Try it on **regex101.com**

::: notes
`(?P<name>...)` gives a group a name; it makes a long pattern readable and names the
columns of `str.extract` directly.
`str.extract` keeps the first match of each row, `str.extractall` every match (one row
per match, with a second index level). Rows without a match get NaN, which is how you
find the notes your pattern misses.

The workflow that works: write a simple pattern, extract, count the NaN, look at five
of them, extend the pattern, repeat. Never write the full pattern in one go.
regex101 also has a debugger and a list of tests; it is the fastest way to understand
a pattern found online (or written by an AI assistant).
:::
