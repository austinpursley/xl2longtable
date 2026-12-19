# -*- coding: utf-8 -*-
"""
Created on Mon Dec 20 12:45:44 2021

Creates default LaTeX table config data for CSV files.
WARNING: This starts the configuration from scratch. If configuration files
         already exist, the script stops, so that hand-made changes are not
         lost. To add new tables to an existing configuration, use
         step2_update_config.py instead.
"""

import tools_latex as tlx
import os
import sys

# input for CSV file(s)
in_dir = "1_csv"
# output for configuration file(s)
out_dir = "2_config/"
config_fn = "config.json"
config_head_fn = "header_config.csv"
# set to True to replace existing configuration files (or run with --force)
overwrite = False

if os.path.exists(out_dir + config_fn) and not (overwrite or "--force" in sys.argv):
    sys.exit(out_dir + config_fn + " already exists. Run step2_update_config.py to "
             "bring it up to date, or run this script with --force to start over.")

# get list of CSV file names from directory name
csv_files = tlx.find_csv_files(in_dir)

# Create default configuration files based off of CSV files
config_tbls = tlx.config_csv_to_default(csv_files)

tlx.config_write(config_tbls, out_dir + config_fn, out_dir + config_head_fn)

print("Wrote default configuration for " + str(len(config_tbls)) + " table(s) to " + out_dir)
