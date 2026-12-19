# Project history: what this is, and where it stopped

*Written 2026-12-18 by Claude (Fable 5.2), from reading the folder exactly as it was
found. Nothing here comes from memory or from asking Austin; every claim is backed by a
file, a timestamp, or a command that was run. Where something is an inference, it says so.*

The original is preserved in [`archive/2022-original/`](../archive/2022-original/),
with checksums in [`archive/2022-original.sha256`](../archive/2022-original.sha256).
Three things in it were redacted at Austin's request before publishing: the author
name in the file headers; the name of a private document class, which appears
here as `myreportclass`; and the personal details Excel had stored inside the
three workbooks (author, the folder they were last saved to, printer settings).
The workbooks were re-saved to remove those, with their cell contents and their
created and modified dates checked to be unchanged. Nothing else was changed.

---

## 1. What the project is

**latex-py-auto-tables** (renamed **xl2longtable** in December 2026, after it was
finished) turns Excel spreadsheets into LaTeX `longtable` code, so that
tables in a LaTeX document can be maintained in Excel instead of typed by hand.

The module's own first line describes it best:

> *"A naive attempt at LaTeX table automation."*

The idea is a four-stage pipeline, and the folder names are numbered to match it:

```
00_excel_sep/   several Excel workbooks
      │  step0  combine them into one workbook, one sheet per workbook
      ▼
01_excel/       one combined workbook
      │  step0  write each sheet out as a CSV
      ▼
1_csv/          one CSV per table  ← the "source of truth" for table content
      │  step1  generate default formatting config for every table
      ▼
2_config/       config.json (per table) + header_config.csv (per column)
      │  step2  hand-edit the config; optionally auto-estimate column widths
      │  step3  CSV + config → LaTeX
      ▼
3_latex/        longtable code, ready to \input into a document
```

The design choice that makes it more than a one-liner around `DataFrame.to_latex()` is
the **middle stage**. Content (CSV) and formatting (config) are kept in separate files,
so you can regenerate the tables whenever the spreadsheet changes without losing the
formatting decisions you made by hand: column widths, alignment, rotated headers,
captions, landscape pages, font size.

The formatting config is deliberately spreadsheet-shaped too. Per-column settings live
in `header_config.csv`, which you can open in Excel and edit as a grid:

| col_name | width_body | halign_body | valign_body | multicol_head | vline | rotated |
|---|---|---|---|---|---|---|
| default | 5.0em | c | m | 1 | \| | FALSE |
| Column 1 | 0.8em | c | m | 1 | \| | TRUE |
| Column 4 | 13.5em | c | m | 1 | \| | FALSE |

### Who it was for

*Confirmed by Austin on 2026-12-19; the first version of this section was my
inference from the code.*

It was built at work, for long technical documents written in LaTeX: mostly test
plans and test reports. Those documents had to use a particular house table style,
fully ruled with a shaded header row, and that requirement is partly where the
project came from. In Austin's words it was "a messy problem to simplify", because
the style was "something more you would want out of an Excel sheet or data
visualizer, not a report". Given the choice he would have used `booktabs`.

That explains the shape of the code. The tables were going to look like
spreadsheets whatever happened, so the tool lets them *be* spreadsheets and
generates the heavy LaTeX that the style demands.

The style lived in a private document class. `step3_csv_to_latex.py` wraps its
output in `\documentclass[class=myreportclass, ...]{standalone}` (the real class name is
redacted), and the generated
tables call macros (`\CM`, `\lthc`, `\ltHeadFoot`, `\rcmd`, `\cwA`…) that are not
standard LaTeX and are not defined anywhere in this folder. They lived in that class
file. The Python only records them as comments, under headings like
*"Should be defined in ur LaTex code, class file, w/e"*. Austin no longer has the
class file, so those comments are the only surviving record of it, and
`latex/autotables.sty` is a reconstruction from them.

It was written in Spyder (confirmed), probably on Windows (as he remembers it). The
`# -*- coding: utf-8 -*-` / `Created on … / @author:` file headers are Spyder's
default template, and the code normalises Windows path separators
(`f.replace("\\","/")`) throughout.

---

## 2. The project as found, in detail

20 files, 1,374 lines of Python.

### Files

| File | Lines | Header date | What it does |
|---|---:|---|---|
| `tools_xl.py` | 95 | 2021-06-18 | Excel helpers: combine workbooks, convert workbook sheets to CSV |
| `step0_xl_to_csv.py` | 22 | 2021-08-12 | Runs the two Excel helpers |
| `step1_csv_config_steup.py` | 33 | 2021-12-20 | Creates default config for every CSV (filename has a typo: *steup*) |
| `step3_csv_to_latex.py` | 47 | 2022-02-21 | CSV + config → one combined LaTeX file |
| `step2_update_config.py` | 29 | 2022-05-27 | Re-syncs config after CSVs are added or removed |
| `step2_auto_widths.py` | 22 | 2022-06-03 | Estimates column widths from the data |
| `xl_2_latex_default.py` | 39 | 2022-06-03 | A shortcut: Excel straight to LaTeX with default formatting |
| `latex_tools.py` | 1,087 | (none) | The library. 31 functions/methods, 2 classes |

### The library (`latex_tools.py`)

- **`TableConfig`** – per-table settings: `label`, `caption`, `tabcolsep`, `landscape`,
  `font_size`, plus `styler` / `styler_head` (lists of Python callables) and
  `config_header` (per-column settings, or the filename of a CSV holding them).
- **`TableColumnConfig`** – per-column settings: `width_body`, `width_head`,
  `halign_body`, `halign_head`, `valign_body`, `valign_head`, `multicol_head`, `vline`,
  `rotated`. It turns alignment + width into a column type such as `\CM{5.0em}`
  (**C**entred, **M**iddle) – nine shortcuts, `\LP` … `\RB`, or the long-hand
  `>{\centering\arraybackslash}m{5.0em}`.
- **A small styling system** – `apply_command(df, cmd, cond, rows, cols)` applies a
  function to selected cells, with ready-made lambdas for `bold`, `rotate`,
  `color_cell` and `row_color`.
- **Two header generators.**
  `build_lt_header` writes the full, standard longtable header (first head, continued
  head, foot, last foot) – about 20 lines of LaTeX per table.
  `build_lt_header_compact` writes the same thing in about 8 lines by leaning on class
  macros: `\ltHeadFoot{\colNum}{…}` for the whole head/foot block, `\lthc` for a bold
  header cell, and `\rcmd{\cwA}{0.8em}` so every column width is defined exactly once
  at the top of the table. This compact form is clearly the later, preferred design.
- **`build_lt_body`** – rows to LaTeX, with three "magic cell" values for escaping the
  grid: `STOP` (ignore the rest of the sheet), `SKIPSKIP` (emit no cell here, for
  multi-column cells), `CMDCMDCMD` (this row is a raw LaTeX command, not a table row).
- **`text_to_latex`** – escapes `%`, `&`, `_`, converts `μ` and `Δ`, turns newlines
  into `\newline`. Its docstring: *"Not comprehensive. Only updating as needed."*
- **Config I/O** – `config_read`, `config_write`, `config_csv_to_default`,
  `config_csv_to_update_default`.
- **Auto widths** – `auto_width` guesses a column width in `em` from character and word
  counts (0.5em per character, sized to the longest single word once a cell is longer
  than 10 characters, so that long cells wrap).
- **Excel shortcuts** – `xl_2_longtable`, `xl_2_longtable_file`,
  `xl_2_longtable_multifiles`.

### Timeline, reconstructed

| Date | Evidence | Event |
|---|---|---|
| 2021-06-18 | `tools_xl.py` header | Project starts with the Excel helpers |
| 2021-08-12 | `step0` header | Pipeline scripts begin |
| 2021-12-20 | `step1` header | Config stage added |
| 2021-12-28 | workbook metadata | Test workbooks `test_wb1/2.xlsx` created |
| 2022-02-21 | `step3` header; workbooks last modified | End-to-end LaTeX generation |
| 2022-05-27 | `step2_update_config` header | Config re-sync |
| 2022-06-03 | two script headers; `combined_wb.xlsx` saved 20:47 UTC | **Last working day.** Auto-widths and the Excel-direct shortcut are both started |
| 2022-06-10 | every file's modified time | Last time the files were touched (a copy or sync, a week later) |
| 2022-11-30 | — | ChatGPT is released. The project has been still for six months |
| 2024-07-13 | folder modified times | Folder moved into `000 - on hold/` |
| 2026-12-18 | this document | Picked back up |

About a year of occasional work, in bursts, alongside a day job. The gaps between
header dates (two months, four months, two months, three months) say this was a
tool sharpened whenever a document was due.

### Three generations of output are fossilised in the folder

1. `3_latex/combined_wb_test_wb1.txt` – the **oldest** format: the full 40-line
   header, bold via `\textbf`, and placeholder `\caption{caption}` / `\label{label}`.
2. `3_latex/xl_2_latex_test.txt` – the **compact** format, but with column widths
   written twice and disagreeing: `\rcmd{\cwD}{13.5em}` is defined and then the table
   uses a literal `\CM{5.0em}` instead of `\CM{\cwD}`. A snapshot of a bug mid-fix.
3. `combined_latex.txt` – the **latest** format: compact header, widths referenced by
   macro, rotated header on column 1, real captions and labels.

---

## 3. How far it had got

Closer than it looked. I ran every script in a scratch copy, first exactly as found and
then with one file renamed.

### Exactly as found (Python 3.12, pandas 3.1)

| Script | Result |
|---|---|
| `step0_xl_to_csv.py` | ✗ `AttributeError: 'OpenpyxlWriter' object has no attribute 'save'` |
| `step1_csv_config_steup.py` | ✗ `ModuleNotFoundError: No module named 'tools_latex'` |
| `step2_update_config.py` | ✗ same |
| `step2_auto_widths.py` | ✗ same |
| `step3_csv_to_latex.py` | ✗ same |
| `xl_2_latex_default.py` | ✗ same |

**Nothing ran.** Five of the six scripts `import tools_latex`, but the file on disk is
called `latex_tools.py`. The project was frozen in the middle of a rename (the
direction is clear: `tools_xl.py` already has the new-style name).

### After renaming that one file

| Script | Result |
|---|---|
| `step1`, `step2_update_config`, `step2_auto_widths` | ✓ run |
| `step3_csv_to_latex.py` | ✓ runs, and **reproduces the 2022 `combined_latex.txt` character for character** |
| `step0_xl_to_csv.py` | ✗ still fails – `ExcelWriter.save()` was removed in pandas 2.0 (2023). It worked when it was written; the world moved |
| `xl_2_latex_default.py` | ✗ `AttributeError: 'bool' object has no attribute 'upper'` |

So the honest status in June 2022 was: **the core idea worked end to end** on the test
data, and the project stopped at the edges.

### What was finished

- The content/formatting split and the numbered pipeline.
- Both header generators, for the test data.
- Config round-tripping between JSON and an Excel-editable CSV.
- Rotated header cells, per-column widths and alignment, multi-column headers.
- A first version of auto-widths.

### What was not

**A. Things in mid-flight on the last day**

1. **The module rename** – described above.
2. **A config redesign, visible only in `xl_2_latex_default.py`.** That script passes
   settings the library has never heard of: `rotation_head: 90` (an angle, replacing
   the true/false `rotated`), `hpad_head`, `vpad_head`, and at table level `color` and
   `color_remove_text: {"Hello World": "blue"}`. It is a sketch of the next version of
   the config, written as if the library already supported it. The library silently
   drops all of it: `config_df_to_default(df, config, autowidth)` accepts `config` and
   never reads it.
3. **Auto-widths.** A `todo` in the code admits the no-config case "doesn't work". It
   also has a quieter flaw: column settings are shared between tables by column *name*,
   and when the widths are saved the last table wins. In the sample data, `Column 5`
   and `Column 6` are never estimated at all: they stay at the 5.0em default because
   the last table processed doesn't have those columns and its untouched copy of the
   settings is the one that gets written.

**B. The missing half: the LaTeX side**

4. **None of the output compiles without a class file that isn't here.** Ten macros and
   nine column types are assumed. For anyone but the author, on the original machine,
   the output was unusable. This is the single biggest gap between "works for me" and
   "finished".
5. `landscape` emits `\begin{rotatepage}`, also undefined here.

**C. Latent bugs** (none triggered by the three tiny test tables)

6. `text_to_latex`: a non-ASCII character was lost in some editor round-trip, leaving
   `if "" in text:` (always true, by luck harmless). `Δ` maps to `\delta`, the
   lower-case letter. `#`, `$`, `^`, `~`, `{`, `}` and `\` are not handled, and text
   that is already escaped (`\%`) gets escaped twice – the commented-out attempts
   above that line show this was a known annoyance.
7. `df_clean_for_longtable`: the loop that escapes column names restarts from the
   original data on every pass, so only the last column is renamed and the preceding
   "drop empty rows and columns" step is thrown away.
8. `build_lt_body`: once one `CMDCMDCMD` row is seen, every later row loses its
   `\\ \hline`. A `SKIPSKIP` in the first column produces a stray `&`.
9. `build_lt_header_compact` overwrites the config it is given (replacing real widths
   with `\cwA`), so building the same table twice gives a different answer the second
   time. It also only has 26 letters, so a 27-column table crashes.
10. `apply_command` filters columns against the row index, so `cols=[…]` selects
    nothing; and it uses `DataFrame.applymap`, removed in pandas 3.
11. `config_csv_to_update_default` raises `KeyError` on exactly the case it exists
    for (a newly added CSV), and resets every caption and label you edited by hand.
12. `rotated` is a string (`"TRUE"`) when read from CSV and a boolean when created in
    code; the code calls `.upper()` on it either way. That is the crash in
    `xl_2_latex_default.py`.
13. `tools_xl.combine_excel_wb` names each output sheet after its workbook, so a
    workbook with two sheets keeps only the second. `xl_2_csv_dir` crashes on a file
    with no extension.
14. `step3` writes to `combined latex code.txt`; the output that is actually in the
    folder is `combined_latex.txt`. Another rename in progress.

**D. Everything around the code**

15. No README, no usage notes, no requirements file, no tests, no version control.
    The only documentation is the docstrings (which, to be fair, are thorough).
16. Test data is three tables of "Hello World". Nothing exercises a long table, a
    special character, a number, a blank cell, landscape, or any of the magic cells.

### Why it stopped

**My guess, written before asking:** the tool had reached the point where it did
its job for the author, on the author's machine, with the author's class file. Every
remaining item was either polish for *other* users (docs, a preamble, tests) or a
refactor whose payoff was tidiness. That is the classic place for a personal tool to
go quiet, and June 3rd 2022 has the look of an evening where a redesign was started
and real life resumed the next morning.

**What Austin says (2026-12-19):** partly right, for a different reason. He did
stop at the polish, but the polish was the point: he wanted to tidy it up and
write a post about it, and never did. As far as he remembers, another Python +
LaTeX project caught his attention. The June 3rd date matches his memory of the
timeline.

So the project was not abandoned as finished-enough. It was waiting to be written
up. Four and a half years later the write-up is the thing that got it finished.

**The `[H]`.** I had guessed the `[H]` on every `\begin{longtable}` was habit,
since `longtable` ignores it. Austin thinks he remembers finding that out himself:
it came from the way a senior colleague's tables had been copied and pasted, and
it stayed. It is still in the output, because removing it would break the
character-for-character regression test, and now also because it is a fossil
worth keeping.
