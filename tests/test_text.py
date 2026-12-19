# -*- coding: utf-8 -*-
import pytest
import tools_latex as tlx

def test_full_escapes_every_special_character():
    out = tlx.text_to_latex(r"50% & a_b #1 $5 {x} x^2 ~3 C:\dir a<b>c |")
    assert out == (r"50\% \& a\_b \#1 \$5 \{x\} x\textasciicircum{}2 \textasciitilde{}3 "
                   r"C:\textbackslash{}dir a\textless{}b\textgreater{}c \textbar{}")

def test_full_does_not_escape_its_own_output():
    # a backslash becomes \textbackslash{}; those braces must not be escaped again
    assert tlx.text_to_latex("\\") == r"\textbackslash{}"

def test_basic_leaves_latex_alone():
    assert tlx.text_to_latex(r"\textbf{50%} of $x_1$", "basic") == r"\textbf{50\%} of $x\_1$"

def test_basic_does_not_escape_twice():
    # 2022: "\%" became "\\%", which LaTeX reads as a line break and a comment
    assert tlx.text_to_latex(r"50\% \& a\_b", "basic") == r"50\% \& a\_b"

def test_none_changes_nothing():
    assert tlx.text_to_latex(r"50% & $x$", "none") == r"50% & $x$"

def test_unknown_escape_is_an_error():
    with pytest.raises(ValueError):
        tlx.text_to_latex("x", "everything")

def test_greek_and_symbols():
    # 2022: the "Δ" in the source had been lost, and it mapped to lower-case \delta
    assert tlx.text_to_latex("ΔT = 10 μF") == r"$\Delta$T = 10 $\mu$F"
    assert tlx.text_to_latex("≥ 5 °C ±1") == r"$\geq$ 5 $^\circ$C $\pm$1"

def test_newline_and_nan():
    assert tlx.text_to_latex("a\nb") == r"a \newline b"
    assert tlx.text_to_latex("a\r\nb") == r"a \newline b"
    assert tlx.text_to_latex("nan") == ""

def test_col_letters():
    assert [tlx.col_letters(i) for i in (0, 25, 26, 27, 701, 702)] == ["A", "Z", "AA", "AB", "ZZ", "AAA"]
