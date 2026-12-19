# -*- coding: utf-8 -*-
"""
Created on Fri Jun  3 09:17:15 2022

Estimate ideal column widths based on table data.
WARNING: This will overwrite existing widths by default.
"""

import tools_latex as tlx

# input configuration data filename
config_dir = "2_config/"
config_fn = config_dir + "config.json"
config_head_fn = config_dir + "header_config.csv"

config_tbls = tlx.config_read(config_fn)

config_tbls = tlx.set_auto_widths(config_tbls)

tlx.config_write(config_tbls, config_fn, config_head_fn)

print("Estimated column widths for " + str(len(config_tbls)) + " table(s)")
