# -*- coding: utf-8 -*-
"""
The real test: does LaTeX accept the generated code?

These tests need pdflatex. Where there is none they are skipped, and the
structural checks in latex_lint.py are all that stands in for the compiler.
"""
import shutil
import subprocess
import pandas as pd
import pytest
import tools_latex as tlx
from conftest import ROOT

pdflatex = shutil.which("pdflatex")
pytestmark = pytest.mark.skipif(pdflatex is None, reason="pdflatex is not installed")

def compile_tex(tmp_path, tex, sty=True, runs=2):
    """Compiles a document. Returns the log. Fails the test on a LaTeX error."""
    if sty:
        shutil.copy(ROOT / "latex" / "autotables.sty", tmp_path)
    (tmp_path / "doc.tex").write_text(tex, encoding="utf-8")
    for _ in range(runs): # longtable settles its column widths on the second run
        result = subprocess.run([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "doc.tex"],
                                cwd=tmp_path, capture_output=True, text=True, errors="replace")
        assert result.returncode == 0, result.stdout[-2500:]
    assert (tmp_path / "doc.pdf").stat().st_size > 1000
    return (tmp_path / "doc.log").read_text(errors="replace")

def pages(log):
    import re
    return int(re.search(r"Output written on doc\.pdf \((\d+) page", log).group(1))

def test_sample_document(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    lts = tlx.csv_2_longtable(tlx.config_read("2_config/config.json"))
    log = compile_tex(tmp_path, tlx.latex_document(lts))
    assert pages(log) == 4      # parts list runs onto a second page; one landscape page
    assert "Overfull" not in log   # nothing sticks out of its column
    assert "LaTeX Warning: Reference" not in log and "Rerun" not in log

def test_sample_document_portable(tmp_path, monkeypatch):
    # no autotables.sty in the folder at all
    monkeypatch.chdir(ROOT)
    lts = tlx.csv_2_longtable(tlx.config_read("2_config/config.json"), compact_header=False, col_type_shortcut=False)
    log = compile_tex(tmp_path, tlx.latex_document(lts, portable=True), sty=False)
    assert pages(log) == 4 and "Overfull" not in log

def test_full_header_with_column_type_shortcuts(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    lts = tlx.csv_2_longtable(tlx.config_read("2_config/config.json"), compact_header=False, col_type_shortcut=True)
    assert pages(compile_tex(tmp_path, tlx.latex_document(lts))) == 4

def test_the_2022_tables_compile_with_the_new_package(tmp_path):
    # the tables exactly as the 2022 code wrote them, with autotables.sty
    # standing in for the private document class they were written for
    old = (ROOT / "archive" / "2022-original" / "combined_latex.txt").read_text(encoding="utf-8")
    tables = old.split(r"Section 1 content here.")[1].split(r"\end{document}")[0]
    assert tables.count(r"\begin{longtable}") == 3
    compile_tex(tmp_path, tlx.DOC_HEAD + tables + tlx.DOC_FOOT)

def test_awkward_tables(tmp_path):
    lts = []
    # 30 columns: width commands run past \cwZ to \cwAA ...
    wide = pd.DataFrame({"c%d" % i: [str(i)] for i in range(30)}, dtype=object)
    lts.append(tlx.build_longtable(wide, {"landscape": True, "font_size": "tiny", "tabcolsep": "1pt",
                                          "config_header": {"default": {"width_body": "1.2em", "rotation_head": 60,
                                                                        "hpad_head": "1pt", "vpad_head": "2pt"}}}))
    # every special character, in the body, the header and the caption
    nasty = r"50% & a_b #1 $5 {x} x^2 ~3 C:\dir a<b>c | ΔT 10 μF ≥ 5 °C ±1 Ω"
    df = pd.DataFrame({nasty: [nasty, "two\nlines", None], "Limits": ["1", 2.5, "PASS"],
                       "Delete": ["SKIPSKIP", "x", "N/A"]}, dtype=object)
    df.iloc[0, 1] = r"\multicolumn{2}{|c|}{spans two}"
    config = {"caption": nasty, "escape": "full", "color": {"PASS": "green!20"},
              "color_remove_text": {"N/A": "gray"},
              "config_header": {nasty: {"width_body": "14em", "halign_body": "l", "valign_body": "p"}}}
    lt = tlx.build_longtable(df, config)
    # the row with a hand-written \multicolumn must not be escaped: mark it as a command row
    df2 = pd.DataFrame({"A": [r"\multicolumn{2}{|c|}{\textit{a command row}} \\ \hline", "1"],
                        "B": ["CMDCMDCMD", "x"]}, dtype=object)
    lts += [lt.replace(r"\textbackslash{}multicolumn\{2\}\{\textbar{}c\textbar{}\}\{spans two\}",
                       r"\multicolumn{2}{|c|}{spans two}"),
            tlx.build_longtable(df2, {"escape": "basic", "caption": r"\textit{LaTeX} in a caption, 50% & more"}),
            tlx.build_longtable(df2.iloc[1:], {"font_size": "small"}, compact_header=False)]
    compile_tex(tmp_path, tlx.latex_document(lts))

def test_excel_shortcut_output(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    config = {"color_remove_text": {"Hello World": "blue"},
              "config_header": {"default": {"rotation_head": 90, "vpad_head": "1em"},
                                "Column 4": {"rotation_head": 0}}}
    lts = tlx.xl_2_longtable("00_excel_sep/test_wb1.xlsx", config=config, autowidth=True)
    assert r"\cellcolor{blue}{}" in lts["Sheet1"]
    compile_tex(tmp_path, tlx.latex_document(lts))
