# -*- coding: utf-8 -*-
"""
Runs the Excel-to-LaTeX pipeline from the command line.

    python autotables.py all        the whole pipeline
    python autotables.py excel      step 0: Excel workbooks -> CSV files
    python autotables.py config     step 1/2: create or update the configuration
    python autotables.py widths     step 2: estimate column widths
    python autotables.py latex      step 3: CSV files + configuration -> LaTeX
    python autotables.py pdf        compile 3_latex/document.tex (needs LaTeX)

The step*.py scripts do the same things one at a time, and are the ones to
copy and edit if you want something different.
"""
import argparse
import os
import shutil
import subprocess
import sys

import tools_latex as tlx
import tools_xl as txl

DIR_XL_SEP = "00_excel_sep/"
DIR_XL = "01_excel/"
WB_COMBINED = DIR_XL + "combined_wb.xlsx"
DIR_CSV = "1_csv"
CONFIG_FN = "2_config/config.json"
CONFIG_HEAD_FN = "2_config/header_config.csv"
DIR_LATEX = "3_latex"

def do_excel(args):
    sheets = txl.combine_excel_wb(DIR_XL_SEP, combined_file_name=WB_COMBINED)
    csv_files = txl.xl_2_csv_dir(DIR_XL, DIR_CSV)
    print("excel:  " + str(len(sheets)) + " sheet(s) -> " + str(len(csv_files)) + " CSV file(s) in " + DIR_CSV)

def do_config(args):
    csv_files = tlx.find_csv_files(DIR_CSV)
    if not csv_files:
        sys.exit("No CSV files in " + DIR_CSV + ". Run 'python autotables.py excel' first.")
    if os.path.exists(CONFIG_FN) and not getattr(args, "reset", False):
        config_tbls = tlx.config_read(CONFIG_FN)
        before = set(config_tbls)
        config_tbls = tlx.config_csv_to_update_default(csv_files, config_tbls)
        added, removed = set(config_tbls) - before, before - set(config_tbls)
        print("config: kept existing configuration, " + str(len(added)) + " table(s) added, "
              + str(len(removed)) + " removed")
    else:
        config_tbls = tlx.config_csv_to_default(csv_files)
        print("config: wrote default configuration for " + str(len(config_tbls)) + " table(s)")
    tlx.config_write(config_tbls, CONFIG_FN, CONFIG_HEAD_FN)

def do_widths(args):
    config_tbls = tlx.set_auto_widths(tlx.config_read(CONFIG_FN))
    tlx.config_write(config_tbls, CONFIG_FN, CONFIG_HEAD_FN)
    print("widths: estimated column widths for " + str(len(config_tbls)) + " table(s)")

def do_latex(args):
    compact = not getattr(args, "portable", False)
    config_tbls = tlx.config_read(CONFIG_FN)
    lts = tlx.csv_2_longtable(config_tbls, compact_header=compact, col_type_shortcut=compact)
    files = tlx.write_longtable_files(lts, DIR_LATEX, portable=not compact)
    print("latex:  " + str(len(lts)) + " table(s) -> " + DIR_LATEX + "/ (" + str(len(files)) + " files)")

def do_pdf(args):
    engine = shutil.which("latexmk") or shutil.which("pdflatex")
    if not engine:
        sys.exit("pdf:    no LaTeX found on this computer (looked for latexmk and pdflatex).\n"
                 "        Install TeX Live or MiKTeX, or upload the files in " + DIR_LATEX + "/ to Overleaf.")
    if engine.endswith("latexmk"):
        cmds = [[engine, "-pdf", "-interaction=nonstopmode", "-halt-on-error", "document.tex"]]
    else:
        # longtable needs a second run to settle its column widths
        cmds = [[engine, "-interaction=nonstopmode", "-halt-on-error", "document.tex"]] * 2
    for cmd in cmds:
        result = subprocess.run(cmd, cwd=DIR_LATEX, capture_output=True, text=True)
        if result.returncode != 0:
            print(result.stdout[-3000:])
            sys.exit("pdf:    LaTeX stopped with an error. The end of its log is above, "
                     "the whole log is in " + DIR_LATEX + "/document.log")
    print("pdf:    wrote " + DIR_LATEX + "/document.pdf")

def do_all(args):
    do_excel(args)
    do_config(args)
    if getattr(args, "auto_widths", False):
        do_widths(args)
    do_latex(args)

def main(argv=None):
    parser = argparse.ArgumentParser(description="Excel workbooks to LaTeX longtables.")
    parser.add_argument("--dir", default=None,
                        help="project folder holding 00_excel_sep/, 1_csv/, ... (default: where this script is)")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("all", help="excel, config and latex, in that order")
    p.add_argument("--auto-widths", action="store_true", help="also estimate column widths (overwrites widths)")
    p.add_argument("--portable", action="store_true", help="LaTeX that needs standard packages only")
    p.add_argument("--reset", action="store_true", help="throw away the existing configuration")
    p.set_defaults(func=do_all)
    p = sub.add_parser("excel", help="combine the Excel workbooks and write CSV files")
    p.set_defaults(func=do_excel)
    p = sub.add_parser("config", help="create the configuration, or update it for new tables and columns")
    p.add_argument("--reset", action="store_true", help="throw away the existing configuration")
    p.set_defaults(func=do_config)
    p = sub.add_parser("widths", help="estimate column widths from the data (overwrites widths)")
    p.set_defaults(func=do_widths)
    p = sub.add_parser("latex", help="write the LaTeX files")
    p.add_argument("--portable", action="store_true", help="LaTeX that needs standard packages only")
    p.set_defaults(func=do_latex)
    p = sub.add_parser("pdf", help="compile 3_latex/document.tex to a PDF")
    p.set_defaults(func=do_pdf)
    args = parser.parse_args(argv)
    # every path in the configuration is relative to the project folder
    os.chdir(args.dir or os.path.dirname(os.path.abspath(__file__)))
    args.func(args)

if __name__ == "__main__":
    main()
