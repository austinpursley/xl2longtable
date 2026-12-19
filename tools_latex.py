# -*- coding: utf-8 -*-
"""
A naive attempt at LaTeX table automation.

Turns table data (CSV files, Excel sheets, pandas DataFrames) into LaTeX
longtable code, with the formatting kept in separate configuration files.

The generated code relies on a handful of LaTeX macros and column types.
They are all defined in latex/autotables.sty. Pass compact_header=False and
col_type_shortcut=False to get code that needs standard packages only.

Started 2021-2022 as a personal tool.
Completed by Claude in December 2026; see docs/ for the story.
"""
import pandas as pd
import re
import json
import glob
import shutil
import math
import numbers
import datetime
from pathlib import Path
from string import ascii_uppercase
import copy

# Cell values treated as "blank" when reading table data from CSV files.
# Note that a lone dash is one of them: a cell holding "-" comes out empty.
NA_VALUES = ["", " ", "-"]

# Cell values with a special meaning in the table body (see build_lt_body)
CELL_STOP = "STOP"
CELL_SKIP = "SKIPSKIP"
CELL_CMD = "CMDCMDCMD"

#=============================================================================
# Small helpers
#=============================================================================
def _to_bool(value):
    # CSV files give us "TRUE"/"FALSE" strings, Python code gives us bools
    if isinstance(value, str):
        return value.strip().upper() in ("TRUE", "T", "YES", "Y", "1")
    return bool(value)

def _to_int(value, default=0):
    # "90", 90, 90.0 and "90.0" should all mean 90. Blank means default.
    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    return int(round(float(value)))

def _is_zero_length(value):
    # True for "", "0em", "0in", "0.0pt", ...
    return re.fullmatch(r"\s*[-+]?0*\.?0*\s*[a-zA-Z]*\s*", str(value)) is not None

def _is_blank(value):
    # True for None, NaN and empty / whitespace-only strings
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False

def col_letters(i):
    """
    Spreadsheet-style column letters for a column number: 0 -> A, 25 -> Z,
    26 -> AA. Used to name the column width macros (\\cwA, \\cwB, ...).
    """
    letters = ""
    i += 1
    while i > 0:
        i, rem = divmod(i - 1, 26)
        letters = ascii_uppercase[rem] + letters
    return letters

def read_table_csv(csv_fn):
    """
    Reads a CSV file of table data. Everything is read as text, and the
    values in NA_VALUES become blank cells.
    """
    return pd.read_csv(csv_fn, keep_default_na=False, na_values=NA_VALUES, dtype=str)

def find_csv_files(in_dir):
    """
    Sorted list of the CSV files in a directory (searched recursively),
    with forward slashes on every platform.
    """
    csv_files = glob.glob(str(in_dir) + '/**/*.csv', recursive=True)
    return sorted(f.replace("\\", "/") for f in csv_files)

#=============================================================================
# Table configuration class
#=============================================================================
class TableConfig:
    # Simple class for LaTeX table configurations
    def __init__(self):
        self.label = "label"
        self.caption = "caption"
        self.tabcolsep = "6pt"
        self.landscape = False
        self.font_size = "normalsize"
        # how cell text is made safe for LaTeX: "full", "basic" or "none"
        # (see text_to_latex)
        self.escape = "full"
        # format for decimal numbers (only matters for data that is not text,
        # e.g. when reading straight from Excel)
        self.float_format = "{:.2f}"
        # {cell text : color}. Cells with that text get that background color
        self.color = {}
        # same, but the text is removed, leaving a block of color
        self.color_remove_text = {}
        # {column name : {option : value}}. Column options for this table only,
        # applied on top of the shared header configuration
        self.column_overrides = {}
        self.styler = []
        self.styler_head = []
        self.config_header = {"default" : TableColumnConfig()}

    def from_dict(self, config_dict):
        for k, v in self.__dict__.items():
            if k in config_dict and k != "config_header":
                setattr(self, k, copy.deepcopy(config_dict[k]))
        self.landscape = _to_bool(self.landscape)
        if "config_header" in config_dict:
            config_head = config_dict["config_header"]
            # case where header config is filename
            if head_config_is_csv_fn(config_head):
                config_head = head_config_read_csv(config_head)
            # every column starts from the "default" column and then applies
            # its own options, so a column only needs to list what is different
            default = TableColumnConfig()
            if "default" in config_head:
                default = _as_column_config(config_head["default"], TableColumnConfig())
            new_head = {"default" : default}
            for col, col_config in config_head.items():
                if col != "default":
                    new_head[col] = _as_column_config(col_config, default)
            self.config_header = new_head
        return self

    def update_from_head(self, head):
        # adds any column missing from the configuration, as a copy of "default"
        for i, c in enumerate(head):
            if c not in self.config_header.keys():
                default = self.config_header.get("default", TableColumnConfig())
                self.config_header[c] = copy.deepcopy(default)
                # columns named "Delete" have no header of their own: the
                # header of the column before them spans over them
                span = 1
                while i + span < len(head) and head[i + span][:6] == "Delete":
                    span += 1
                if c[:6] != "Delete" and span > 1:
                    self.config_header[c].multicol_head = span

    def apply_column_overrides(self):
        # applies this table's own column options on top of the shared ones
        for col, col_config in self.column_overrides.items():
            base = self.config_header.get(col, self.config_header.get("default", TableColumnConfig()))
            self.config_header[col] = _as_column_config(col_config, base)

    def to_dict(self):
        cdict = copy.deepcopy(vars(self))
        if isinstance(cdict["config_header"], dict):
            for col,cfg in cdict["config_header"].items():
                cdict["config_header"][col] = cdict["config_header"][col].to_dict()
        return cdict

class TableColumnConfig:
    # Simple class for LaTeX table header configuration
    def __init__(self):
        self.width_body = "5.0em"
        self.width_head = ""
        self.halign_body = "c"
        self.halign_head = ""
        self.valign_body = "m"
        self.valign_head = ""
        self.multicol_head = 1
        self.vline = "|"
        # header text rotation in degrees. 0 is normal, 90 reads bottom to top
        self.rotation_head = 0
        # padding left/right of, and above/below, a rotated header
        self.hpad_head = "0em"
        self.vpad_head = "0.5em"

    # options where a blank value means "same as the default column".
    # (For the other options blank is meaningful, e.g. vline "" is no line.)
    _inherit_if_blank = ("width_body", "halign_body", "valign_body",
                         "multicol_head", "rotation_head", "hpad_head", "vpad_head")

    def from_dict(self, config_col_dict):
        for k, v in self.__dict__.items():
            if k in config_col_dict:
                new_v = config_col_dict[k]
                if k in self._inherit_if_blank and _is_blank(new_v):
                    continue
                setattr(self, k, "" if _is_blank(new_v) else new_v)
        # older configuration files have "rotated" TRUE/FALSE instead of an angle
        if "rotated" in config_col_dict and _is_blank(config_col_dict.get("rotation_head")):
            self.rotation_head = 90 if _to_bool(config_col_dict["rotated"]) else 0
        self.multicol_head = _to_int(self.multicol_head, 1)
        self.rotation_head = _to_int(self.rotation_head, 0)
        return self

    def to_dict(self):
        return copy.deepcopy(vars(self))

    @property
    def rotated(self):
        # True if the header text is rotated
        return _to_int(self.rotation_head, 0) != 0

    def get_col_type_body(self, col_type_shortcut=True):
        halign = self.halign_body
        valign = self.valign_body
        width = self.width_body
        return self.__col_type(halign,valign,width,col_type_shortcut)

    def get_col_type_head(self, col_type_shortcut=True):
        no_head_align = (not self.halign_head) and (not self.valign_head)
        hah = self.halign_body if no_head_align else self.halign_head
        vah = self.valign_body if no_head_align else self.valign_head
        wh = self.width_body if not self.width_head else self.width_head
        return self.__col_type(hah, vah, wh, col_type_shortcut)

    def __col_type(self,halign, valign, width, col_type_shortcut=True):
        """
        Generates LaTex line used within tables to define header / column types.
        Note: with col_type_shortcut, uses the column types below, which are
        defined in latex/autotables.sty

        Parameters
        ----------
        halign : str
            Text horizontal alignment, e.g. 'L', 'R', 'C'. The default is None.
        valign : str
            Text vertical alignment, e.g. 'b' , 'm' , 'p'. The default is None.
        width : str
            How wide header / column is, e.g. "5.0em". The default is None.
        col_types : bool
            Wether to use use column types or not. The default is True.

        Returns
        -------
         str
            LaTeX column type e.g. # e.g. /LM{5.0em}

        """
        ######### Column types defined in latex/autotables.sty #################
        # % unintuitively, b means cells content at top. p is opposite
        # \newcolumntype{\LP}[1]{>{\raggedright\arraybackslash}p{#1}} % left, bottom
        # \newcolumntype{\LM}[1]{>{\raggedright\arraybackslash}m{#1}} % left, v-centered
        # \newcolumntype{\LB}[1]{>{\raggedright\arraybackslash}b{#1}} % left, top
        # \newcolumntype{\CP}[1]{>{\centering\arraybackslash}p{#1}}   % h-centered, bottom
        # \newcolumntype{\CM}[1]{>{\centering\arraybackslash}m{#1}}   % h-centered, v-centered
        # \newcolumntype{\CB}[1]{>{\centering\arraybackslash}b{#1}}   % h-centered, top
        # \newcolumntype{\RP}[1]{>{\raggedleft\arraybackslash}p{#1}}  % right, bottom
        # \newcolumntype{\RM}[1]{>{\raggedleft\arraybackslash}m{#1}}  % right, v-centered
        # \newcolumntype{\RB}[1]{>{\raggedleft\arraybackslash}b{#1}}  % right, top
        #########################################################################
        # column alignment
        halign_dict = {"r" : r">{\raggedleft\arraybackslash}",
                       "c" : r">{\centering\arraybackslash}",
                       "l" : r">{\raggedright\arraybackslash}"}
        halign = str(halign).strip() if halign else ""
        valign = str(valign).strip() if valign else ""
        width = str(width).strip() if width else ""
        if halign:
            if (halign == "raggedright") or (halign == "left") or (halign.upper() == "L"):
                ct1 = "L"
            elif (halign == "raggedleft") or (halign == "right") or (halign.upper() == "R"):
                ct1 = "R"
            elif (halign == "centering") or (halign == "center") or (halign.upper() == "C"):
                ct1 = "C"
            else:
                raise ValueError(f"horizontal alignment '{halign}' not known (use l, c or r)")
        else:
            ct1 = None
        if valign:
            if (valign.upper() == "P") or (valign.upper() == "M") or (valign.upper() == "B"):
                ct2 = valign.upper()
            else:
                raise ValueError(f"vertical alignment '{valign}' is not p, m, or b")
        else:
            ct2 = None

        if ct1 and not ct2:
            return ct1.lower()
        elif not ct1 and ct2 and width:
            return ct2.lower() + "{" + width + "}"
        elif ct1 and ct2 and width:
            if col_type_shortcut:
                return "\\" + ct1 + ct2 + "{" + width + "}"
            else:
                return halign_dict[ct1.lower()] + ct2.lower() + "{" + width + "}"
        else:
            raise ValueError("can't determine column type from "
                             f"halign='{halign}', valign='{valign}', width='{width}'")

def _as_column_config(col_config, default):
    # makes a TableColumnConfig from a dict of options (or an existing
    # TableColumnConfig), starting from a copy of the default column
    if isinstance(col_config, TableColumnConfig):
        return copy.deepcopy(col_config)
    new_config = copy.deepcopy(default)
    new_config.from_dict(col_config)
    return new_config

def _as_table_config(config):
    # accepts None, a dict of options, or a TableConfig. Always returns a
    # new TableConfig, so the caller's configuration is never modified
    if config is None:
        return TableConfig()
    if isinstance(config, TableConfig):
        return copy.deepcopy(config)
    return TableConfig().from_dict(copy.deepcopy(config))

#=============================================================================
# Rudimentary Style Commands
#=============================================================================
def apply_command(df, cmd, cond=None, rows=None, cols=None, cond_df=None):
    """
    Applies functions to dataframe, filtered by conditions, row, and/or column lists.

    Parameters
    ----------
    df : pandas.DataFrame
        Input dataframe to apply commands to.
    cmd : func
        A comand to apply to dataframe.
    cond : fun, optional
        Condition defining what/where to apply command. The default is None.
    rows : list, optional
        List of rows to apply command to. The default will apply to all rows.
    cols : TYPE, optional
        List of columns to apply command to. The default will aplly to all columns.
    cond_df : pandas.DataFrame, optional
        Dataframe of the same shape to test the condition against, if not df.
        build_longtable uses this so that conditions see the original cell
        values while commands are applied to the LaTeX-ready text.

    Returns
    -------
    df : pandas.DataFrame
        Output modified dataframe.

    """
    if cond_df is None:
        cond_df = df

    if not cols:
        cols = list(df.columns.values)
    else:
        cols = [c for c in cols if c in df.columns]

    if not rows:
        rows = list(df.index.values)
    else:
        rows = [r for r in rows if r in df.index]

    for r in rows:
        for c in cols:
            if (cond is None) or cond(cond_df.at[r, c]):
                df.at[r, c] = cmd(df.at[r, c])

    return df

#================================
# Some basic commands
#================================

##### Command defined in latex/autotables.sty ###########
# \newcommand{\rotateAndPad}[4]{\textbf{%
#     \hspace{#3}%
#     \rotatebox{90}{\hspace{#4}\rotatebox{\the\numexpr#2+270\relax}{#1}\hspace{#4}}%
#     \hspace{#3}%
# }}
################################################
rotate = lambda text, degree, hpad="0.2in", vpad="0.2in" : fr"\rotateAndPad{{{text}}}{{{int(degree)}}}{{{hpad}}}{{{vpad}}}"
# same result as rotate, written out with standard LaTeX only
rotate_plain = (lambda text, degree, hpad="0.2in", vpad="0.2in" :
    fr"\hspace{{{hpad}}}\rotatebox{{90}}{{\hspace{{{vpad}}}\rotatebox{{{int(degree) + 270}}}{{{text}}}\hspace{{{vpad}}}}}\hspace{{{hpad}}}")
color_cell = lambda color, cell_content: fr"\cellcolor{{{color}}}{{{cell_content}}}"

bold = lambda x : fr"\textbf{{{x}}}"
bold_styler_head = {
    "cols" : lambda df: df.index,
    "cmd" : lambda x : bold(x)
}

row_color = lambda color, first_cell_in_row: fr"\rowcolor{{{color}}} {first_cell_in_row}"
row_color_style = {
    "cols" : lambda df: df.index[0],
    "cmd" : lambda x : row_color("gray",x)
}

#================================
# Compact header commands
#================================
lthcMulti = (lambda multicolnum, first_vline, vline, col_type, c_head :
        fr"\lthcMulti{{{str(multicolnum)}}}{{{first_vline}{col_type}{vline}}}{{{c_head}}} &" + "\n")

lthc = (lambda first_vline, vline, col_type, c_head :
        fr"\lthc{{{first_vline}{col_type}{vline}}}{{{c_head}}} &" + "\n")

lthcRot = (lambda first_vline, vline, col_type, c_head, vpad :
           fr"\lthcRot{{{first_vline}{col_type}{vline}}}{{{c_head}}}{{{vpad}}} &" + "\n")

#=============================================================================
# Build longtable
#=============================================================================

def build_longtable(df_in, config=None, compact_header=True, col_type_shortcut=True):
    """
    Converts table data into LaTeX longtable.

    Parameters
    ----------
    df : pandas.DataFrame
        Table data to convert into LaTeX longtable.
    config : TableConfig or dictionary, optional
        Configuration data for longtable. It is not modified.
    compact_header : bool, optional
        Whether to use compact header format. Default is True.
        Requires the commands in latex/autotables.sty.
    col_type_shortcut : bool, optional
        Whether to use column type shortcuts like \\CM{5.0em}. Default is True.
        Requires the column types in latex/autotables.sty.
        With compact_header and col_type_shortcut both False, the code only
        needs standard LaTeX packages.
    Returns
    -------
    lt : str
        LaTex text / code generated from dataframe.

    """
    df = df_in.copy()
    df.columns = [str(c) for c in df.columns]
    df = df_drop_empty(df)
    config = _as_table_config(config)
    head = list(df.head())
    # populate config with defaults for any missing options
    config.update_from_head(head)
    config.apply_column_overrides()

    label = config.label
    caption = config.caption
    tabcolsep = config.tabcolsep
    font_size = config.font_size
    landscape = config.landscape
    config_header = config.config_header
    styler = config.styler
    styler_head = config.styler_head
    escape = config.escape
    portable = (not compact_header) and (not col_type_shortcut)

    # build long table header
    label = re.sub(r'[^a-zA-Z0-9:]', '', label)
    caption = text_to_latex(caption, escape)
    if compact_header:
        lt_header = build_lt_header_compact(head, config_header, styler_head, caption, label,
                                            escape, col_type_shortcut)
    else:
        lt_header = build_lt_header(head, config_header, styler_head, caption, label,
                                    escape, col_type_shortcut)

    # build long table body
    # clean dataframe e.g. prepare text as LaTex
    df_raw = df
    df = df_clean_for_longtable(df_raw, escape, config.float_format)
    # styles are applied to the LaTeX-ready text, but their conditions are
    # checked against the original values
    for c in styler:
        df = apply_command(df, c.get("cmd"), c.get("cond"),
                      c.get("rows"), c.get("cols"), cond_df=df_raw)
    df = df_color_cells(df, df_raw, config.color, config.color_remove_text)
    lt_body = build_lt_body(df)

    # build long table ending
    lt_end = "\n" + r"\end{longtable}" + "\n"

    # put long table all together
    lt = lt_header + lt_body + lt_end

    # tabcolsep gets rids of margins between columns
    # default tabcolsep restricts minimum column width
    # setting it to 0 allows columns widths to be as small as we want
    if tabcolsep and tabcolsep != "6pt":
        lt = r"\tabcolsep=" + tabcolsep + r" % adjust inter column space" + "\n" + lt + r"\setlength{\tabcolsep}{6pt} % back to default" + "\n"
    # set a font size
    if font_size and font_size != "normalsize":
        lt = r"\begin{" + font_size + "}" + "\n" + lt + r"\end{" + font_size + "}" + "\n"
    # lanscape mode
    if landscape and portable:
        lt = r"\begin{landscape}" + "\n" + lt + r"\end{landscape}" + "\n"
    elif landscape:
        lt = r"\begin{landscape}" + "\n" + r"\begin{rotatepage}" + "\n" + lt + r"\end{rotatepage}" + "\n" + r"\end{landscape}" + "\n"
    return lt

def build_lt_header_cells(head, config_header, styler=None, escape="full",
                          col_type_shortcut=True, compact=True):
    """
    Creates the row of header cells for a LaTeX longtable.
    NOTE: For multicolumns, set empty column headers in workbook to be "Delete"

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable.
    styler : list
        List of commands to apply to header column names. Default is None.
    escape : str
        How to make the column names safe for LaTeX. See text_to_latex.
    col_type_shortcut : bool
        Whether to use column type shortcuts like \\CM{5.0em}.
    compact : bool
        True to use the \\lthc commands, False to write \\multicolumn in full.

    Returns
    -------
    cells : str
        LaTeX code for the header cells, one per line, with no row ending.

    """
    if styler == None:
        styler = []
    # column names as LaTeX, then apply style
    style_head = pd.Series([text_to_latex(str(c), escape) for c in head], dtype=object)
    for c in styler:
        style_head[c.get("cols")] = style_head.apply(c.get("cmd"))[c.get("cols")]
    cells = ""
    for i, c in enumerate(head):
        if c[:6] == "Delete" or c == "default": continue # "Delete" use for multicolumns
        c_head = "" if ("Unnamed" in c) else style_head[i]
        cfg = config_header[c]
        multicolnum = int(cfg.multicol_head)
        if multicolnum > 1 and not cfg.width_head:
            cfg = copy.deepcopy(cfg)
            cfg.width_head = multicol_width(head[i:i + multicolnum], config_header)
        col_type = cfg.get_col_type_head(col_type_shortcut)
        vline = cfg.vline
        first_vline = "" if (i != 0) else "|"
        angle = int(cfg.rotation_head)
        hpad, vpad = cfg.hpad_head, cfg.vpad_head
        if not compact:
            if cfg.rotated:
                rot = rotate if col_type_shortcut else rotate_plain
                c_head = rot(c_head, angle, hpad, vpad)
            cell = (r"\multicolumn{" + str(multicolnum) + "}{" + first_vline + col_type
                    + vline + r"}{\textbf{" + c_head + "}} &\n")
        elif multicolnum > 1:
            if cfg.rotated:
                c_head = rotate(c_head, angle, hpad, vpad)
            cell = lthcMulti(multicolnum, first_vline, vline, col_type, c_head)
        elif cfg.rotated and angle == 90 and _is_zero_length(hpad):
            cell = lthcRot(first_vline, vline, col_type, c_head, vpad)
        elif cfg.rotated:
            cell = lthc(first_vline, vline, col_type, rotate(c_head, angle, hpad, vpad))
        else:
            cell = lthc(first_vline, vline, col_type, c_head)
        cells += "    " + cell
    # remove the final "&"
    return cells[:-2] + "\n"

def multicol_width(cols, config_header):
    """
    Width of a header cell that spans several columns: the widths of the
    columns, plus the space and the lines between them.

    Parameters
    ----------
    cols : list
        The columns the header cell spans, in order.
    config_header : dictionary
        Header configuration for longtable.

    Returns
    -------
    str
        A LaTeX length, e.g. \\dimexpr3em+3em+2\\tabcolsep+1\\arrayrulewidth\\relax

    """
    widths = [str(config_header[c].width_body) for c in cols]
    vlines = sum(str(config_header[c].vline).count("|") for c in cols[:-1])
    width = r"\dimexpr" + "+".join(widths) + "+" + str(2 * (len(cols) - 1)) + r"\tabcolsep"
    if vlines:
        width += "+" + str(vlines) + r"\arrayrulewidth"
    return width + r"\relax"

def build_lt_header(head, config_header=None, styler=None, caption="caption", label="label",
                    escape="full", col_type_shortcut=True):
    """
    Creates LaTeX longtable header from configuration parameters.
    This is the long-hand version: it uses none of the header commands from
    latex/autotables.sty. See build_lt_header_compact for the short version.
    NOTE: For multicolumns, set empty column headers in workbook to be "Delete"

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable. The default is None.
    styler : list
        List of commands to apply to header column names. See apply_command function. Default is None.
    caption : str
        Caption for longtable. Default is "caption".
    label : str
        Label for longtable. Default is "label".
    escape : str
        How to make the column names safe for LaTeX. See text_to_latex.
    col_type_shortcut : bool
        Whether to use column type shortcuts like \\CM{5.0em}.

    Returns
    -------
    lt_header : str
        LaTeX longtable header

    """
    config_header = _complete_config_header(head, config_header)
    head_cnt = len(head)
    ## body, caption, and label
    lt_header = r"\begin{longtable}[H]{|" + "\n"
    for c in head:
        lt_header += "    " + config_header[c].get_col_type_body(col_type_shortcut) + str(config_header[c].vline) + "\n"
    lt_header += "}\n"
    lt_header += r"\caption{" + caption + "}" + "\n"
    lt_header += r"\label{" + label + r"} \\ \hline" + "\n"

    head_row = r"\rowcolor[gray]{0.85}" + "\n"
    head_row += build_lt_header_cells(head, config_header, styler, escape,
                                      col_type_shortcut, compact=False)
    head_row += r"\\ \hline" + "\n"

    ## firsthead
    lt_header += head_row + r"\endfirsthead" + "\n"

    ## head
    lt_header += (r"\multicolumn{" + str(head_cnt)
                  + r"}{r}{\tablename\ \thetable\ -- \textit{Continued from previous page}} \\ \hline" + "\n")
    lt_header += head_row + r"\endhead" + "\n"

    ## foot and lastfoot
    lt_header += r"\multicolumn{" + str(head_cnt) + r"}{r}{\textit{Continued on next page}} \\" + "\n"
    lt_header += r"\endfoot" + "\n"
    lt_header += r"\endlastfoot" + "\n"

    return lt_header



def build_lt_header_compact(head, config_header=None, styler=None, caption="caption", label="label",
                            escape="full", col_type_shortcut=True):
    """
    Creates LaTeX compact longtable header from configuration parameters.
    NOTE: For multicolumns, set empty column headers in workbook to be "Delete"

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable. The default is {}.
    styler : list
            List of commands to apply to header column names. See apply_command function. Default is [].
    caption : str
        Caption for longtable. Default is "caption".
    label : str
        Label for longtable. Default is "label".
    escape : str
        How to make the column names safe for LaTeX. See text_to_latex.
    col_type_shortcut : bool
        Whether to use column type shortcuts like \\CM{5.0em}.

    Returns
    -------
    lt_header : str
        LaTeX longtable header

    """
    ######### Defined in latex/autotables.sty ###########################
    # % shortcut for typical header cell that is bold + centered
    # \newcommand{\lthc}[2]{\multicolumn{1}{#1}{\textbf{#2}}}
    # % shortcut for typical header cell that is also multicolumn'ed
    # \newcommand{\lthcMulti}[3]{\multicolumn{#1}{#2}{\textbf{#3}}}
    # % shortcut for typical header cell that is also rotated 90 degrees
    # \newcommand{\lthcRot}[3]{\multicolumn{1}{#1}{\textbf{\rotateAndPad{#2}{90}{0in}{#3}}}}
    #
    # % shortcut for (re)defining a command. Used to define column widths
    # % (\cwA, \cwB, ...) and number of columns (\colNum) in one place
    # \newcommand{\rcmd}[2]{\providecommand{#1}{}\renewcommand{#1}{#2}}
    #
    # % shortcut for typical head + foot code portion of long tables
    # \newcommand{\ltHeadFoot}[2]{
    #     % #1 - number of columns (be careful if header row contains multicolumns)
    #     % #2 - header row
    #     % first head
    #     \rowcolor[gray]{0.85}
    #     #2
    #     \\ \hline \endfirsthead
    #     % head
    #     \multicolumn{#1}{r}%
    #     {\tablename\ \thetable\ -- \textit{Continued from previous page}} \\ \hline
    #     \rowcolor[gray]{0.85}
    #     #2
    #     \\ \hline \endhead
    #     % foot
    #     \multicolumn{#1}{r}{\textit{Continued on next page}} \\
    #     \endfoot
    #     \endlastfoot
    # }
    ######################################################################
    # work on a copy, since the widths are replaced with commands below
    config_header = copy.deepcopy(_complete_config_header(head, config_header))
    head_cnt = len(head)
    # build dict for column widths
    cws = {}
    for i, c in enumerate(head):
        cw = r"\cw" + col_letters(i)
        w = config_header[c].width_body
        config_header[c].width_body = cw
        cws[cw] = w
    ## body, caption, and label
    lt_header = r"% Number of columns" + "\n" + r"\rcmd{\colNum}{" + str(head_cnt) + "}\n"
    lt_header += r"% Define column widths" + "\n"
    for key, val in cws.items():
        lt_header += r"\rcmd{" + key + "}{" + val + "}\n"
    lt_header += r"\begin{longtable}[H]" + "\n    {|"
    lt_header += build_column_format(head, config_header, col_type_shortcut)
    lt_header += "}\n"
    caption = r"\caption{" + caption + "}"
    label = r"\label{" + label + r"} \\ \hline"
    lt_header += "    " + caption + "\n    " + label + "\n"
    # head
    headfoot = r"\ltHeadFoot{\colNum}{" + "\n"
    headfoot += build_lt_header_cells(head, config_header, styler, escape,
                                      col_type_shortcut, compact=True)
    headfoot += "}\n"
    lt_header += headfoot

    return lt_header

def build_lt_body(df):
    """
    Converts table data into LaTeX longtable body.

    Three cell values have a special meaning:
        STOP      - ignore this row and everything below it
        SKIPSKIP  - write no cell here. Use it next to a cell that holds a
                    \\multicolumn, so the row still adds up
        CMDCMDCMD - this row is a LaTeX command, not a table row. Whatever is
                    in the cells before it is written as is, with no row ending

    Parameters
    ----------
    df : pandas.DataFrame
        Table data being converted to longtable body. Don't forget to remove header. Usually extracted from Excel or CSV file.

    Returns
    -------
    body : str
        LaTex text / code generated from dataframe.

    """
    body = ""
    #===================================================================
    for i, r in df.iterrows():
        cells = []
        stop = False
        cmd = False
        # ******************************************************
        for j, c in enumerate(r):
            # cell checks
            if str(c) == CELL_STOP:
                stop = True
                break
            elif str(c) == CELL_SKIP:
                continue
            elif str(c) == CELL_CMD: # for cells that are filled with command
                cmd = True
                break
            cells.append(str(c))
        # ******************************************************
        if stop:
            break
        row_latex = " & ".join(cells)
        if cmd:
            row_latex += "\n"
        else:
            row_latex += r" \\ \hline" + "\n"

        body += row_latex
    return body
    #===================================================================

#====================================
# Build Longtable "sub" functions
#====================================

def _complete_config_header(head, config_header):
    # adjusts header configuration by adding any missing columns
    if config_header == None:
        config_header = {}
    for c in head:
        if c not in config_header:
            config_header[c] = copy.deepcopy(config_header.get("default", TableColumnConfig()))
    return config_header

def build_column_format(head, config_header, col_type_shortcut=True):
    """
    Builds LaTeX table column format, i.e. \\begin{TABLE ENVIRONMENT}[POSITION]{COLUMN FORMAT}

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable.
    col_type_shortcut : bool
        Whether to use column type shortcuts like \\CM{5.0em}.

    Returns
    -------
    column_format : str
        The column format.

    """
    column_format = ""
    for c in head:
        col_type = config_header[c].get_col_type_body(col_type_shortcut)
        column_format += col_type + str(config_header[c].vline)
    return column_format

def df_drop_empty(df):
    """
    Removes the left-overs that come with spreadsheet data: rows with nothing
    in them, and columns with neither a name nor any content.
    """
    blank = df.map(_is_blank)
    keep_rows = ~blank.all(axis=1)
    keep_cols = [not (blank[c].all() and "Unnamed" in str(c)) for c in df.columns]
    return df.loc[keep_rows, keep_cols].reset_index(drop=True)

def _is_command_row(row):
    # True if the row is a LaTeX command row (see build_lt_body)
    for c in row:
        if str(c) == CELL_STOP:
            return False
        if str(c) == CELL_CMD:
            return True
    return False

def df_clean_for_longtable(df, escape="full", float_format="{:.2f}"):
    """
    Prepares content of dataframe for LaTeX code.

    Parameters
    ----------
    df : pandas.DataFrame
        Table data being cleaned.
    escape : str
        How to make the text safe for LaTeX. See text_to_latex.
    float_format : str
        Format for decimal numbers. The default is two decimal places.

    Returns
    -------
    df_new : pandas.DataFrame
        "Cleaned" table data, ready for LaTeX. Every cell is text.

    """
    rows = []
    for i, r in df.iterrows():
        # rows that are LaTeX commands are left exactly as they are
        row_escape = "none" if _is_command_row(r) else escape
        row = []
        for c in r:
            if _is_blank(c):
                row.append("")
            elif isinstance(c, bool):
                row.append(str(c))
            elif isinstance(c, numbers.Real) and not isinstance(c, numbers.Integral):
                row.append(float_format.format(c))
            elif isinstance(c, datetime.datetime) and c.time() == datetime.time(0, 0):
                row.append(c.strftime("%Y-%m-%d")) # a date with no time of day
            else:
                row.append(text_to_latex(str(c), row_escape))
        rows.append(row)
    return pd.DataFrame(rows, columns=list(df.columns), index=df.index, dtype=object)

def df_color_cells(df, df_raw, color=None, color_remove_text=None):
    """
    Colors cells according to their text.

    Parameters
    ----------
    df : pandas.DataFrame
        LaTeX-ready table data, as returned by df_clean_for_longtable.
    df_raw : pandas.DataFrame
        The original table data, used to match the cell text.
    color : dict, optional
        {cell text : color}, e.g. {"PASS" : "green!25"}
    color_remove_text : dict, optional
        Same, but matching cells are left with no text, only the color.

    Returns
    -------
    df : pandas.DataFrame
        Table data with \\cellcolor commands added.

    """
    color = color or {}
    color_remove_text = color_remove_text or {}
    if not color and not color_remove_text:
        return df
    for r in df.index:
        if _is_command_row(df_raw.loc[r]):
            continue
        for c in df.columns:
            text = "" if _is_blank(df_raw.at[r, c]) else str(df_raw.at[r, c]).strip()
            if text in color_remove_text:
                df.at[r, c] = color_cell(color_remove_text[text], "")
            elif text in color:
                df.at[r, c] = color_cell(color[text], df.at[r, c])
    return df

# characters with a special meaning in LaTeX
_LATEX_BASIC = {"%" : r"\%", "&" : r"\&", "_" : r"\_", "#" : r"\#"}
_LATEX_FULL = {**_LATEX_BASIC,
               "\\" : r"\textbackslash{}", "{" : r"\{", "}" : r"\}", "$" : r"\$",
               "^" : r"\textasciicircum{}", "~" : r"\textasciitilde{}",
               "<" : r"\textless{}", ">" : r"\textgreater{}", "|" : r"\textbar{}"}
# characters that plain pdfLaTeX can not print. Only updating as needed.
_LATEX_UNICODE = {"μ" : r"$\mu$", "µ" : r"$\mu$", "Δ" : r"$\Delta$", "δ" : r"$\delta$",
                  "α" : r"$\alpha$", "β" : r"$\beta$", "γ" : r"$\gamma$", "θ" : r"$\theta$",
                  "λ" : r"$\lambda$", "π" : r"$\pi$", "σ" : r"$\sigma$", "ω" : r"$\omega$",
                  "Ω" : r"$\Omega$", "≤" : r"$\leq$", "≥" : r"$\geq$", "≠" : r"$\neq$",
                  "≈" : r"$\approx$", "±" : r"$\pm$", "×" : r"$\times$",
                  "°" : r"$^\circ$"}

def _sub_chars(text, char_map):
    # replaces characters in one pass, so replacements are never re-replaced
    pattern = "|".join(re.escape(k) for k in char_map)
    return re.sub(pattern, lambda m: char_map[m.group(0)], text)

def text_to_latex(text, escape="full"):
    """
    Converts text into LaTeX compatible format.
    i.e. changing elements that need to be defined a certain way for LaTeX

    Parameters
    ----------
    text : str
        Text to convert to LaTeX.
    escape : str
        "full"  - the text is plain text. Every character that means something
                  to LaTeX is escaped, so the text prints as it is written.
        "basic" - the text may contain LaTeX commands. Only % & _ and # are
                  escaped (and only if not escaped already), so \\textbf{...}
                  and $...$ in the text still work.
        "none"  - the text is LaTeX already. Nothing is changed.
        The default is "full".

    Returns
    -------
    str
        LaTeX code / text.

    """
    if text == "nan":
        return ""
    if escape == "none":
        return text
    if escape == "full":
        text = _sub_chars(text, {**_LATEX_FULL, **_LATEX_UNICODE})
    elif escape == "basic":
        text = re.sub(r"(?<!\\)([%&_#])", r"\\\1", text)
        text = _sub_chars(text, _LATEX_UNICODE)
    else:
        raise ValueError(f"escape '{escape}' not known (use full, basic or none)")
    text = text.replace("\r\n", "\n")
    if "\n" in text:
        text = text.replace("\n", " \\newline ")
    return text

#=============================================================================
# Lontable configuration read and write
#=============================================================================

def head_config_read_csv(config_header_fn):
    """
    Reads header configuration from a CSV file.

    Returns
    -------
    config_head : dict
        Keys are column names, values are dictionaries of column options.

    """
    config_head_df = pd.read_csv(config_header_fn, keep_default_na=False,
                                 na_filter=False, dtype=str, index_col='col_name')
    return config_head_df.T.to_dict(orient='dict')

def config_read(config_fn):
    """
    Read the LaTeX table configuration data. If header config is a CSV, imports that data.

    Parameters
    ----------
    config_fn : str
        File name of configuration file.

    Returns
    -------
    config_tbls : dict
        Configuration data. Keys represent tables, values are config table.

    """
    with open(config_fn,"r", encoding="utf-8") as config_f:
       config_tbls = json.loads(config_f.read())
       config_tbls_out = {}
       # tables that use the same header config file share one set of column
       # options, so changing a column for one table changes it for all
       shared_heads = {}
       for f in config_tbls.keys():
               config_dict = config_tbls[f]
               config = TableConfig()
               config.from_dict(config_dict)
               head_fn = head_config_is_csv_fn(config_dict.get("config_header"))
               if head_fn:
                   config.config_header = shared_heads.setdefault(head_fn, config.config_header)
               config_tbls_out[f.replace("\\","/")] = config
       return config_tbls_out

def config_merge_header(config_tbls):
    """
    Merges the header configuration of several tables into one. Columns are
    shared between tables by name. (Tables read with config_read already share
    one set of column options. If tables with separate options disagree about
    a column, the later table wins.)
    """
    main_config_head = {"default" : TableColumnConfig()}
    for f, c in config_tbls.items():
        config_head = c.config_header
        if head_config_is_csv_fn(config_head):
            config_head = TableConfig().from_dict({"config_header" : config_head}).config_header
        main_config_head = {**main_config_head, **config_head}
    return main_config_head

def config_write(config_tbls, config_fn = "config.json",
                                     config_header_fn="config_header.csv"):
    """
    Writes LaTeX table configuration data. By default, writes header config data to CSV.

    Parameters
    ----------
    config_tbls : dict
        Configuration data. It is not modified.
    config_fn : str, optional
        Name of JSON file with configuration data. The default is "config.json".
    config_header_fn : str, optional
        File name of CSV where header config is written. The default is "config_header.csv".
        If empty, the header config is written into the JSON file instead.

    Returns
    -------
    None.

    """
    config_fn = config_fn.replace("\\","/")
    if config_header_fn:
        config_header_fn = config_header_fn.replace("\\","/")

    config_tbls_dict = {}
    for f,c in config_tbls.items():
        config_tbls_dict[f] = c.to_dict()
        if config_header_fn:
            config_tbls_dict[f]["config_header"] = config_header_fn
        # simply just not going to write lambda functions
        del config_tbls_dict[f]["styler"]
        del config_tbls_dict[f]["styler_head"]

    Path(config_fn).parent.mkdir(parents=True, exist_ok=True)
    with open(config_fn, "w", encoding="utf-8") as config_f:
        json.dump(config_tbls_dict, config_f, indent = 4, ensure_ascii=False)
    # write seperate header file
    if config_header_fn:
        main_config_head = config_merge_header(config_tbls)
        rows = {col : cfg.to_dict() for col, cfg in main_config_head.items()}
        df_col_config = pd.DataFrame.from_dict(rows, orient="index")
        df_col_config.index.rename("col_name", inplace=True)
        Path(config_header_fn).parent.mkdir(parents=True, exist_ok=True)
        df_col_config.to_csv(config_header_fn)

#=============================================================================
# Lontable configuration Set-up
#=============================================================================

def config_csv_to_default(csv_in):
    """
    Returns default configuration options for data in CSV.

    Parameters
    ----------
    csv_in : str or list
        Filename of CSV file(s) with table data.

    Returns
    -------
    config_tbls : dict
        Data of table configuration(s).

    """
    config_tbls = {}
    if isinstance(csv_in, str):
        csv_in = [csv_in]
    # column options are shared between the tables, by column name
    shared_head = {"default" : TableColumnConfig()}
    for f in csv_in:
        df = read_table_csv(f)
        config = TableConfig()
        config.config_header = shared_head
        config.update_from_head(list(df.head()))
        config.label = "tab:" + Path(f).stem
        config.caption = "caption for " + Path(f).stem
        config_tbls[f.replace("\\","/")] = config
    return config_tbls

def config_csv_to_update_default(csv_in, config_tbls):
    """
    Update LaTeX table config data, according to data in CSV(s).
    Tables whose CSV is gone are removed. New CSVs and new columns get default
    options. Everything already configured is left as it is.

    Parameters
    ----------
    csv_in : str or list
        Filename of CSV file(s) with table data.
    config_tbls : dict
        Table configuration data

    Returns
    -------
    config_tbls : dict
        Updated data of table configuration(s).

    """
    if isinstance(csv_in, str):
        csv_in = [csv_in]
    csv_in = [f.replace("\\","/") for f in csv_in]
    # remove data from config not in CSV list
    deleted =  set(config_tbls.keys()) - set(csv_in)
    for t in deleted:
        config_tbls.pop(t,None)
    # column options already set, to share with any new tables
    shared_head = config_merge_header(config_tbls)
    for f in csv_in:
        df = read_table_csv(f)
        head = list(df.head())
        if f not in config_tbls.keys():
            config_tbls[f] = TableConfig()
            config_tbls[f].label = "tab:" + Path(f).stem
            config_tbls[f].caption = "caption for " + Path(f).stem
            config_tbls[f].config_header = shared_head
        config_tbls[f].update_from_head(head)
    # keep the tables in the same order as the CSV list
    return {f : config_tbls[f] for f in csv_in}

def config_df_to_default(df, config=None, autowidth=False):
    """
    Returns configuration options for a table, with every column of the
    table present.

    Parameters
    ----------
    df : pandas.DataFrame
        Table data.
    config : TableConfig or dict, optional
        Options to start from. The default is the default options.
    autowidth : bool, optional
        Whether or not to estimate column widths. The default is False.

    Returns
    -------
    config : TableConfig
        Table configuration (a new object, the input is not modified).

    """
    head = [str(c) for c in df.columns]
    config = _as_table_config(config)
    config.update_from_head(head)
    if autowidth:
        df_text = df_clean_for_longtable(df, "none", config.float_format)
        config.config_header = table_auto_col_widths(df_text, config.config_header)
    return config

def head_config_is_csv_fn(head_cfg):
    if isinstance(head_cfg, str) and Path(head_cfg).suffix == ".csv":
        return head_cfg
    else:
        return None

#====================================
# auto widths
#====================================
def set_auto_widths(csv_config_data):
    """
    Calculates approximate LaTeX table column widths from configuration data.

    Column options are shared between tables by column name, so a column that
    appears in several tables gets the widest of the widths estimated for it.
    Columns listed in a table's column_overrides are not shared: their width
    is estimated from that table alone and stored in the override.

    Parameters
    ----------
    csv_config_data : dict
        LaTeX table(s) configuration data.

    Returns
    -------
    csv_config_data : dict
        LaTeX table configuration data with updated widths.

    """
    widest = {}
    for csv_fn, config in csv_config_data.items():
        df = read_table_csv(csv_fn)
        head = list(df.head())
        config.update_from_head(head)
        # estimate with this table's own options in effect (e.g. rotation)
        effective = copy.deepcopy(config)
        effective.apply_column_overrides()
        estimate = table_auto_col_widths(df, effective.config_header)
        for c in head:
            w = estimate[c].width_body
            if c in config.column_overrides:
                config.column_overrides[c]["width_body"] = w
            elif c not in widest or em_value(w) > em_value(widest[c]):
                widest[c] = w
    for csv_fn, config in csv_config_data.items():
        for c, w in widest.items():
            if c in config.config_header:
                config.config_header[c].width_body = w
    return csv_config_data

def em_value(width):
    # "4.5em" -> 4.5
    return float(str(width)[:-2])

def table_auto_col_widths(df, head_config=None,
                          char_thresh=10, multiplier_const=0.5):
    """
    Approximates good widths for LaTeX table columns based on table data.

    Parameters
    ----------
    df : pandas.DataFrame
        Table data.
    head_config : dict, optional
        Table head configuration data. The default is default options for
        every column of the table.
    char_thresh : int, optional
        Upper limit of chars to consider. The default is 10.
    multiplier_const : int, optional
        Width of an average character, in em. The default is 0.5.

    Returns
    -------
    head_config : dict
        Table head configuration table with updated widths.

    """
    head = [str(c) for c in df.columns]
    head_config = _complete_config_header(head, head_config)
    for i, c in enumerate(head):
        # figure out width
        if "Unnamed" in c: # for no name cols, pandas sets as "Unnamed: x"
            text = ""
        elif c[:6] == "Delete" or int(head_config[c].multicol_head) > 1:
            # the header is not in this column alone, so it sets no width
            text = ""
        else:
            text = c
        # magic cells and LaTeX command rows say nothing about the width
        body = []
        for _, r in df.iterrows():
            if any(str(v) == CELL_STOP for v in r):
                break
            if not _is_command_row(r) and str(r.iloc[i]) != CELL_SKIP:
                body.append(r.iloc[i])
        w_frm_col_body = auto_width(body, char_thresh, multiplier_const)
        w_frm_col_head = auto_width(str(text), char_thresh, multiplier_const, bold=True)
        if not head_config[c].rotated:
            if em_value(w_frm_col_body) > em_value(w_frm_col_head):
                col_width = w_frm_col_body
            else:
                col_width = w_frm_col_head
        else:
            approx_w_for_vert = "0.8em" #em
            if em_value(w_frm_col_body) > em_value(approx_w_for_vert):
                col_width = w_frm_col_body
            else:
                col_width = approx_w_for_vert
        head_config[c].width_body = col_width
    return head_config

# Rough widths of characters, as a multiple of an average character.
# (Measured loosely against Computer Modern; good enough for a first guess.)
_CHAR_NARROW = set("iljtfrI.,;:!'|()[] -/")
_CHAR_WIDE = set("mwMW@%")

def text_width(text, multiplier_const=0.5, bold=False):
    """
    Approximate width of a piece of text when printed, in em.

    Parameters
    ----------
    text : str
        The text.
    multiplier_const : float, optional
        Width of an average character, in em. The default is 0.5.
    bold : bool, optional
        Bold text is a little wider. The default is False.

    Returns
    -------
    float
        Width in em.

    """
    width = 0
    for ch in text:
        if ch in _CHAR_NARROW:
            width += 0.65
        elif ch in _CHAR_WIDE:
            width += 1.7
        elif ch.isupper():
            width += 1.45
        else:
            width += 1.0
    width = width * multiplier_const
    if bold:
        width = width * 1.2
    return width

def auto_width(lst, char_thresh = 10, multiplier_const=0.5, bold=False):
    """
    Calculates approx width for LaTeX table column based on charcter and word counts.

    Short cells are given room to fit on one line. Cells longer than
    char_thresh characters are expected to wrap, so they only need room for
    their longest word. Widths are rounded up to the next half em.

    Parameters
    ----------
    lst : list
        List of values, presumably from a column.
    char_thresh : int, optional
        Upper limit of chars to consider. The default is 10.
    multiplier_const : int, optional
        Width of an average character, in em. The default is 0.5.
    bold : bool, optional
        Whether the text is bold, as headers are. The default is False.

    Returns
    -------
    TYPE
        LaTeX width with "em" units.

    """
    widths = [0.1]
    if type(lst) == str:
        lst = [lst]
    for i in lst:
        text = "" if _is_blank(i) else str(i)
        char_cnt = len(text)
        word_list = text.split()
        word_cnt = len(word_list)
        if word_cnt <= 1 or char_cnt <= char_thresh:
            widths.append(text_width(text, multiplier_const, bold))
        else:
            for word in word_list:
                widths.append(text_width(word, multiplier_const, bold))
    widest = max(widths)
    if widest > 0.1:
        widest = math.ceil(round(widest * 2, 6)) / 2 # round up to next 0.5
    return str(widest) + "em"

#=============================================================================
# CSV TO LONGTABLES
#=============================================================================
def csv_2_longtable(csv_config_data,compact_header=True, col_type_shortcut=True):
    """
    Converts CSV(s) into LaTeX longtable(s) with configuration data.
    See 'build_longtable' for details.

    Parameters
    ----------
    csv_config_data : dict, optional
        Longtable configuration data. Keys are CSV file paths, values are config data.
    compact_header : bool, optional
        Whether to use compact header format. Default is True.
        Requires external commands to be defined.
    col_type_shortcut : bool, optional
        Whether to use column type shortcuts. Default is True.
        Requires external column types to be defined.
    Returns
    -------
    longtables : dictionary
        Key are CSV file paths, values are longtable LaTeX code.

    """
    longtables = {}
    for csv_fn, config in csv_config_data.items():
        df = read_table_csv(csv_fn)
        cfg = csv_config_data[csv_fn]
        longtables[csv_fn] = build_longtable(df, cfg, compact_header, col_type_shortcut)
    return longtables

#=============================================================================
# LONGTABLES TO FILES
#=============================================================================
# Where autotables.sty lives, and the line that sits between tables in a file
STY_FILE = Path(__file__).resolve().parent / "latex" / "autotables.sty"
INTER = "\n" + "%" * 57 + "\n\n"

DOC_HEAD = r"""\documentclass[10pt]{article}
\usepackage[T1]{fontenc}
\usepackage[margin=1in]{geometry}
\usepackage{autotables}

\begin{document}

"""

DOC_HEAD_PORTABLE = r"""\documentclass[10pt]{article}
\usepackage[T1]{fontenc}
\usepackage[margin=1in]{geometry}
\usepackage{array}
\usepackage{longtable}
\usepackage{xcolor}
\usepackage{colortbl}
\usepackage{graphicx}
\usepackage{pdflscape}

\begin{document}

"""

DOC_FOOT = r"""
\end{document}
"""

def latex_document(longtables, head=None, foot=DOC_FOOT, inter=INTER, portable=False):
    """
    Joins longtables into one complete LaTeX document.

    Parameters
    ----------
    longtables : dict or list
        LaTeX longtable code, e.g. from csv_2_longtable.
    head : str, optional
        Start of the document. The default is a plain article that loads
        autotables.sty (or standard packages only, if portable).
    foot : str, optional
        End of the document.
    inter : str, optional
        Content between longtables.
    portable : bool, optional
        True if the longtables were made with compact_header=False and
        col_type_shortcut=False. The default is False.

    Returns
    -------
    str
        The LaTeX document.

    """
    if isinstance(longtables, dict):
        longtables = list(longtables.values())
    if head is None:
        head = DOC_HEAD_PORTABLE if portable else DOC_HEAD
    return head + inter.join(longtables) + foot

def write_longtable_files(longtables, out_dir, all_fn="all_tables.tex",
                          doc_fn="document.tex", portable=False, ext=".tex"):
    """
    Writes longtables to files, in three forms:
        (1) each table in its own file, named after its key
        (2) all tables in one file, to \\input into a document of your own
        (3) a complete document that can be compiled as is
    Also puts a copy of autotables.sty next to them (unless portable).

    Parameters
    ----------
    longtables : dict
        Keys are table names or CSV file paths, values are longtable LaTeX code.
    out_dir : str
        Directory to write the files to.
    all_fn : str, optional
        File name for (2). Empty to skip.
    doc_fn : str, optional
        File name for (3). Empty to skip.
    portable : bool, optional
        True if the longtables were made with compact_header=False and
        col_type_shortcut=False. The default is False.
    ext : str, optional
        Extension for the table files. The default is ".tex".

    Returns
    -------
    files : list
        Paths of the files written.

    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for name, lt in longtables.items():
        files.append(out_dir / (Path(name).stem + ext))
        files[-1].write_text(lt, encoding="utf-8")
    if all_fn:
        files.append(out_dir / all_fn)
        files[-1].write_text(INTER.join(longtables.values()), encoding="utf-8")
    if doc_fn:
        files.append(out_dir / doc_fn)
        files[-1].write_text(latex_document(longtables, portable=portable), encoding="utf-8")
    if not portable and STY_FILE.exists():
        files.append(out_dir / STY_FILE.name)
        shutil.copyfile(STY_FILE, files[-1])
    return [str(f).replace("\\", "/") for f in files]

#=============================================================================
# EXCEL TO LONGTABLES
#=============================================================================

def xl_2_longtable_multifiles(excel_in, out_dir="", config=None,
                                      autowidth=False, ext=".txt"):
    """
    Converts workbooks into *default* longtable(s). Writes tables to own files.

    Parameters
    ----------
    excel_in : str
        Name of Excel file.
    out_dir : str, optional
        Directory to output the files. The default is "".
    config : TableConfig or dict, optional
        Options used for every sheet. The default is the default options.
    autowidth : bool
        Whether or not to estimate column widths. Default is False.
    ext : str, optional
        Extension for each file. The default is ".txt".

    Returns
    -------
    None.

    """
    lt_dict = xl_2_longtable(excel_in,config,autowidth)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for sheet, lt in lt_dict.items():
        lt_fn = Path(excel_in).stem + "-" + sheet + ext
        f = open(out_dir / lt_fn, "w", encoding="utf-8")
        f.write(lt)
        f.close()

def xl_2_longtable_file(excel_in, file_out, config=None,
                                autowidth=False,
                                begin="",inter="\n\n",end=""):
    """
    Converts workbook into *default* LaTeX Longtable(s). Writes to one file.

    Parameters
    ----------
    excel_in : str
        Name of Excel file.
    file_out : str
        Name of file to output LaTeX longtable code to.
    config : TableConfig or dict, optional
        Options used for every sheet. The default is the default options.
    autowidth : bool
        Whether or not to estimate column widths. Default is False.
    begin : str, optional
        Start of file. The default is "".
    inter : str, optional
        Content between longtables. The default is "\n\n".
    end : str, optional
        Ending content of file. The default is "".

    Returns
    -------
    None.

    """
    lt_dict = xl_2_longtable(excel_in,config,autowidth)
    lt_list = list(lt_dict.values())
    lt_content = begin + inter.join(lt_list) + end
    Path(file_out).parent.mkdir(parents=True, exist_ok=True)
    f = open(file_out, "w", encoding="utf-8")
    f.write(lt_content)
    f.close()

def xl_2_longtable(excel_in,config=None,autowidth=False):
    """
    Converts excel workbook file into *default* LaTeX longtables.

    Parameters
    ----------
    excel_in : str
        File name of Excel file to convert to LaTeX
    config : TableConfig or dict, optional
        Options used for every sheet. The "default" column of its
        config_header sets the options of every column not listed by name.
        The default is the default options.
    autowidth : bool
        Whether or not to estimate column widths. Default is False.

    Returns
    -------
    lt_dict : dict
        Dictionary where keys are sheets name and values are LaTeX code.

    """
    xl_sht_dict = pd.read_excel(excel_in, sheet_name=None, keep_default_na=False, dtype=object)
    lt_dict = {}
    for sheet_name, sheet_df in xl_sht_dict.items():
        sheet_config = config_df_to_default(sheet_df, config, autowidth)
        sheet_config.label = sheet_name
        sheet_config.caption = "caption for " + sheet_name
        lt_dict[sheet_name] = build_longtable(sheet_df,sheet_config)
    return lt_dict
