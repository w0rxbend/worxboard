# SPDX-License-Identifier: GPL-3.0-or-later
"""Exported files: committed, current, deterministic and well-formed."""
import json
import xml.etree.ElementTree as ET

from layout import export as E


def test_export_deterministic():
    assert E.outputs() == E.outputs()


def test_committed_files_current():
    for p in E.COMMITTED:
        assert p.exists(), f"{p} missing: run `just layout`"
        assert p.read_text() == E.outputs()[p], f"{p} stale: run `just layout`"


def test_layout_json_schema():
    d = json.loads(E.layout_json())
    assert d["schema"] == E.SCHEMA and d["mirror_x"] == 260.0
    assert len(d["transform_order"]) == 74
    for side in ("left", "right"):
        s = d["sides"][side]
        assert (len(s["keys"]), len(s["leds"]), len(s["diodes"])) == (37, 36, 37)
        assert [k["id"] for k in s["keys"] if "encoder" in k] == ["T3"]    # absent on every MX key
        assert next(k for k in s["keys"] if k["id"] == "T3")["encoder"] is True
        assert {"keys", "display", "jacks", "anchors", "holes", "outline", "zones"} <= s.keys()
        assert {"Z_BACK", "Z_TRRS"} == s["zones"].keys()
        assert len(s["holes"]) == 8
        assert {"type"} <= s["outline"]["segments"][0].keys()


def test_kle_has_74_keys():
    rows = json.loads(E.kle_json())
    assert isinstance(rows[0], dict) and len(rows) == 1 + 74


def test_svg_well_formed():
    root = ET.fromstring(E.layout_svg())
    assert root.tag.endswith("svg")


def test_svg_draws_a_knob_at_each_encoder():
    """Rev C: T3 is drawn as a round knob on both halves; the 36 MX keys keep their cap and housing."""
    svg = "{http://www.w3.org/2000/svg}"
    root = ET.fromstring(E.layout_svg())
    assert "rev C" in root.find(f"{svg}title").text
    knobs = root.findall(f".//{svg}circle[@class='cap']")
    assert [float(c.get("cy")) for c in knobs] == [177.8, 177.8]
    for cls in ("cap", "hsg"):
        assert len(root.findall(f".//{svg}path[@class='{cls}']")) == 2 * 36
