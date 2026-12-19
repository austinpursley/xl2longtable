# -*- coding: utf-8 -*-
"""
Structural checks on generated LaTeX.

This is not a compiler. It catches the mistakes a table generator is most
likely to make: unbalanced braces or environments, rows with the wrong
number of cells, headers that do not add up to the number of columns, and
commands that nothing defines.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# commands from the LaTeX kernel and the standard packages the output uses
STANDARD = set("""
    begin end documentclass usepackage caption label hline multicolumn
    textbf textit rowcolor cellcolor tablename thetable endfirsthead endhead
    endfoot endlastfoot tabcolsep setlength newline centering raggedright
    raggedleft arraybackslash rotatebox hspace dimexpr relax arrayrulewidth
    textbackslash textasciicircum textasciitilde textless textgreater textbar
    circ mu Delta delta alpha beta gamma theta lambda pi sigma omega
    Omega leq geq neq approx pm times
""".split())

def sty_commands():
    """Names of everything latex/autotables.sty defines."""
    sty = (ROOT / "latex" / "autotables.sty").read_text(encoding="utf-8")
    names = set(re.findall(r"\\providecommand\{\\(\w+)\}", sty))
    names |= set(re.findall(r"\\newcolumntype\{\\(\w+)\}", sty))
    names |= set(re.findall(r"\\newenvironment\{(\w+)\}", sty))
    return names

def strip_comments(tex):
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in tex.split("\n"))

def brace_errors(tex):
    depth = 0
    i = 0
    while i < len(tex):
        if tex[i] == "\\":
            i += 2 # skip the escaped character, whatever it is
            continue
        if tex[i] == "{":
            depth += 1
        elif tex[i] == "}":
            depth -= 1
            if depth < 0:
                return ["closing brace with no opening brace"]
        i += 1
    return [] if depth == 0 else [str(depth) + " unclosed brace(s)"]

def environment_errors(tex):
    stack = []
    for kind, name in re.findall(r"\\(begin|end)\{(\w+)\}", tex):
        if kind == "begin":
            stack.append(name)
        elif not stack or stack.pop() != name:
            return ["\\end{" + name + "} does not match"]
    return ["unclosed environment " + n for n in stack]

def count_amp(line):
    return len(re.findall(r"(?<!\\)&", line))

def table_errors(table):
    """Checks one longtable written with the compact header."""
    errors = []
    m = re.search(r"\\rcmd\{\\colNum\}\{(\d+)\}", table)
    if m:
        ncols = int(m.group(1))
        head = re.search(r"\\ltHeadFoot\{\\colNum\}\{\n(.*?)\n\}\n", table, re.S).group(1)
        span = len(re.findall(r"\\lthc\{|\\lthcRot\{", head))
        span += sum(int(n) for n in re.findall(r"\\lthcMulti\{(\d+)\}", head))
        widths = len(re.findall(r"\\rcmd\{\\cw[A-Z]+\}", table))
        if widths != ncols:
            errors.append(f"{widths} column widths defined for {ncols} columns")
        body = table.split("\n}\n", 1)[1]
    else:
        preamble = re.search(r"\\begin\{longtable\}\[H\]\{\|\n(.*?)\n\}\n", table, re.S).group(1)
        ncols = len(preamble.strip().split("\n"))
        head = re.search(r"\\rowcolor\[gray\]\{0.85\}\n(.*?)\n\\\\ \\hline\n\\endfirsthead", table, re.S).group(1)
        span = sum(int(n) for n in re.findall(r"\\multicolumn\{(\d+)\}", head))
        body = table.split("\\endlastfoot\n", 1)[1]
    if span != ncols:
        errors.append(f"header cells span {span} columns, table has {ncols}")
    for line in body.split("\n"):
        if line.endswith(r"\\ \hline") and "\\multicolumn" not in line:
            if count_amp(line) != ncols - 1:
                errors.append(f"row has {count_amp(line) + 1} cells, table has {ncols}: {line[:60]}")
    return errors

def lint(tex, allowed):
    """Returns a list of problems found in LaTeX code. Empty means none found."""
    tex = strip_comments(tex)
    errors = brace_errors(tex) + environment_errors(tex)
    used = set(re.findall(r"\\([A-Za-z]+)", tex))
    unknown = sorted(u for u in used if u not in allowed and not re.fullmatch(r"cw[A-Z]+", u))
    if unknown:
        errors.append("commands that nothing defines: " + ", ".join(unknown))
    for table in re.findall(r"(?:\\rcmd\{\\colNum\}.*?)?\\begin\{longtable\}.*?\\end\{longtable\}", tex, re.S):
        errors += table_errors(table)
    return errors
