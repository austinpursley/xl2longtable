# -*- coding: utf-8 -*-
import copy
import pandas as pd
import pytest
import tools_latex as tlx
from latex_lint import lint, sty_commands, STANDARD

def df3():
    return pd.DataFrame({"A": ["1", "2"], "B": ["x", "y"], "C": ["p", "q"]}, dtype=object)

def body_of(lt):
    return lt.split("\n}\n", 1)[1].replace("\n\\end{longtable}\n", "")

#---------------------------------------------------------------- column types
def test_column_types():
    c = tlx.TableColumnConfig()
    assert c.get_col_type_body() == r"\CM{5.0em}"
    assert c.get_col_type_body(False) == r">{\centering\arraybackslash}m{5.0em}"
    c.halign_body, c.valign_body = "left", "p"
    assert c.get_col_type_body() == r"\LP{5.0em}"
    c.halign_head, c.valign_head, c.width_head = "r", "b", "9em"
    assert c.get_col_type_head() == r"\RB{9em}"

def test_bad_alignment_is_an_error():
    # 2022: printed "error" and then crashed on an undefined variable
    c = tlx.TableColumnConfig()
    c.halign_body = "middle"
    with pytest.raises(ValueError):
        c.get_col_type_body()

#------------------------------------------------------------------- the body
def test_plain_rows():
    assert body_of(tlx.build_longtable(df3())) == "1 & x & p \\\\ \\hline\n2 & y & q \\\\ \\hline\n"

def test_command_row_does_not_leak_into_later_rows():
    # 2022: after one CMDCMDCMD row, every later row lost its \\ \hline
    df = pd.DataFrame({"A": [r"\hline", "1"], "B": ["CMDCMDCMD", "x"], "C": ["", "p"]}, dtype=object)
    assert body_of(tlx.build_longtable(df)) == "\\hline\n1 & x & p \\\\ \\hline\n"

def test_command_row_is_not_escaped():
    df = pd.DataFrame({"A": [r"\multicolumn{2}{|c|}{50% & more_}"], "B": ["CMDCMDCMD"]}, dtype=object)
    assert body_of(tlx.build_longtable(df)) == "\\multicolumn{2}{|c|}{50% & more_}\n"

def test_skip_in_first_column():
    # 2022: left a stray "&" at the start of the row
    df = pd.DataFrame({"A": ["SKIPSKIP"], "B": [r"\multicolumn{2}{|c|}{wide}"], "C": ["z"]}, dtype=object)
    assert body_of(tlx.build_longtable(df, {"escape": "none"})) == "\\multicolumn{2}{|c|}{wide} & z \\\\ \\hline\n"

def test_stop_row():
    df = pd.DataFrame({"A": ["1", "STOP", "notes"], "B": ["x", "", "junk"]}, dtype=object)
    assert body_of(tlx.build_longtable(df)) == "1 & x \\\\ \\hline\n"

def test_empty_rows_and_unnamed_empty_columns_are_dropped():
    # 2022: the code for this existed but its result was thrown away
    df = pd.DataFrame({"A": ["1", None, "2"], "Unnamed: 1": [None, None, None],
                       "Unnamed: 2": ["k", None, None]}, dtype=object)
    lt = tlx.build_longtable(df)
    assert r"\rcmd{\colNum}{2}" in lt
    assert body_of(lt) == "1 & k \\\\ \\hline\n2 &  \\\\ \\hline\n"

def test_numbers_dates_and_blanks():
    import datetime
    df = pd.DataFrame({"A": [1, 2], "B": [0.5, float("nan")],
                       "C": [datetime.datetime(2027, 3, 1), None]}, dtype=object)
    assert body_of(tlx.build_longtable(df)) == "1 & 0.50 & 2027-03-01 \\\\ \\hline\n2 &  &  \\\\ \\hline\n"
    assert "0.500" in tlx.build_longtable(df, {"float_format": "{:.3f}"})

#----------------------------------------------------------------- the header
def test_header_names_are_escaped():
    # 2022: only the last column name was, and only in a copy nobody used
    df = pd.DataFrame({"Cost_$": ["1"], "50%": ["2"]}, dtype=object)
    lt = tlx.build_longtable(df)
    assert r"{Cost\_\$}" in lt and r"{50\%}" in lt

def test_building_twice_gives_the_same_answer_and_leaves_config_alone():
    # 2022: building replaced the widths in the config with \cwA, \cwB, ...
    config = tlx.TableConfig()
    config.update_from_head(["A", "B", "C"])
    config.config_header["A"].width_body = "3em"
    before = copy.deepcopy(config.to_dict())
    first = tlx.build_longtable(df3(), config)
    second = tlx.build_longtable(df3(), config)
    assert first == second
    assert config.to_dict() == before
    assert r"\rcmd{\cwA}{3em}" in first

def test_more_than_26_columns():
    # 2022: IndexError, there are only 26 letters
    df = pd.DataFrame({"c%d" % i: ["x"] for i in range(30)}, dtype=object)
    lt = tlx.build_longtable(df)
    assert r"\rcmd{\cwAA}{5.0em}" in lt and r"\CM{\cwAD}|" in lt
    assert lint(lt, STANDARD | sty_commands()) == []

def test_rotation_forms():
    df = pd.DataFrame({"A": ["1"], "B": ["2"], "C": ["3"]}, dtype=object)
    config = {"config_header": {"A": {"rotation_head": 90},
                                "B": {"rotation_head": 45, "hpad_head": "1pt", "vpad_head": "2pt"},
                                "C": {"rotation_head": 0}}}
    lt = tlx.build_longtable(df, config)
    assert r"\lthcRot{|\CM{\cwA}|}{A}{0.5em}" in lt
    assert r"\lthc{\CM{\cwB}|}{\rotateAndPad{B}{45}{1pt}{2pt}}" in lt
    assert r"\lthc{\CM{\cwC}|}{C}" in lt

def test_old_rotated_true_false_still_works():
    # configuration files written in 2022 say "rotated", not "rotation_head"
    for value, expected in (("TRUE", 90), (True, 90), ("FALSE", 0), (False, 0)):
        assert tlx.TableColumnConfig().from_dict({"rotated": value}).rotation_head == expected

def test_columns_start_from_the_default_column():
    config = tlx.TableConfig().from_dict({"config_header": {
        "default": {"width_body": "2em", "halign_body": "l", "rotation_head": 90},
        "B": {"rotation_head": 0}}})
    config.update_from_head(["A", "B"])
    a, b = config.config_header["A"], config.config_header["B"]
    assert (a.width_body, a.halign_body, a.rotation_head) == ("2em", "l", 90)
    assert (b.width_body, b.halign_body, b.rotation_head) == ("2em", "l", 0)

def test_multicolumn_header():
    df = pd.DataFrame({"Name": ["a"], "Limits": ["1"], "Delete": ["2"]}, dtype=object)
    lt = tlx.build_longtable(df, {"config_header": {"Limits": {"multicol_head": 2, "width_head": "9em"}}})
    assert r"\lthcMulti{2}{\CM{9em}|}{Limits}" in lt
    assert "{Delete}" not in lt
    assert lint(lt, STANDARD | sty_commands()) == []

def test_multicolumn_header_is_worked_out_from_delete_columns():
    # with no configuration at all: the span is found from the "Delete"
    # columns, and the header is as wide as the columns under it
    df = pd.DataFrame({"Name": ["a"], "Limits": ["1"], "Delete": ["2"], "Delete.1": ["3"], "End": ["4"]}, dtype=object)
    lt = tlx.build_longtable(df)
    assert r"\lthcMulti{3}{\CM{\dimexpr\cwB+\cwC+\cwD+4\tabcolsep+2\arrayrulewidth\relax}|}{Limits}" in lt
    assert lint(lt, STANDARD | sty_commands()) == []
    portable = tlx.build_longtable(df, compact_header=False, col_type_shortcut=False)
    assert r"m{\dimexpr5.0em+5.0em+5.0em+4\tabcolsep+2\arrayrulewidth\relax}" in portable

def test_column_overrides_apply_to_one_table_only():
    config = tlx.TableConfig().from_dict({"column_overrides": {"B": {"halign_body": "l", "width_body": "9em"}}})
    lt = tlx.build_longtable(df3(), config)
    assert r"\rcmd{\cwB}{9em}" in lt and r"\LM{\cwB}" in lt
    assert config.config_header.get("B") is None # the shared config is untouched

#------------------------------------------------------------ color and style
def test_color_and_color_remove_text():
    df = pd.DataFrame({"A": ["PASS", "N/A", "50% ok"]}, dtype=object)
    lt = tlx.build_longtable(df, {"color": {"PASS": "green", "50% ok": "yellow"},
                                  "color_remove_text": {"N/A": "gray"}})
    assert body_of(lt) == ("\\cellcolor{green}{PASS} \\\\ \\hline\n"
                           "\\cellcolor{gray}{} \\\\ \\hline\n"
                           "\\cellcolor{yellow}{50\\% ok} \\\\ \\hline\n")

def test_styler_with_condition_rows_and_columns():
    # 2022: cols=[...] selected nothing, and DataFrame.applymap is gone from pandas
    config = tlx.TableConfig()
    config.styler = [{"cmd": tlx.bold, "cond": lambda x: x in ("2", "y", "q"), "cols": ["A", "B"]}]
    assert body_of(tlx.build_longtable(df3(), config)) == "1 & x & p \\\\ \\hline\n\\textbf{2} & \\textbf{y} & q \\\\ \\hline\n"
    config.styler = [{"cmd": tlx.bold, "rows": [0]}]
    assert body_of(tlx.build_longtable(df3(), config)).startswith("\\textbf{1} & \\textbf{x} & \\textbf{p}")

def test_header_styler():
    config = tlx.TableConfig()
    config.styler_head = [{"cols": [0], "cmd": lambda x: x.upper() + "!"}]
    assert r"{A!}" in tlx.build_longtable(df3(), config)

#------------------------------------------------------------------- wrappers
def test_wrappers():
    lt = tlx.build_longtable(df3(), {"landscape": True, "font_size": "small", "tabcolsep": "2pt"})
    lines = lt.strip().split("\n")
    assert lines[:4] == [r"\begin{landscape}", r"\begin{rotatepage}", r"\begin{small}", r"\tabcolsep=2pt % adjust inter column space"]
    assert lines[-3:] == [r"\end{small}", r"\end{rotatepage}", r"\end{landscape}"]

def test_portable_output_needs_no_custom_commands():
    df = pd.DataFrame({"A": ["PASS"], "B": ["50%"], "Delete": ["x"]}, dtype=object)
    config = {"landscape": True, "color": {"PASS": "green"},
              "config_header": {"A": {"rotation_head": 90}, "B": {"multicol_head": 2, "halign_body": "l"}}}
    lt = tlx.build_longtable(df, config, compact_header=False, col_type_shortcut=False)
    assert lint(lt, STANDARD) == []
    assert r"\rotatebox{90}{\hspace{0.5em}\rotatebox{360}{A}\hspace{0.5em}}" in lt
    assert "rotatepage" not in lt

def test_full_header_with_shortcuts_lints():
    lt = tlx.build_longtable(df3(), compact_header=False, col_type_shortcut=True)
    assert lint(lt, STANDARD | sty_commands()) == []
