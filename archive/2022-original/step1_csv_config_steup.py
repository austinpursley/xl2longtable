# -*- coding: utf-8 -*-
"""
Created on Mon Dec 20 12:45:44 2021

@author: (name removed)

Creates default LaTeX table config data for CSV files.
"""

import tools_latex as tlx
import glob

# input for CSV file(s)
in_dir = "1_csv"
# output for configuration file(s)
out_dir = "2_config/"
config_fn = "config.json"
config_head_fn = "header_config.csv"

# get list of CSV file names from directory name
csv_files = []           
file_search = "*.csv"
csv_files = glob.glob(in_dir + '/**/' + file_search, recursive = True)
csv_files = [f.replace("\\","/") for f in csv_files]
        
# Create default configuration files based off of CSV files   
# config_tbls = tlx.config_csv_to_default_file(csv_files, out_dir, 
#                                               config_fn = config_fn, 
#                                               config_header_fn=config_head_fn)

config_tbls = tlx.config_csv_to_default(csv_files)

tlx.config_write(config_tbls, out_dir + config_fn, out_dir + config_head_fn)
