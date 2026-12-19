# -*- coding: utf-8 -*-
"""
A naive attempt at LaTeX table automation.

@author: (name removed)
"""
import pandas as pd
import re
import math
import json
import sys
from pathlib import Path
from string import ascii_uppercase
import copy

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
        self.styler = []
        self.styler_head = []
        self.config_header = {"default" : TableColumnConfig()}
    
    def from_dict(self, config_dict):
        for k, v in self.__dict__.items():
            if k in config_dict:
                setattr(self, k, config_dict[k])
        if "config_header" in config_dict:
            config_head = config_dict["config_header"]
            if isinstance(config_head, dict):
                for col, col_config in config_head.items():
                    if isinstance(col_config, dict):
                        config_head[col] = TableColumnConfig()
                        config_head[col].from_dict(col_config)
            elif head_config_is_csv_fn(config_head):
                config_head_fn = config_head
                config_head_df = pd.read_csv(config_head_fn, keep_default_na=False, 
                                              na_values=["nan"], dtype=str, index_col='col_name')
                config_head = config_head_df.T.to_dict(orient='dict')
                for col, col_config in config_head.items():
                    config_head[col] = TableColumnConfig()
                    config_head[col].from_dict(col_config)
        self.config_header = config_head
        
    def update_from_head(self, head):
        for c in head:
            if c not in self.config_header.keys():
                self.config_header[c] = TableColumnConfig()
    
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
        self.rotated = False
    def from_dict(self, config_col_dict):
        for k, v in self.__dict__.items():
            if k in config_col_dict:
                setattr(self, k, config_col_dict[k])
    def to_dict(self):
        return copy.deepcopy(vars(self))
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
        Note: assumes commented col types below are defined in your LaTeX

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
        ######### Column types that should be defined in ur LaTex code ##########
        # % unintuitively, b means cells content at top. p is opposite
        # % todo: change to make more intuitive?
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
        if halign:
            if (halign == "raggedright") or (halign == "left") or (halign.upper() == "L"):
                ct1 = "L"
            elif (halign == "raggedleft") or (halign == "right") or (halign.upper() == "R"):
                ct1 = "R"
            elif (halign == "centering") or (halign == "center") or (halign.upper() == "C"):
                ct1 = "C"
            else:
                print("error: horizontal alignment not known")
        else:
            ct1 = None
        if valign:
            if (valign.upper() == "P") or (valign.upper() == "M") or (valign.upper() == "B"):
                ct2 = valign.upper()
            else:
                print("error: valign not p, m, or b")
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
            print("error: can't determine column type from input")
            return None

#=============================================================================
# Rudimentary Style Commands
#=============================================================================
def apply_command(df, cmd, cond=None, rows=None, cols=None):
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

    Returns
    -------
    df : pandas.DataFrame
        Output modified dataframe.

    """
    if cond:
        func = lambda x : cmd(x) if cond(x) else x
    else:
        func = lambda x : cmd(x)
    
    if not cols:
        cols = list(df.columns.values)
    elif isinstance(cols,list):
        cols = df.index.intersection(cols).values
    
    if not rows:
        rows = list(df.index.values)
    elif isinstance(rows,list):
        rows = df.index.intersection(rows).values
        
    df.loc[rows,cols] = df.loc[rows,cols].applymap(func)
    
    return df

#================================
# Some basic commands
#================================

##### Command that should be defined in latex ###########
# \newcounter{rot_deg}
# \newcommand{\rotateAndPad}[4]{\textbf{%
#     \setcounter{rot_deg}{#2}\addtocounter{rot_deg}{270}%
#     \hspace{#3}%
#     \rotatebox{90}{\hspace{#4}\rotatebox{\value{rot_deg}}{#1}\hspace{#4}}%
#     \hspace{#3}%
# }}
################################################ 
rotate = lambda text, degree, hpad="0.2in", vpad="0.2in" : fr"\rotateAndPad{{{text}}}{{{int(degree)}}}{{{hpad}}}{{{vpad}}}"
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
lthcMulti_styler_head = {
    "cols" : lambda df: df.index,
    "cmd" : lambda x : lthc(x)
}

lthc = (lambda first_vline, vline, col_type, c_head :
        fr"\lthc{{{first_vline}{col_type}{vline}}}{{{c_head}}} &" + "\n")

lthcRot = (lambda first_vline, vline, col_type, c_head, vpad : 
           fr"\lthcRot{{{first_vline}{col_type}{vline}}}{{{c_head}}}{{{vpad}}} &" + "\n")

#=============================================================================
# Build longtable
#=============================================================================

def build_longtable(df_in, config=None, compact_header=True): 
    """
    Converts table data into LaTeX longtable.
    
    Parameters
    ----------
    df : pandas.DataFrame
        Table data to convert into LaTeX longtable.
    config : dictionary, optional
        Configuration data for longtable.
    compact_header : bool, optional
        Whether to use compact header format. Default is True.
        Requires external commands to be defined.
    Returns
    -------
    lt : str
        LaTex text / code generated from dataframe.

    """    
    
    # cdf= pd.DataFrame([df.columns.values],
    #                columns=df.columns.values)
    # df = pd.concat([cdf,df], sort=False)
    df = df_in.copy() 
    if not config:
        config = TableConfig()
    head = list(df.head())
    # populate config with defaults for any missing options
    config.update_from_head(head)
    
    label = config.label
    caption = config.caption
    tabcolsep = config.tabcolsep
    font_size = config.font_size
    landscape = config.landscape
    config_header = config.config_header
    styler = config.styler
    styler_head = config.styler_head
    for c in styler:
        df = apply_command(df, c.get("cmd"), c.get("cond"), 
                      c.get("rows"), c.get("cols"))
    
    # build long table header
    # case where header config is filename
    label = re.sub(r'[^a-zA-Z0-9:]', '', label)
    caption = text_to_latex(caption)
    if compact_header:
        lt_header = build_lt_header_compact(head, config_header, styler_head, caption, label)
    else:
        lt_header = build_lt_header(head, config_header, styler_head, caption, label)
    
    # build long table body
    # clean dataframe e.g. prepare text as LaTex
    df = df_clean_for_longtable(df)  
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
    if landscape:
        lt = r"\begin{landscape}" + "\n" + r"\begin{rotatepage}" + "\n" + lt + r"\end{rotatepage}" + "\n" + r"\end{landscape}" + "\n"
    return lt

def build_lt_header(head, config_header=None, styler=None, caption="caption", label="label"):
    """
    Creates LaTeX longtable header from configuration parameters.
    NOTE: For multicolumns, set empty column headers in workbook to be "Delete"

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable. See head_config_gen_default for example. The default is None.
    styler : list
        List of commands to apply to header column names. See apply_command function. Default is None.
    caption : str
        Caption for longtable. Default is "caption".
    label : str
        Label for longtable. Default is "label".

    Returns
    -------
    lt_header : str
        LaTeX longtable header

    """
    if styler == None:
        styler = []
    if config_header == None:
        config_header = {}
    # adjusts header configuration by adding any missing columns
    for c in head:
        if c not in config_header:
            config_header[c] = TableColumnConfig()
    head_cnt = len(head)
    ## body, caption, and label
    lt_header = r"\begin{longtable}[H]{|" + "\n"
    for c in head:     
        lt_header += "    " + config_header[c].get_col_type_body(True) + str(config_header[c].vline) + "\n"
    lt_header += "}\n\n"
    caption = r"\caption{" + caption + "}"
    label = r"\label{" + label + r"}"
    lt_header += caption + "\n" + label + "\n\n"
    
    ## firsthead
    firsthead = ""
    firsthead += r"\\ \hline" + "\n" + r"\rowcolor[gray]{.85} " + "\n"
    # apply style
    style_head = pd.Series(head)
    for c in styler:
        style_head[c.get("cols")] = style_head.apply(c.get("cmd"))[c.get("cols")]
    for i, c in enumerate(head):
        if c[:6] == "Delete" or c == "default": continue # "Delete" use for multicolumns
        c_head = "" if ("Unnamed" in c) else style_head[i]
        if config_header[c].rotated.upper()=="TRUE":
            c_head = rotate(c_head,"90")
        first_vline = "" if (i != 0) else "|"
        firsthead += (r"\multicolumn{" + str(int(config_header[c].multicol_head))
                  + "}{" + first_vline + config_header[c].get_col_type_head(True) + r"|}")
        firsthead += r"{" + c_head + "} &\n"
    firsthead = firsthead[:-2] + "\n" +  r"\\ \hline" + "\n"
    firsthead += r"\endfirsthead" + "\n\n"
    lt_header += firsthead
    
    ## head
    head = ""
    head += """\multicolumn{""" + str(head_cnt) + r"""}{r}{\tablename\ \thetable\ -- \textit{Continued from previous page}}""" + "\n"
    head += firsthead.replace(r"\endfirsthead", r"\endhead")
    lt_header += head
    
    ## foot and lastfoot
    lt_header += r"""\multicolumn{""" + str(head_cnt) + r"}{r}{\textit{Continued on next page}} \\ \endfoot" + "\n"
    lt_header += r"\endlastfoot" + "\n\n"
    
    return lt_header



def build_lt_header_compact(head, config_header=None, styler=None, caption="caption", label="label"):
    """
    Creates LaTeX compact longtable header from configuration parameters.
    NOTE: For multicolumns, set empty column headers in workbook to be "Delete"

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable. See head_config_gen_default for example. The default is {}.
    styler : list
            List of commands to apply to header column names. See apply_command function. Default is [].
    caption : str
        Caption for longtable.
    label : str
        Label for longtable.
    caption : str
        Caption for longtable. Default is "caption".
    label : str
        Label for longtable. Default is "label".

    Returns
    -------
    lt_header : str
        LaTeX longtable header

    """
    ######### Should be defined in ur LaTex code, class file, w/e #######
    # % shortcut for typical header cell that is bold + centered
    #
    # \newcommand{\lthc}[2]{
    # \multicolumn{1}{#1}{\textbf{#2}}
    # }
    # % shortcut for typical header cell that is also multicolumn'ed
    # \newcommand{\lthcMulti}[3]{
    # \multicolumn{#1}{#2}{\textbf{#3}}
    # }
    # % shortcut for typical header cell that is also rotated 90 degrees
    # \newcommand{\lthcRot}[3]{
    # \multicolumn{1}{#1}{\textbf{\rotateAndPad{#2}{90}{0in}{#3}}}
    # }
    #
    # % for defining column widths in one place
    # % use rcmd or renewcommand for each table, etc.
    # \newcommand{\cwA}{0.2in}
    # ...
    # \newcommand{\cwZ}{0.2in}
    #
    # % shortcut for renewcommand
    # \newcommand{\rcmd}[2]{\renewcommand{#1}{#2}} 
    #
    # % number of column, used for header + footer text
    # \newcommand{\colNum}{1}
    #
    # % command for header row of long tables. use renewcommand for each table, etc.
    # % (not much value using unless header row is very complex)
    # \newcommand{\ltheadrow}{
    #     \lthc{|C{\cwOne}|}{col1} & 
    #     \lthc{C{\cwTWo}|}{column2} &
    #     \lthc{C{\cwThree}|}{column3} &
    #     \lthc{C{\cwFour}|}{col4} &
    #     \lthc{C{\cwFive}|}{column5}
    # }
    #
    # % shortcut for typical head + foot code portion of long tables
    # \newcommand{\ltHeadFoot}[2]{
    #     % #1 - number of columns (be careful if header row contains multicolumns)
    #     % #2 - header row (usual going to use \ltheadrow above)
    #     % first head
    #     \rowcolor[gray]{0.85}
    #     #2 
    #     \\ \hline \endfirsthead
    #     % head
    #     \multicolumn{#1}{r}%
    #     {\tablename\ \thetable\ -- \textit{Continued from previous page}} \\ \hline
    #     \rowcolor[gray]{0.85}
    #     #2 % e.g.\ltheadrow
    #     \\ \hline \endhead
    #     % foot
    #     \multicolumn{#1}{r}{\textit{Continued on next page}} \\
    #     \endfoot
    #     \endlastfoot
    # }
    ######################################################################
    if styler == None:
        styler = []
    if config_header == None:
        config_header = {}    
    # adjusts header configuration by adding any missing columns
    for c in head:
        if c not in config_header:
            config_header[c] = TableColumnConfig()
    head_cnt = len(head)
    # build dict for column widths
    cws = {}
    for i, c in enumerate(head):
        cw = r"\cw" + ascii_uppercase[i]
        w = config_header[c].width_body
        config_header[c].width_body = cw
        cws[cw] = w
    ## body, caption, and label
    lt_header = r"% Number of columns" + "\n" + r"\rcmd{\colNum}{" + str(head_cnt) + "}\n"
    lt_header += r"% Define column widths" + "\n"
    for key, val in cws.items():
        lt_header += r"\rcmd{" + key + "}{" + val + "}\n"
    lt_header += r"\begin{longtable}[H]" + "\n    {|"
    lt_header += build_column_format(head, config_header)
    lt_header += "}\n"
    caption = r"\caption{" + caption + "}"
    label = r"\label{" + label + r"} \\ \hline"
    lt_header += "    " + caption + "\n    " + label + "\n"
    # head
    style_head = pd.Series(head)
    for c in styler:
        style_head[c.get("cols")] = style_head.apply(c.get("cmd"))[c.get("cols")]
    headfoot = r"\ltHeadFoot{\colNum}{" + "\n"
    for i, c in enumerate(head):
        if c[:6] == "Delete" or c == "default": continue # "Delete" use for multicolumns
        c_head = "" if ("Unnamed" in c) else style_head[i]
        multicolnum = config_header[c].multicol_head
        col_type = config_header[c].get_col_type_head(True)
        rot = config_header[c].rotated.upper()
        vline = config_header[c].vline
        first_vline = "" if (i != 0) else "|"
        if int(multicolnum) > 1:
            c_head = lthcMulti(multicolnum, first_vline, vline, col_type, c_head)
            if rot=="TRUE":
                c_head = rotate(c_head,"90")
        elif rot=="TRUE":
            c_head = lthcRot(first_vline, vline, col_type, c_head, "0.5em")
        else:
            c_head = lthc(first_vline, vline, col_type, c_head)
        headfoot += "    " + c_head

    headfoot = headfoot[:-2] + "\n}\n"
    lt_header += headfoot
    
    return lt_header

def build_lt_body(df):
    """
    Converts table data into LaTeX longtable body.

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
    stop = False
    cmd= False
    #===================================================================
    for i, r in df.iterrows():
        row_latex = r""
        # ******************************************************
        for j, c in enumerate(r):
            # cell checks
            if str(c) == "STOP":
                stop = True
                break
            elif str(c) == "SKIPSKIP":
                continue
            elif str(c) == "CMDCMDCMD": # for cells that are filled with command
                cmd = True
                break
            if j != 0:
                row_latex = row_latex + r" & " + str(c)
            else:
                row_latex += str(c)
        # ******************************************************
        if stop:
            row_latex = ""
            break
        elif cmd:
            row_latex += "\n"
        else:   
            row_latex += r" \\ \hline" + "\n"
            
        body += row_latex
    return body
    #===================================================================

#====================================
# Build Longtable "sub" functions
#====================================

def build_column_format(head, config_header):
    """
    Builds LaTeX table column format, i.e. \begin{TABLE ENVIRONMENT}[POSITION]{COLUMN FORMAT}

    Parameters
    ----------
    head : list
        Ordered list of longtable header / columns.
    config_header : dictionary
        Header configuration for longtable. See head_config_gen_default for example. The default is {}.

    Returns
    -------
    column_format : str
        The column format.

    """
    column_format = ""
    for c in head:     
        col_type = config_header[c].get_col_type_body(True)
        column_format += col_type + str(config_header[c].vline)
    return column_format

def df_clean_for_longtable(df):
    """
    Prepares content of dataframe for LaTeX code.

    Parameters
    ----------
    df : pandas.DataFrame
        Table data being cleaned.

    Returns
    -------
    df_new : pandas.DataFrame
        "Cleaned" table data, ready for LaTeX.

    """
    df_new = df.copy()
    df_new = df_new.dropna(axis=1, how="all")
    df_new = df_new.dropna(axis=0, how="all")
    for c in list(df.head()):
        df_new = df.rename(columns={c: text_to_latex(c)})
    for i, r in df.iterrows():        
        for j, c in enumerate(r):
            df_new.iloc[i, j] = text_to_latex(str(df.iloc[i, j]))
            if type(c) == float and (not math.isnan(c)):
                df_new.iloc[i, j] = "{:.2f}".format(c)
    return df_new

def text_to_latex(text):
    """
    Converts text into LaTeX compatible format.
    i.e. changing elements that need to be defined a certain way for LaTeX
    Note: Not comprehensive. Only updating as needed.
    Parameters
    ----------
    text : str
        Text to convert to LaTeX. 
        Note: shouldn't already have any LaTeX artifacts.

    Returns
    -------
    str
        LaTeX code / text.

    """
    if text == "nan":
        return ""
    else:
        if "%" in text:
            text = re.sub(r"%", r"\%", text)
            # text = re.sub(r"[^\\]%", r"\%", text)
            # pos = text.find("%")
            # if text[pos-1] != "\\":
            #     text = text.replace("%", r"\%")
        if "&" in text:
            # text = re.sub(r"[^\\]&", r" \&", text)
            text = re.sub("&", r"\&", text)
        if "μ" in text:
            text = text.replace("μ", r"$\mu$")
        if "" in text:
            text = text.replace("Δ", r"$\delta$")
        if "_" in text:
            text = text.replace("_", r"\_")
        if "\n" in text:
            text = text.replace("\n", " \\newline ")
        # if "Unnamed" in text:
        #     text = " "
    return text

#=============================================================================
# Lontable configuration read and write
#=============================================================================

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
    with open(config_fn,"r") as config_f:
       config_tbls = json.loads(config_f.read())
       config_tbls_out = {}
       for f in config_tbls.keys():
               config_dict = config_tbls[f]
               config = TableConfig()
               config.from_dict(config_dict)
               config_tbls_out[f.replace("\\","/")] = config
       return config_tbls_out

def config_write(config_tbls, config_fn = "config.json", 
                                     config_header_fn="config_header.csv"):
    """
    Writes LaTeX table configuration data. By default, writes header config data to CSV.

    Parameters
    ----------
    config_tbls : dict
        Configuration data.
    config_fn : str, optional
        Name of JSON file with configuration data. The default is "config.json".
    config_header_fn : str, optional
        File name of CSV where header config is written. The default is "config_header.csv".

    Returns
    -------
    None.

    """
    main_config_head = {"default" : TableColumnConfig()}
    config_fn = config_fn.replace("\\","/")
    config_header_fn = config_header_fn.replace("\\","/")
    
    
    for f,c in config_tbls.items():
        config_dict = config_tbls[f].to_dict()   
        config_head = config_dict["config_header"]
        # do a check for head file names
        if head_config_is_csv_fn(config_head):
            config_head_df = pd.read_csv(config_head, keep_default_na=False, 
                                         na_values=["nan"], dtype=str, index_col='col_name')
            config_head = config_head_df.T.to_dict(orient='dict')
        # do a check for header filename
        if config_header_fn: 
            config_tbls[f].config_header = config_header_fn
            main_config_head = {**main_config_head, **config_head} 
    
    config_tbls_dict = {}
    for f,c in config_tbls.items():
        config_tbls_dict[f] = c.to_dict()
   
       # simply just not going to write lambda functions
        del config_tbls_dict[f]["styler"] 
        del config_tbls_dict[f]["styler_head"]
   
    config_f = open(config_fn,"w")
    json.dump(config_tbls_dict, config_f, indent = 4)
    config_f.close()
    # write seperate header file
    if config_header_fn:  
        df_col_config = pd.DataFrame.from_dict(main_config_head, dtype="str").T
        df_col_config.index.rename("col_name", inplace=True)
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
    for f in csv_in:
        df = pd.read_csv(f, keep_default_na=False, na_values=[""," ", "-"], dtype=str)
        config = config_df_to_default(df)
        config.label = "tab:" + Path(f).stem
        config.caption = "caption for " + Path(f).stem
        config_tbls[f.replace("\\","/")] = config
    return config_tbls

def config_csv_to_update_default(csv_in, config_tbls):
    """
    Update LaTeX table config data, according to data in CSV(s)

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
    # remove data from config not in CSV list
    deleted =  set(config_tbls.keys()) - set(csv_in)
    for t in deleted:
        config_tbls.pop(t,None)
    for f in csv_in:
        config_tbls[f].label = "tab:" + Path(f).stem
        config_tbls[f].caption = "caption for " + Path(f).stem
        df = pd.read_csv(f, keep_default_na=False, na_values=[""," ", "-"], dtype=str)
        head = list(df.head())
        if f not in config_tbls.keys():
            config_tbls[f] = TableConfig()
            config_tbls[f].update_from_head(head)
    return config_tbls

def config_df_to_default(df, config=None, autowidth=False):
    head = list(df.head())
    config = TableConfig()
    config.update_from_head(head)
    if autowidth:
        config.config_header = table_auto_col_widths(df, config.config_header)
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

    Parameters
    ----------
    csv_config_data : dict
        LaTeX table(s) configuration data.

    Returns
    -------
    csv_config_data : dict
        LaTeX table configuration data with updated widths.

    """
    for csv_fn, config in csv_config_data.items():
        df = pd.read_csv(csv_fn, keep_default_na=False, na_values=[""," ", "-"], dtype=str)
        head_cfg = csv_config_data[csv_fn].config_header # could be filename or dict
        if head_config_is_csv_fn(head_cfg): 
            df_head_cfg = pd.read_csv(head_cfg, keep_default_na=False, 
                                    na_values=['nan'], dtype=str, index_col='col_name')
            head_cfg = df_head_cfg.T.to_dict(orient='dict')
        head_cfg_auto_widths = table_auto_col_widths(df, head_cfg)
        csv_config_data[csv_fn].config_header = head_cfg_auto_widths
    return csv_config_data

def table_auto_col_widths(df, head_config=None, 
                          char_thresh=10, multiplier_const=0.5):
    """
    Approximates good widths for LaTeX table columns based on table data.

    Parameters
    ----------
    df : pandas.DataFrame
        Table data.
    head_config : dict, optional
        Table head configuration data. The default is {}.
    char_thresh : int, optional
        Upper limit of chars to consider. The default is 10.
    multiplier_const : int, optional
        Multiplied by character count for determining width. The default is 0.5.
    
    Returns
    -------
    head_config : dict
        Table head configuration table with updated widths.

    """
    #todo: head_config_in should either have no default or have proper handeling
    #      for when no input is entered (right now it doesn't work)
    head = list(df.head())
    if not head_config:
        head_config = {}
        for c in head:
            head_config[c] = TableColumnConfig()
    head_config_cols = list(head_config.keys())
    for c in head_config_cols:
        # figure out width
        if c in head:
            col_width = "5.0em" # default
            if "Unnamed" in c: # for no name cols, pandas sets as "Unnamed: x"
                text = ""
            else:
                text = c
            w_frm_col_body = auto_width(list(df[c]), char_thresh, multiplier_const)
            w_frm_col_head = auto_width(str(text), char_thresh, multiplier_const)
            if  head_config[c].rotated.upper()=="FALSE":
                if float(w_frm_col_body[:-2]) > float(w_frm_col_head[:-2]):
                    col_width = w_frm_col_body
                else:
                    col_width = w_frm_col_head
            elif head_config[c].rotated.upper()=="TRUE":
                approx_w_for_vert = "0.8em" #em
                if float(w_frm_col_body[:-2]) > float(approx_w_for_vert[:-2]):
                    col_width = w_frm_col_body
                else:
                    col_width = approx_w_for_vert
            head_config[c].width_body = col_width
            # head_config[c]["width_head"] = col_width
    return head_config

def auto_width(lst, char_thresh = 10, multiplier_const=0.5):
    """
    Calculates approx width for LaTeX table column based on charcter and word counts.

    Parameters
    ----------
    lst : list
        List of values, presumably from a column.
    char_thresh : int, optional
        Upper limit of chars to consider. The default is 10.
    multiplier_const : int, optional
        Multiplied by character count for determining width. The default is 0.5.

    Returns
    -------
    TYPE
        LaTeX width with "em" units.

    """
    widths = []
    if type(lst) == str:
        lst = [lst]
    for i in lst:
        char_cnt = len(str(i))
        word_list = str(i).split(" ")
        word_cnt = len(word_list)
        if word_cnt == 1 or char_cnt <= char_thresh:
            sz = max(round(char_cnt * multiplier_const,4), 0.1)
            widths.append(sz)
        if word_cnt >= 2 and char_cnt > char_thresh:
            widths.append(float(auto_width(word_list)[:-2]))
    return str(max(widths)) + "em"

#=============================================================================
# CSV TO LONGTABLES
#=============================================================================
def csv_2_longtable(csv_config_data,compact_header=True):
    """ 
    Converts CSV(s) into LaTeX longtable(s) with configuration data.
    See 'df_2_longtable' for details.
    
    Parameters
    ----------
    csv_config_data : dict, optional
        Longtable configuration data. Keys are CSV file paths, values are config data.
    compact_header : bool, optional
        Whether to use compact header format. Default is True.
        Requires external commands to be defined.
    Returns
    -------
    longtables : dictionary
        Key are CSV file paths, values are longtable LaTeX code.

    """
    longtables = {}
    for csv_fn, config in csv_config_data.items():
        df = pd.read_csv(csv_fn, keep_default_na=False, na_values=[""," ", "-"], dtype=str)
        cfg = csv_config_data[csv_fn]
        longtables[csv_fn] = build_longtable(df, cfg, compact_header)
    return longtables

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
    autowidth : bool
        Whether or not to estimate column widths. Default is False.
    ext : str, optional
        Extension for each file. The default is ".txt".

    Returns
    -------
    None.

    """
    lt_dict = xl_2_longtable(excel_in,config,autowidth)
    for sheet, lt in lt_dict.items():
        lt_fn = Path(excel_in).stem + "-" + sheet + ext
        f = open(out_dir + "/" + lt_fn, "w", encoding="utf-8")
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
    autowidth : bool
        Whether or not to estimate column widths. Default is False.

    Returns
    -------
    lt_dict : dict
        Dictionary where keys are sheets name and values are LaTeX code.

    """
    xl_sht_dict = pd.read_excel(excel_in, sheet_name=None, keep_default_na=False)
    lt_dict = {}
    for sheet_name, sheet_df in xl_sht_dict.items():
        config = config_df_to_default(sheet_df, config, autowidth)
        config.label = sheet_name
        config.caption = "caption for " + sheet_name
        lt_dict[sheet_name] = build_longtable(sheet_df,config)
    return lt_dict
