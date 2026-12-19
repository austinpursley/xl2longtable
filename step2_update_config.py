# -*- coding: utf-8 -*-
"""
Created on Fri May 27 19:40:44 2022

Updates configration data after CSV files have been updated.
Script will fill missing configuration data with default values.
Configuration that already exists is left as it is.
"""

import tools_latex as tlx

# input list of CSV files
in_dir = "1_csv"
csv_files = tlx.find_csv_files(in_dir)
# output configuration data
config_dir = "2_config/"
config_fn = config_dir + "config.json"
config_head_fn = config_dir + "header_config.csv"

config_tbls = tlx.config_read(config_fn)

config_tbls = tlx.config_csv_to_update_default(csv_files, config_tbls)

tlx.config_write(config_tbls, config_fn, config_head_fn)

print("Configuration now covers " + str(len(config_tbls)) + " table(s)")
