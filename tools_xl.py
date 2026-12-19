# -*- coding: utf-8 -*-
"""
Created on Fri Jun 18 08:31:27 2021
"""

import os
import re
import datetime
import pandas as pd

XL_EXT = ('xlsx', 'xls', 'xlsm')

def is_excel_file(fn, xl_ext=XL_EXT):
    # True for Excel files, but not for the "~$..." lock files that Excel
    # leaves next to a workbook while it is open
    name = os.path.basename(fn)
    ext = os.path.splitext(name)[1].lstrip('.').lower()
    return (ext in xl_ext) and not name.startswith('~$')

def read_excel_sheets(in_excel):
    """
    Reads every sheet of an Excel file. Cells keep the type they have in
    Excel (text stays text, so "42.50" does not turn into 42.5), and empty
    cells are empty strings.

    Returns
    -------
    dict
        Keys are sheet names, values are pandas.DataFrame.

    """
    return pd.read_excel(in_excel, sheet_name=None, keep_default_na=False, dtype=object)

def xl_cell_to_text(value):
    """
    Text for a spreadsheet cell, as close as possible to what Excel shows:
    dates without a time of day are written as dates, and decimal numbers
    are written without floating point noise (0.30000000000000004 -> 0.3).
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).upper()
    if isinstance(value, float):
        return "" if value != value else format(value, ".12g")
    if isinstance(value, datetime.datetime):
        if value.time() == datetime.time(0, 0):
            return value.strftime("%Y-%m-%d")
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, datetime.date):
        return value.strftime("%Y-%m-%d")
    return str(value)

def xl_2_csv_dir(in_dir, out_dir, xl_ext=XL_EXT):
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
    csv_files : list
        Names of the CSV files written.

    """
    print('NOTE: Should always check generated CSVs. Compare them to source Excel files to make sure have expected results.')
    # get list of Excel files in Directory
    excel_files = []
    for root, dirs, files in os.walk(in_dir):
        for fn in sorted(files):
            if is_excel_file(fn, xl_ext):
                excel_files.append(os.path.join(root,fn))
    # convert Excel files to CSVs
    csv_files = []
    for f in excel_files:
        csv_files += xl_2_csv(f, out_dir)
    return csv_files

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
    csv_files : list
        Names of the CSV files written, one per sheet.

    """
    fn = os.path.splitext(os.path.basename(in_excel))[0]
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
    xl_sht_dict = read_excel_sheets(in_excel)
    csv_files = []
    for sheet_name, sheet_df in xl_sht_dict.items() :
        csv_fn = out_dir + "/" + fn + "_" + sheet_name  + '.csv'
        sheet_df = sheet_df.map(xl_cell_to_text)
        sheet_df.to_csv(csv_fn, index=False, encoding="utf-8")
        csv_files.append(csv_fn)
    return csv_files

def sheet_name_for(name, used):
    """
    Makes a valid, unused Excel sheet name: no \\ / ? * [ ] : characters, at
    most 31 long, and different from the names already used.
    """
    name = re.sub(r'[\\/?*\[\]:]', '_', name)[:31]
    new_name, n = name, 2
    while new_name.lower() in (u.lower() for u in used):
        suffix = "_" + str(n)
        new_name = name[:31 - len(suffix)] + suffix
        n += 1
    return new_name

def combine_excel_wb(in_dir="", combined_file_name="combined_file.xlsx", xl_ext=XL_EXT):
    """
    Combines Excel workbooks into one workbook.

    A workbook with one sheet becomes a sheet named after the workbook.
    A workbook with several sheets becomes several sheets, named after the
    workbook and the sheet: "workbook_sheet".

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
    sheet_names : list
        Names of the sheets in the combined workbook.

    """
    cwd = os.path.abspath(in_dir)
    files = sorted(os.listdir(cwd))
    out_dir = os.path.dirname(combined_file_name)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir)
    sheet_names = []
    with pd.ExcelWriter(combined_file_name, engine='openpyxl') as writer:
        for file in files: # loop through Excel files
            if is_excel_file(file, xl_ext):
                wb_name = os.path.splitext(file)[0]
                wb_sheets = read_excel_sheets(os.path.join(cwd, file))
                sheets = list(wb_sheets.keys())
                for sheet in sheets: # loop through sheets inside an Excel file
                    df = wb_sheets[sheet]
                    name = wb_name if len(sheets) == 1 else wb_name + "_" + sheet
                    name = sheet_name_for(name, sheet_names)
                    df.to_excel(writer, sheet_name=name, index=False)
                    sheet_names.append(name)
        if not sheet_names:
            raise FileNotFoundError("no Excel workbooks found in '" + str(in_dir) + "'")
    return sheet_names
