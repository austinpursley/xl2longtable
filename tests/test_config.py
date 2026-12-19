# -*- coding: utf-8 -*-
import json
from pathlib import Path
import pandas as pd
import tools_latex as tlx

def write_csv(path, columns, rows=(("1",),)):
    pd.DataFrame([list(r) + [""] * (len(columns) - len(r)) for r in rows], columns=columns).to_csv(path, index=False)
    return str(path).replace("\\", "/")

def setup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "1_csv").mkdir()
    a = write_csv("1_csv/a.csv", ["Id", "Name"])
    b = write_csv("1_csv/b.csv", ["Id", "Notes"])
    config = tlx.config_csv_to_default([a, b])
    tlx.config_write(config, "2_config/config.json", "2_config/header_config.csv")
    return a, b

def test_default_config_round_trip(tmp_path, monkeypatch):
    a, b = setup(tmp_path, monkeypatch)
    config = tlx.config_read("2_config/config.json")
    assert list(config) == [a, b]
    assert config[a].label == "tab:a" and config[a].caption == "caption for a"
    assert set(config[a].config_header) == {"default", "Id", "Name", "Notes"}
    # writing what was read changes nothing
    before = (Path("2_config/config.json").read_text(), Path("2_config/header_config.csv").read_text())
    tlx.config_write(config, "2_config/config.json", "2_config/header_config.csv")
    assert before == (Path("2_config/config.json").read_text(), Path("2_config/header_config.csv").read_text())

def test_config_write_does_not_modify_the_config(tmp_path, monkeypatch):
    # 2022: config_write replaced each table's column options with a file name
    a, b = setup(tmp_path, monkeypatch)
    config = tlx.config_read("2_config/config.json")
    tlx.config_write(config, "2_config/config.json", "2_config/header_config.csv")
    assert isinstance(config[a].config_header, dict)
    tlx.csv_2_longtable(config) # and so this still works afterwards

def test_header_config_can_live_in_the_json(tmp_path, monkeypatch):
    a, b = setup(tmp_path, monkeypatch)
    config = tlx.config_read("2_config/config.json")
    config[a].config_header["Name"].width_body = "7em"
    tlx.config_write(config, "2_config/inline.json", config_header_fn="")
    assert json.loads(Path("2_config/inline.json").read_text())[a]["config_header"]["Name"]["width_body"] == "7em"
    assert tlx.config_read("2_config/inline.json")[a].config_header["Name"].width_body == "7em"

def test_update_keeps_hand_edits(tmp_path, monkeypatch):
    # 2022: every caption and label was reset to the default on each update
    a, b = setup(tmp_path, monkeypatch)
    config = tlx.config_read("2_config/config.json")
    config[a].caption = "My caption"
    config[a].landscape = True
    config[a].config_header["Id"].width_body = "1em"
    tlx.config_write(config, "2_config/config.json", "2_config/header_config.csv")

    config = tlx.config_csv_to_update_default([a, b], tlx.config_read("2_config/config.json"))
    assert config[a].caption == "My caption" and config[a].landscape is True
    assert config[b].config_header["Id"].width_body == "1em"

def test_update_adds_new_tables_and_columns_and_removes_old_ones(tmp_path, monkeypatch):
    # 2022: KeyError on a new CSV file, which is the case this function is for
    a, b = setup(tmp_path, monkeypatch)
    config = tlx.config_read("2_config/config.json")
    config[a].config_header["Id"].width_body = "1em"
    tlx.config_write(config, "2_config/config.json", "2_config/header_config.csv")

    (tmp_path / "1_csv" / "b.csv").unlink()
    a = write_csv("1_csv/a.csv", ["Id", "Name", "Extra"])
    c = write_csv("1_csv/c.csv", ["Id", "Other"])
    config = tlx.config_csv_to_update_default([a, c], tlx.config_read("2_config/config.json"))
    tlx.config_write(config, "2_config/config.json", "2_config/header_config.csv")

    config = tlx.config_read("2_config/config.json")
    assert list(config) == [a, c]
    assert config[c].label == "tab:c"
    assert {"Extra", "Other"} <= set(config[a].config_header)
    # the new table shares "Id" with the old one, and must not reset it
    assert config[a].config_header["Id"].width_body == "1em"
    assert config[c].config_header["Id"].width_body == "1em"

def test_blank_cells_in_header_csv_mean_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("h.csv").write_text("col_name,width_body,halign_body,vline,rotated\n"
                             "default,3em,l,|,FALSE\n"
                             "A,,,,TRUE\n")
    config = tlx.TableConfig().from_dict({"config_header": "h.csv"})
    a = config.config_header["A"]
    assert (a.width_body, a.halign_body) == ("3em", "l")
    assert a.vline == ""          # blank is meaningful here: no line
    assert a.rotation_head == 90  # the 2022 spelling
