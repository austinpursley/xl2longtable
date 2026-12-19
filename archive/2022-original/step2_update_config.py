# -*- coding: utf-8 -*-
"""
Created on Fri May 27 19:40:44 2022

@author: (name removed)

Updates configration data after CSV files have been updated.
Script will fill missing configuration data with default values.
"""

import tools_latex as tlx
import glob

# input list of CSV files
in_dir = "1_csv"
csv_files = []           
file_search = "*.csv"
csv_files = glob.glob(in_dir + '/**/' + file_search, recursive = True)
csv_files = [f.replace("\\","/") for f in csv_files]
# output configuration data
config_dir = "2_config/"
config_fn = config_dir + "config.json"
config_head_fn = config_dir + "header_config.csv"

config_tbls = tlx.config_read(config_fn)

config_tbls = tlx.config_csv_to_update_default(csv_files, config_tbls)

tlx.config_write(config_tbls, config_fn, config_head_fn)
