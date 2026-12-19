# -*- coding: utf-8 -*-
import pandas as pd
import tools_latex as tlx

def test_auto_width_basics():
    assert tlx.auto_width([]) == "0.1em"
    assert tlx.auto_width(["", None, float("nan")]) == "0.1em"
    assert tlx.auto_width("abcd") == "2.0em"
    # long cells are expected to wrap, so only the longest word counts
    assert tlx.auto_width(["one two three four five"]) == tlx.auto_width(["three"])
    # ... but a long word can not wrap
    assert tlx.em_value(tlx.auto_width(["abcdefghijklmnopqrstuvwxyz"])) >= 12

def test_capitals_and_bold_need_more_room():
    assert tlx.text_width("ABCD") > tlx.text_width("abcd") > tlx.text_width("illi")
    assert tlx.text_width("abcd", bold=True) > tlx.text_width("abcd")

def test_works_with_no_config():
    # 2022: a "todo" in the code said this case did not work
    df = pd.DataFrame({"Id": ["1", "2"], "Description": ["short", "a much longer piece of text"]}, dtype=object)
    head = tlx.table_auto_col_widths(df)
    assert set(head) == {"Id", "Description"}
    assert tlx.em_value(head["Description"].width_body) > tlx.em_value(head["Id"].width_body)

def test_rotated_header_does_not_widen_the_column():
    df = pd.DataFrame({"A very long header": ["1"]}, dtype=object)
    flat = tlx.table_auto_col_widths(df)["A very long header"].width_body
    config = tlx.TableConfig().from_dict({"config_header": {"A very long header": {"rotation_head": 90}}})
    rotated = tlx.table_auto_col_widths(df, config.config_header)["A very long header"].width_body
    assert rotated == "0.8em" and tlx.em_value(flat) > 0.8

def test_command_rows_and_notes_below_stop_are_ignored():
    df = pd.DataFrame({"A": [r"\multicolumn{2}{|l|}{A very long heading row}", "1", "STOP", "long scratch note"],
                       "B": ["CMDCMDCMD", "x", "", ""]}, dtype=object)
    assert tlx.table_auto_col_widths(df)["A"].width_body == "1.0em"

def test_shared_column_gets_the_widest_estimate(tmp_path, monkeypatch):
    # 2022: column options are shared by name, and the last table won. With
    # the wide table first, the estimate for "Notes" was lost.
    monkeypatch.chdir(tmp_path)
    pd.DataFrame({"Notes": ["Supercalifragilistic"], "Wide only": ["ab"]}).to_csv("wide.csv", index=False)
    pd.DataFrame({"Notes": ["ok"]}).to_csv("narrow.csv", index=False)
    config = tlx.config_csv_to_default(["wide.csv", "narrow.csv"])
    tlx.config_write(config, "config.json", "head.csv")

    config = tlx.set_auto_widths(tlx.config_read("config.json"))
    tlx.config_write(config, "config.json", "head.csv")
    config = tlx.config_read("config.json")

    expected = tlx.auto_width(["Supercalifragilistic"])
    assert config["wide.csv"].config_header["Notes"].width_body == expected
    assert config["narrow.csv"].config_header["Notes"].width_body == expected
    assert config["narrow.csv"].config_header["Wide only"].width_body == tlx.auto_width(["Wide only"], bold=True)

def test_overridden_column_is_not_shared(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pd.DataFrame({"Notes": ["Supercalifragilistic"]}).to_csv("wide.csv", index=False)
    pd.DataFrame({"Notes": ["ok"]}).to_csv("narrow.csv", index=False)
    config = tlx.config_csv_to_default(["wide.csv", "narrow.csv"])
    config["narrow.csv"].column_overrides = {"Notes": {"halign_body": "l"}}
    config = tlx.set_auto_widths(config)
    assert config["narrow.csv"].column_overrides["Notes"]["width_body"] == tlx.auto_width(["ok", "Notes"], bold=True)
    assert r"\rcmd{\cwA}{" + tlx.auto_width(["Notes"], bold=True) in tlx.csv_2_longtable(config)["narrow.csv"]
