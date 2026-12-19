# -*- coding: utf-8 -*-
"""
The promise that finishing the project did not break what already worked:
from the 2022 CSV and configuration files, today's code must produce the
2022 LaTeX, character for character.
"""
import shutil
import tools_latex as tlx
from conftest import ROOT

ARCHIVE = ROOT / "archive" / "2022-original"

# the wrapper step3_csv_to_latex.py put around the tables in 2022
HEADER = r"""
\documentclass[class=myreportclass, float=false, crop=false]{standalone}

%=====================================================================
% Section 1
%=====================================================================
\begin{document}
\section{Section 1}
Section 1 content here.
"""
FOOT = r"""

\end{document}
"""
INTER = """
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%   

"""

def strip(text):
    return [line.rstrip() for line in text.rstrip().split("\n")]

def test_2022_output_is_reproduced(tmp_path, monkeypatch):
    shutil.copytree(ARCHIVE / "1_csv", tmp_path / "1_csv")
    shutil.copytree(ARCHIVE / "2_config", tmp_path / "2_config")
    monkeypatch.chdir(tmp_path)

    config_tbls = tlx.config_read("2_config/config.json")
    lts = tlx.csv_2_longtable(config_tbls, compact_header=True)
    new = HEADER + INTER.join(lts.values()) + FOOT

    old = (ARCHIVE / "combined_latex.txt").read_text(encoding="utf-8")
    assert strip(new) == strip(old)

def test_archive_is_untouched():
    # the original files are evidence. (They were edited once, at the author's
    # request, to remove personal details before publishing. See docs/.)
    import hashlib
    for line in (ROOT / "archive" / "2022-original.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        data = (ARCHIVE / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, name
