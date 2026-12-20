# xl2longtable

*"A naive attempt at LaTeX table automation."*

Keep your tables in Excel. Get LaTeX `longtable` code out, with the formatting
(widths, alignment, rotated headers, colours, captions) kept in separate files, so
you can regenerate the tables every time the spreadsheet changes without redoing
the formatting by hand.

![A generated table with rotated headers, coloured cells and group rows](docs/images/sample-page-4.png)

Started in 2021 as `latex-py-auto-tables`, put on hold in 2022, finished and
renamed in December 2026 by an AI.
[The project page](https://earth2austin.com/projects/xl2longtable.html) tells the story;
the working notes behind it are in [`docs/`](docs/).

## Quick start

```bash
pip install -r requirements.txt
```

```bash
python autotables.py all
```

That reads the sample workbooks in `00_excel_sep/` and writes LaTeX to `3_latex/`.
If you have LaTeX installed, make the PDF:

```bash
python autotables.py pdf
```

No LaTeX? Upload everything in `3_latex/` to Overleaf and compile `document.tex`.
A compiled copy is already there: [`3_latex/document.pdf`](3_latex/document.pdf).

## How it works

```
00_excel_sep/   your Excel workbooks
      │  excel    combine into one workbook, one sheet per table
      ▼
01_excel/       combined_wb.xlsx
      │  excel    one CSV per sheet
      ▼
1_csv/          the table content
      │  config   default formatting for every table and column
      ▼
2_config/       config.json + header_config.csv   ← you edit these
      │  latex
      ▼
3_latex/        one .tex per table, all_tables.tex, document.tex, autotables.sty
```

Content lives in `1_csv/`, formatting lives in `2_config/`. Re-running the pipeline
replaces the content and keeps your formatting.

| Command | Does | Step script |
|---|---|---|
| `python autotables.py excel` | Excel → CSV | `step0_xl_to_csv.py` |
| `python autotables.py config` | Creates the config, or adds new tables and columns to it. Never touches what you have set | `step1_csv_config_setup.py`, `step2_update_config.py` |
| `python autotables.py widths` | Estimates column widths from the data. **Overwrites widths** | `step2_auto_widths.py` |
| `python autotables.py latex` | CSV + config → LaTeX | `step3_csv_to_latex.py` |
| `python autotables.py pdf` | Compiles `3_latex/document.tex` | |
| `python autotables.py all` | `excel`, `config`, `latex` | |

Useful options: `all --auto-widths`, `all --reset` (start the config over),
`latex --portable` (see below), `--dir some/folder` (work in another folder).

The usual routine for a new set of tables:

1. Put workbooks in `00_excel_sep/`. First row of each sheet is the header.
2. `python autotables.py all --auto-widths`
3. Look at the PDF. Edit `2_config/`. `python autotables.py latex`. Repeat.
4. `\input{all_tables.tex}` (or one table's file) in your own document, with
   `\usepackage{autotables}` in the preamble and `autotables.sty` next to it.

## Formatting

### Per table: `2_config/config.json`

| Option | Default | Meaning |
|---|---|---|
| `label` | `tab:<file name>` | `\label` of the table |
| `caption` | `caption for <file name>` | `\caption` of the table |
| `landscape` | `false` | Put the table on a landscape page |
| `font_size` | `normalsize` | Any LaTeX size: `small`, `footnotesize`, … |
| `tabcolsep` | `6pt` | Space either side of every column. Lower it to fit more in |
| `escape` | `full` | How cell text is made safe for LaTeX. `full`: cells are plain text, everything prints as written. `basic`: cells may contain LaTeX (`\textbf{…}`, `$x^2$`); only `% & _ #` are escaped. `none`: cells are LaTeX |
| `color` | `{}` | Cell text → colour, e.g. `{"PASS": "green!20"}`. Any [xcolor](https://ctan.org/pkg/xcolor) colour |
| `color_remove_text` | `{}` | Same, but the text is removed, leaving a block of colour |
| `column_overrides` | `{}` | Column options for this table only, e.g. `{"Notes": {"width_body": "8em"}}` |
| `float_format` | `{:.2f}` | Format of decimal numbers when reading straight from Excel (see `xl_2_latex_default.py`) |
| `config_header` | `2_config/header_config.csv` | Where the column options are |

### Per column: `2_config/header_config.csv`

Open it in Excel. One row per column name. **Columns are shared by name**: set
`Qty` once and every table with a `Qty` column follows. Use `column_overrides` for
the exceptions. The `default` row sets the options of columns added later, and a
blank width, alignment, rotation or padding means "same as `default`".

| Option | Default | Meaning |
|---|---|---|
| `width_body` | `5.0em` | Column width |
| `halign_body` | `c` | `l`, `c` or `r` |
| `valign_body` | `m` | `m` middle, `p` or `b` |
| `width_head`, `halign_head`, `valign_head` | blank | The same for the header cell, if it should differ |
| `rotation_head` | `0` | Rotate the header text. `90` reads bottom to top |
| `hpad_head`, `vpad_head` | `0em`, `0.5em` | Padding around a rotated header |
| `multicol_head` | `1` | Number of columns the header spans |
| `vline` | `\|` | Line to the right of the column. Blank for none |

### In the spreadsheet itself

- **A header over several columns:** name the extra columns `Delete`
  (`Delete.1`, `Delete.2` … for more). The header before them spans them, and its
  width is worked out for you.
- **`STOP`** in a cell: that row and everything below it is ignored. Keep notes
  under your table.
- **`CMDCMDCMD`** in a cell: the row is a LaTeX command, not a table row. Whatever is
  in the cells before it is written as it is. Use it for group headings:
  `\multicolumn{6}{|l|}{\textbf{Group 1}} \\ \hline` in the first cell,
  `CMDCMDCMD` in the second.
- **`SKIPSKIP`** in a cell: no cell is written. Put it next to a cell holding a
  `\multicolumn`, so the row still adds up.
- A cell holding only `-` or a space counts as blank.
- A line break inside a cell becomes a line break in the table.

## The LaTeX side

The generated code is short because it leans on `latex/autotables.sty`, which
defines the column types (`\CM{5em}` = **C**entred, **M**iddle; nine of them, `\LP`
to `\RB`) and the header commands (`\ltHeadFoot`, `\lthc`, `\lthcRot`,
`\lthcMulti`, `\rcmd`). It loads `array`, `longtable`, `xcolor`, `colortbl`,
`graphicx` and `pdflscape`. A copy is written next to the output.

If you would rather not carry a `.sty` file around, `python autotables.py latex
--portable` writes the same tables in long-hand, needing only those standard
packages.

## From Python

```python
import pandas as pd
import tools_latex as tlx

df = pd.DataFrame({"Test": ["T-01", "T-02"], "Result": ["PASS", "FAIL"]})
print(tlx.build_longtable(df, {"caption": "Results", "label": "tab:res",
                               "color": {"PASS": "green!20", "FAIL": "red!30"}}))
```

`xl_2_latex_default.py` shows the other shortcut: a workbook straight to LaTeX,
no CSV or config files. For styling by rule (bold every value over a limit, say),
see `TableConfig.styler` and `apply_command` in `tools_latex.py`.

## Limits

- Formatting in Excel (bold, colours, merged cells, number formats) is not read.
  Only cell values are. A number shows as Excel stores it, so type `42.50` as text
  if the trailing zero matters.
- Estimated widths are a starting point. They know nothing about your font.
- `STOP`, `SKIPSKIP` and `CMDCMDCMD` cannot be used as ordinary cell text.
- One style of table: ruled, grey header row, `longtable`.

## Tests

```bash
pip install -r requirements-dev.txt
```

```bash
python -m pytest
```

63 tests. Six of them compile the output with `pdflatex` and are skipped if it is
not installed. One checks that today's code still reproduces the LaTeX the 2022
code wrote, character for character.

## What's in the folder

| | |
|---|---|
| `autotables.py` | Command line runner |
| `step*.py`, `xl_2_latex_default.py` | The same steps as small scripts to copy and edit |
| `tools_latex.py` | The library: config, widths, LaTeX generation |
| `tools_xl.py` | Excel helpers |
| `latex/autotables.sty` | LaTeX macros the output uses |
| `examples/make_sample_workbooks.py` | Recreates two of the sample workbooks |
| `tests/` | Test suite |
| `docs/` | History of the project and the story of finishing it |
| `archive/2022-original/` | The project as it was when it went on hold (author name and one class name redacted) |

## License

[MIT](LICENSE)
