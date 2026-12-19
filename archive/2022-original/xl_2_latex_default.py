# -*- coding: utf-8 -*-
"""
Created on Fri Jun  3 09:53:58 2022

@author: (name removed)
"""

import tools_latex as tlx

xl_in = "01_excel/combined_wb.xlsx"
file_out = "3_latex/xl_2_latex_test.txt"

default_header_config = {"default" : 
                             {"width_body" : "5.0em",
                            "width_head" : "", 
                            "halign_body" :  "c",
                            "halign_head" : "",
                            "valign_body" : "m",
                            "valign_head" : "",
                            "multicol_head" : 1, 
                            "vline" : "|",
                            "rotation_head" : 90,
                            "hpad_head" : "0em",
                            "vpad_head" : "1em"},
                         
                         "Column 4" : 
                             {"rotation_head" : 0}
                         }
default_config = {"label" : "label",
              "caption" : "caption",
               "color" : {},
               "color_remove_text" : {"Hello World" : "blue"},
              "tabcolsep" : "6pt",
              "landscape" : False,
              "font_size" : "normalsize",
              "config_header" : default_header_config}

tlx.xl_2_longtable_file(xl_in,file_out, config=default_config, 
                                autowidth=True)
