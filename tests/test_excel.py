# -*- coding: utf-8 -*-
import datetime
import shutil
import subprocess
import sys
import pandas as pd
from openpyxl import Workbook, load_workbook
import tools_xl as txl
import tools_latex as tlx
from conftest import ROOT
from latex_lint import lint, sty_commands, STANDARD

def make_workbook(path, sheets):
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
    wb.save(path)

def test_combine_keeps_every_sheet(tmp_path):
    # 2022: each sheet was named after its workbook, so in a workbook with
    # two sheets the second replaced the first. (And ExcelWriter.save(),
    # which this used, was removed from pandas in 2023.)
    make_workbook(tmp_path / "one.xlsx", {"Sheet1": [["A"], [1]]})
    make_workbook(tmp_path / "two.xlsx", {"first": [["B"], [2]], "second": [["C"], [3]]})
    (tmp_path / "~$one.xlsx").write_text("lock file Excel leaves behind")
    (tmp_path / "README").write_text("a file with no extension")
    names = txl.combine_excel_wb(str(tmp_path) + "/", str(tmp_path / "out" / "combined.xlsx"))
    assert names == ["one", "two_first", "two_second"]
    assert load_workbook(tmp_path / "out" / "combined.xlsx").sheetnames == names

def test_sheet_names_are_valid_and_unique():
    used = []
    for name in ["a/b:c", "x" * 40, "x" * 40, "X" * 40]:
        used.append(txl.sheet_name_for(name, used))
    assert used[0] == "a_b_c"
    assert all(len(n) <= 31 for n in used) and len({n.lower() for n in used}) == 4

def test_excel_to_csv_keeps_what_excel_shows(tmp_path):
    make_workbook(tmp_path / "wb.xlsx", {"s": [
        ["Text", "Int", "Float", "Date", "When", "Blank"],
        ["42.50", 7, 0.1 + 0.2, datetime.date(2027, 3, 1), datetime.datetime(2027, 3, 1, 14, 30), None],
        ["007", 12, 2.5, None, None, None]]})
    files = txl.xl_2_csv_dir(str(tmp_path), str(tmp_path / "csv"))
    assert files == [str(tmp_path / "csv") + "/wb_s.csv"]
    rows = (tmp_path / "csv" / "wb_s.csv").read_text().splitlines()
    assert rows[1] == "42.50,7,0.3,2027-03-01,2027-03-01 14:30:00,"
    assert rows[2] == "007,12,2.5,,,"

def test_excel_straight_to_latex_uses_the_config(tmp_path):
    # the config from xl_2_latex_default.py, written on the last day of work in
    # 2022 for options that did not exist yet. Every one must now do something.
    make_workbook(tmp_path / "wb.xlsx", {"one": [["Column 1", "Column 4"], [1, "Hello World"], [2.5, "other"]]})
    config = {"label": "label", "caption": "caption", "color": {},
              "color_remove_text": {"Hello World": "blue"},
              "config_header": {"default": {"width_body": "5.0em", "rotation_head": 90,
                                            "hpad_head": "0em", "vpad_head": "1em"},
                                "Column 4": {"rotation_head": 0}}}
    tlx.xl_2_longtable_file(str(tmp_path / "wb.xlsx"), str(tmp_path / "out" / "t.tex"), config=config, autowidth=True)
    lt = (tmp_path / "out" / "t.tex").read_text()
    assert r"\lthcRot{|\CM{\cwA}|}{Column 1}{1em}" in lt     # default: rotated, 1em pad
    assert r"\lthc{\CM{\cwB}|}{Column 4}" in lt              # this column: not rotated
    assert r"1 & \cellcolor{blue}{} \\ \hline" in lt         # colored, text removed
    assert r"2.50 & other \\ \hline" in lt
    assert r"\rcmd{\cwA}{2.0em}" in lt                       # autowidth: room for "2.50"
    assert r"\label{one}" in lt and r"\caption{caption for one}" in lt
    assert config["config_header"]["default"]["rotation_head"] == 90  # caller's dict untouched
    assert lint(lt, STANDARD | sty_commands()) == []

def run(args, cwd):
    result = subprocess.run([sys.executable, str(ROOT / "autotables.py")] + args,
                            cwd=cwd, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout

def test_whole_pipeline_from_the_command_line(tmp_path):
    (tmp_path / "00_excel_sep").mkdir()
    for wb in (ROOT / "00_excel_sep").glob("*.xlsx"):
        shutil.copy(wb, tmp_path / "00_excel_sep")
    out = run(["--dir", str(tmp_path), "all", "--auto-widths"], tmp_path)
    assert "5 CSV file(s)" in out and "default configuration for 5 table(s)" in out

    names = sorted(p.name for p in (tmp_path / "3_latex").iterdir())
    assert names == ["all_tables.tex", "autotables.sty", "combined_wb_parts_list.tex",
                     "combined_wb_test_matrix_limits.tex", "combined_wb_test_matrix_results.tex",
                     "combined_wb_test_wb1.tex", "combined_wb_test_wb2.tex", "document.tex"]
    doc = (tmp_path / "3_latex" / "document.tex").read_text(encoding="utf-8")
    assert doc.count(r"\begin{longtable}") == 5
    assert lint(doc, STANDARD | sty_commands()) == []

    # a second run keeps hand-made changes to the configuration
    head = tmp_path / "2_config" / "header_config.csv"
    lines = head.read_text().splitlines()
    i = [n for n, line in enumerate(lines) if line.startswith("Description,")][0]
    lines[i] = "Description,99em," + lines[i].split(",", 2)[2]
    head.write_text("\n".join(lines) + "\n")
    out = run(["--dir", str(tmp_path), "all"], tmp_path)
    assert "kept existing configuration, 0 table(s) added, 0 removed" in out
    assert r"{99em}" in (tmp_path / "3_latex" / "combined_wb_parts_list.tex").read_text()

    # portable output: standard LaTeX only, and no .sty file needed
    shutil.rmtree(tmp_path / "3_latex")
    run(["--dir", str(tmp_path), "latex", "--portable"], tmp_path)
    doc = (tmp_path / "3_latex" / "document.tex").read_text(encoding="utf-8")
    assert not (tmp_path / "3_latex" / "autotables.sty").exists()
    assert "autotables" not in doc
    # the sample data itself contains two hand-written LaTeX commands
    assert lint(doc, STANDARD) == []
