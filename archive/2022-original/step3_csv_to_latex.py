# -*- coding: utf-8 -*-
"""
Created on Mon Feb 21 10:04:55 2022

@author: (name removed)
"""

import tools_latex as tlx

header = r"""
\documentclass[class=myreportclass, float=false, crop=false]{standalone}

%=====================================================================
% Section 1
%=====================================================================
\begin{document}
\section{Section 1}
Section 1 content here.
"""

foot = r"""

\end{document}
"""

inter = """
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%   

"""

config_fn = "2_config/config.json"
config_tbls = tlx.config_read(config_fn)



# for fn, cfg in config_tbls.items():
#     config_tbls[fn].styler_head = tlx.bold_styler_header

lts = tlx.csv_2_longtable(config_tbls, compact_header=True)

lt_all = inter.join(lts.values())
lt_all = header + lt_all + foot

f = open("combined latex code.txt", "w", encoding="utf-8")
f.write(lt_all)
f.close()

