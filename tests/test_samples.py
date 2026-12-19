# -*- coding: utf-8 -*-
"""
Checks on the files that are checked in: the support package, and the
sample output in 3_latex/ (which must be what the code produces today).
"""
import re
import tools_latex as tlx
from conftest import ROOT
from latex_lint import lint, sty_commands, STANDARD, brace_errors, strip_comments

def test_sty_is_well_formed_and_defines_what_the_code_uses():
    sty = (ROOT / "latex" / "autotables.sty").read_text(encoding="utf-8")
    assert brace_errors(strip_comments(sty)) == []
    needed = {"lthc", "lthcMulti", "lthcRot", "rotateAndPad", "rcmd", "colNum", "ltHeadFoot", "rotatepage"}
    needed |= {h + v for h in "LCR" for v in "PMB"}
    assert needed <= sty_commands()

def test_sample_output_is_up_to_date_and_lints(monkeypatch):
    monkeypatch.chdir(ROOT)
    lts = tlx.csv_2_longtable(tlx.config_read("2_config/config.json"))
    assert len(lts) == 5
    doc = tlx.latex_document(lts)
    assert doc == (ROOT / "3_latex" / "document.tex").read_text(encoding="utf-8"), \
        "3_latex/ is stale: run 'python autotables.py latex'"
    assert lint(doc, STANDARD | sty_commands()) == []
    assert (ROOT / "3_latex" / "autotables.sty").read_bytes() == (ROOT / "latex" / "autotables.sty").read_bytes()

def test_sample_output_shows_every_feature(monkeypatch):
    monkeypatch.chdir(ROOT)
    doc = (ROOT / "3_latex" / "document.tex").read_text(encoding="utf-8")
    for feature in [r"\lthcRot{", r"\lthcMulti{2}", r"\cellcolor{green!20}{PASS}", r"\cellcolor{gray!40}{}",
                    r"\begin{landscape}", r"\begin{small}", r"\LM{", r"\RM{",
                    r"\multicolumn{6}{|l|}{\textbf{Group 1: Electrical}}", r"\textbackslash{}", r"$\mu$"]:
        assert feature in doc, feature
    assert "Scratch notes" not in doc # below the STOP row
    # no table is wider than the page it is on (10pt article, 1in margins)
    for table in re.findall(r"\\rcmd\{\\colNum\}.*?\\end\{longtable\}", doc, re.S):
        widths = [float(w) for w in re.findall(r"\\rcmd\{\\cw[A-Z]+\}\{([\d.]+)em\}", table)]
        landscape = "tab:limits" in table
        em_pt, page_pt = (9, 650.43) if landscape else (10, 469.75)
        total_pt = sum(widths) * em_pt + len(widths) * 12 + (len(widths) + 1) * 0.4
        assert total_pt < page_pt, (total_pt, page_pt)

def test_every_script_is_clean_python():
    # compiles each script with warnings as errors (catches, for example,
    # a stray backslash in a docstring)
    import subprocess, sys
    for script in sorted(ROOT.glob("*.py")) + sorted((ROOT / "examples").glob("*.py")):
        result = subprocess.run([sys.executable, "-W", "error", "-m", "py_compile", str(script)],
                                capture_output=True, text=True)
        assert result.returncode == 0, script.name + "\n" + result.stderr
