# -*- coding: utf-8 -*-
"""
Creates the sample Excel workbooks in 00_excel_sep/.

Two of the workbooks there (test_wb1.xlsx and test_wb2.xlsx) are the
original test data from 2021. The two made here were added in 2026 to
exercise everything those two do not: special characters, numbers, blank
cells, multi-line cells, a table long enough to break across pages, rotated
and multi-column headers, colored cells, and the STOP / SKIPSKIP / CMDCMDCMD
cells.

Run from the project folder:  python examples/make_sample_workbooks.py
"""
import datetime
from pathlib import Path
from openpyxl import Workbook

out_dir = Path(__file__).resolve().parent.parent / "00_excel_sep"

#=============================================================================
# parts_list.xlsx: one sheet, long, full of awkward characters
#=============================================================================
head = ["Item", "Part No.", "Description", "Qty", "Unit Cost ($)", "Notes"]
rows = [
    ["PCB_MAIN-01", "Main board, 4-layer, FR4", 1, "42.50", "Rev C & later only"],
    ["CAP-0603-10U", "Capacitor, 10 μF, 16 V, X5R", 24, "0.08", "Derate by 50%"],
    ["RES-0402-10K", "Resistor, 10 kΩ ±1%", 120, "0.01", None],
    ["REG-3V3", "Regulator, 3.3 V, 500 mA", 2, "1.15", "ΔT < 40 °C at full load"],
    ["SCR-#4-40", "Screw, #4-40 x 1/4\", pan head", 8, "0.05", "Torque: 5 in-lb"],
    ["CONN-USB-C", "Connector, USB-C, mid-mount", 1, "0.92", "Lead time ~12 weeks"],
    ["XTAL-25M", "Crystal, 25 MHz, 10 ppm", 1, "0.60", "Load cap {CL} = 8 pF"],
    ["MCU-STM-48", "Microcontroller, 48-pin QFN", 1, "6.80", "Firmware in C:\\builds\\rel"],
    ["LED-GRN", "LED, green, 0603", 4, "0.04", "Brightness ≥ 100 mcd"],
    ["FUSE-2A", "Fuse, 2 A, slow blow", 1, "0.31", "I^2t rating: see datasheet"],
    ["LBL-SN", "Label, serial number", 1, "0.02", "Format: SN|YYWW|####"],
    ["BAT-CR2032", "Battery, coin cell, 3 V", 1, "0.45", "Do not ship installed.\nStore below 30 °C."],
]
# pad the list out so the table runs onto a second page
for i, ohms in enumerate(["1R0", "4R7", "10R", "22R", "47R", "100R", "220R", "470R",
                          "1K0", "2K2", "4K7", "22K", "47K", "100K", "220K", "470K",
                          "1M0", "2M2", "4M7", "10M"]):
    rows.append(["RES-0402-" + ohms, "Resistor, " + ohms + ", 1%, 0402", 10 + 5 * (i % 4),
                 "0.01", None])
for i, farads in enumerate(["1P0", "10P", "22P", "100P", "1N0", "10N", "100N", "1U0",
                            "2U2", "4U7", "22U", "47U"]):
    rows.append(["CAP-0603-" + farads, "Capacitor, " + farads + ", 0603", 4 + 2 * (i % 5),
                 "0.0" + str(2 + i % 7), "Alt. source approved" if i % 4 == 0 else None])

wb = Workbook()
ws = wb.active
ws.title = "Sheet1"
ws.append(head)
for n, row in enumerate(rows, start=1):
    ws.append([n] + row)
wb.save(out_dir / "parts_list.xlsx")

#=============================================================================
# test_matrix.xlsx: two sheets
#=============================================================================
wb = Workbook()

# sheet 1: rotated headers, colored cells, a LaTeX command row, and a STOP row
ws = wb.active
ws.title = "results"
ws.append(["Test", "Requirement", "Unit A", "Unit B", "Unit C", "Remarks"])
ws.append([r"\multicolumn{6}{|l|}{\textbf{Group 1: Electrical}} \\ \hline", "CMDCMDCMD"])
ws.append(["T-01", "Supply current < 150 mA", "PASS", "PASS", "PASS", None])
ws.append(["T-02", "Output ripple < 20 mV", "PASS", "FAIL", "PASS", "Unit B: 31 mV, C12 missing"])
ws.append(["T-03", "Start-up time < 5 ms", "PASS", "PASS", "PASS", None])
ws.append([r"\multicolumn{6}{|l|}{\textbf{Group 2: Environmental}} \\ \hline", "CMDCMDCMD"])
ws.append(["T-04", "Operates at -20 °C", "PASS", "PASS", "N/A", "Unit C not fitted with heater"])
ws.append(["T-05", "Operates at +60 °C", "PASS", "PASS", "N/A", None])
ws.append(["T-06", "Survives 1 m drop", "FAIL", "PASS", "PASS", "Unit A: connector cracked"])
ws.append(["STOP"])
ws.append(["Scratch notes below the STOP row never reach the document."])
ws.append(["Re-test T-02 after rework", "ask about heater kit"])

# sheet 2: a wide table with a header that spans two columns
ws = wb.create_sheet("limits")
ws.append(["Parameter", "Condition", "Limits (V)", "Delete", "Measured (V)", "Margin (%)",
           "Instrument", "Cal. Due", "Operator Notes"])
d = datetime.date
ws.append(["", "", r"\textit{min}", r"\textit{max}", "CMDCMDCMD"])
ws.cell(row=2, column=1).value = r"& & \textit{min} & \textit{max} & & & & & \\ \hline"
ws.cell(row=2, column=2).value = "CMDCMDCMD"
for c in range(3, 6):
    ws.cell(row=2, column=c).value = None
ws.append(["3V3 rail", "No load", 3.2, 3.4, 3.31, 45, "DMM-07", d(2027, 3, 1), None])
ws.append(["3V3 rail", "Full load", 3.2, 3.4, 3.24, 20, "DMM-07", d(2027, 3, 1), "Within limits"])
ws.append(["5V0 rail", "No load", 4.8, 5.2, 5.02, 45, "DMM-07", d(2027, 3, 1), None])
ws.append(["5V0 rail", "Full load", 4.8, 5.2, 4.83, 7.5, "DMM-07", d(2027, 3, 1), "Low margin, see T-02"])
ws.append(["VBAT", "Cell at 3.0 V", 2.9, 3.1, 2.98, 40, "DMM-11", d(2027, 6, 15), None])
ws.append(["VREF", "25 °C", 1.24, 1.26, 1.25, 50, "DMM-11", d(2027, 6, 15), "Ref. accuracy ±0.8%"])
wb.save(out_dir / "test_matrix.xlsx")

print("Wrote parts_list.xlsx and test_matrix.xlsx to " + str(out_dir))
