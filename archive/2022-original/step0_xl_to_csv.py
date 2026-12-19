# -*- coding: utf-8 -*-
"""
Created on Thu Aug 12 12:26:00 2021

@author: (name removed)

This script will: (1) Combine Excel workbooks into one file
                  (2) Convert that combined workbook into CSV file(s)
"""

import tools_xl as txl

# input directoy names of Excel workbook and file name of combined workbook
in_dir_sep = "00_excel_sep/"
dir_comb = "01_excel/"
wb_comb_fn = dir_comb + "combined_wb.xlsx"

# output directory of CSV files
out_dir = '1_csv'

txl.combine_excel_wb(in_dir_sep,combined_file_name=wb_comb_fn)
txl.xl_2_csv_dir(dir_comb, out_dir)
