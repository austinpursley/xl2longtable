# -*- coding: utf-8 -*-
"""
Created on Mon Feb 21 10:04:55 2022

Converts the CSV files into LaTeX longtables, using the configuration data.
Writes to the output directory:
    (1) each table in its own file
    (2) all_tables.tex, every table, to input into a document of your own
    (3) document.tex, a complete document that can be compiled as is
"""

import tools_latex as tlx

config_fn = "2_config/config.json"
out_dir = "3_latex"

# True:  short table code that needs autotables.sty (a copy is put in out_dir)
# False: long table code that needs standard LaTeX packages only
compact = True

config_tbls = tlx.config_read(config_fn)

# for fn, cfg in config_tbls.items():
#     config_tbls[fn].styler_head = [tlx.bold_styler_head]

lts = tlx.csv_2_longtable(config_tbls, compact_header=compact, col_type_shortcut=compact)

files = tlx.write_longtable_files(lts, out_dir, portable=not compact)

for f in files:
    print("Wrote " + f)
