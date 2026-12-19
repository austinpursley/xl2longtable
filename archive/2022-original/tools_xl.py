# -*- coding: utf-8 -*-
"""
Created on Fri Jun 18 08:31:27 2021

@author: (name removed)
"""

import os
import pandas as pd

def xl_2_csv_dir(in_dir, out_dir, xl_ext=['xlsx', 'xls', 'xlsm']):
    """
    Converts Excel files in a directory into CSV files

    Parameters
    ----------
    in_dir : str
        Name of the directory wtih Excel files.
    out_dir : str
        Name of the directory to write CSV files
    xl_ext : str, optional
        List of Excel file extensions. The default is ['xlsx', 'xls', 'xlsm'].

    Returns
    -------
    None.

    """
    print('NOTE: Should always check generated CSVs. Compare them to source Excel files to make sure have expected results.')
    # get list of Excel files in Directory
    excel_files = []
    for root, dirs, files in os.walk(in_dir):
        for fn in files:
            fn_split = fn.split('.')
            is_excel = fn.split('.')[1] in xl_ext
            if (len(fn_split) > 1) and is_excel:
                excel_files.append(os.path.join(root,fn))               
    # convert Excel files to CSVs
    for f in excel_files:
        xl_2_csv(f, out_dir)
 
def xl_2_csv(in_excel, out_dir):
    """
    Converts Excel file into CSV files

    Parameters
    ----------
    in_dir : str
        Name of the Excel file.
    out_dir : str
        Name of the directory to write CSV files

    Returns
    -------
    None.

    """
    fn = os.path.basename(in_excel).split('.')[0]
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
    xl_sht_dict = pd.read_excel(in_excel, sheet_name=None, keep_default_na=False)
    for sheet_name, sheet_df in xl_sht_dict.items() :
        sheet_df.to_csv(out_dir + "/" + fn + "_" + sheet_name  + '.csv', index=False)           
 
def combine_excel_wb(in_dir="", combined_file_name="combined_file.xlsx", xl_ext=('xlsx', 'xls', 'xlsm')):
    """
    Combines Excel workbooks into one workbook.

    Parameters
    ----------
    in_dir : str, optional
        Directory with Workbooks want to combine. The default is "".
    combined_file_name : str, optional
        Name of output file. The default is "combined_file.xlsx".
    xl_ext : set, optional
         List of file extensions. The default is ('xlsx', 'xls', 'xlsm').

    Returns
    -------
    None.

    """
    cwd = os.path.abspath(in_dir) 
    files = os.listdir(cwd)  
    writer = pd.ExcelWriter(combined_file_name, engine='openpyxl')
    for file in files: # loop through Excel files
        if file.endswith(xl_ext):
            excel_file = pd.ExcelFile(in_dir + file)
            sheets = excel_file.sheet_names
            for sheet in sheets: # loop through sheets inside an Excel file
                df = excel_file.parse(sheet_name = sheet)
                df.to_excel(writer, sheet_name=file.split('.')[0], index=False)
    writer.save()
    writer.close()
    
