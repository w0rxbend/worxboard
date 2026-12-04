# SPDX-License-Identifier: GPL-3.0-or-later
"""Rev C: the rotary encoder that replaces the MX switch at thumb key T3 (docs/deviations.md REVC)."""
from __future__ import annotations

import math

import pytest
from shapely.geometry import Point

import layout as L
from layout import encoder as ENC

# Pad centres of the stock EC11E footprint (reference ENC1) on the two routed trial boards of the rev C
# analysis, read with pcbnew (KiCad 10.0.7): mm in each half's own board frame, in ENC.PADS order.
# Independent of layout/encoder.py: the trial placed the part with its own script
TRIAL_PADS = {
    "right": [("A", (42.9461, 178.7039)), ("C", (44.0027, 180.9696)), ("B", (45.0592, 183.2354)),
              ("S2", (56.0876, 172.5759)), ("S1", (58.2007, 177.1074)),
              ("MP", (48.4333, 172.7247)), ("MP", (53.1667, 182.8753))],
    "left": [("A", (214.9408, 183.2354)), ("C", (215.9973, 180.9696)), ("B", (217.0539, 178.7039)),
             ("S2", (201.7993, 177.1074)), ("S1", (203.9124, 172.5759)),
             ("MP", (206.8333, 182.8753)), ("MP", (211.5667, 172.7247))],
}
TRIAL_ANGLE = {"right": 25.0, "left": 155.0}     # KiCad footprint orientation of ENC1
T3_CENTRE = {"right": (50.8, 177.8), "left": (209.2, 177.8)}
PAD_TOL = 1e-4                   # the trial numbers above are rounded to 4 places
STAB_HOUSING_ACROSS = 8.255      # Cherry: dia 4.0 stabiliser housing holes, across the key along stab_dir


def t3_and_t4(side):
    keys = {k.id: k for k in L.keys(side)}
    return keys["T3"], keys["T4"]


def kicad_rotate(x, y, deg):
    """A footprint-frame vector on the board: y down, positive angles counter-clockwise on screen."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (x * c + y * s, -x * s + y * c)


def test_encoder_is_t3_on_both_halves():
    """T3 is the only encoder. Its push switch keeps the matrix slot, the keymap slot and the legend; it
    has no LED, and its matrix diode sits on the key centre, under the encoder."""
    for s in L.SIDES:
        assert [k.id for k in L.keys(s) if k.encoder] == ["T3"]
        t3 = next(k for k in L.keys(s) if k.encoder)
        assert (t3.row, t3.col, t3.legend_left, t3.legend_right) == (5, 3, "END", "PGDN")
        assert "T3" not in {d["key"] for d in L.leds(s)}
        assert L.diode_point(s, "T3") == (t3.x, t3.y)
    order = L.transform_order()
    assert order[70] == ("left", "T3", (5, 3)) and order[71] == ("right", "T3", (5, 10))


@pytest.mark.parametrize("side", L.SIDES)
def test_encoder_pose(side):
    """The footprint is turned 0 deg in the key frame on the right half and 180 deg on the left. Its origin
    is pad A, and its shaft axis, (7.5, 2.5) in the footprint frame, lands on the T3 centre."""
    t3, _ = t3_and_t4(side)
    assert ENC.TURN == {"right": 0.0, "left": 180.0}
    angle = L.encoder_angle(t3, side)
    assert angle == TRIAL_ANGLE[side]
    ox, oy = L.encoder_origin(t3, side)
    assert (ox, oy) == pytest.approx(TRIAL_PADS[side][0][1], abs=PAD_TOL)
    ax, ay = kicad_rotate(7.5, 2.5, angle)
    assert (ox + ax, oy + ay) == pytest.approx((t3.x, t3.y), abs=1e-9)
    assert (t3.x, t3.y) == pytest.approx(T3_CENTRE[side], abs=1e-9)


@pytest.mark.parametrize("side", L.SIDES)
def test_encoder_pads_equal_the_routed_trial_boards(side):
    t3, _ = t3_and_t4(side)
    pads = L.encoder_pads(t3, side)
    assert [name for name, _ in pads] == [name for name, _ in TRIAL_PADS[side]]
    for (name, at), (_, trial) in zip(pads, TRIAL_PADS[side]):
        assert at == pytest.approx(trial, abs=PAD_TOL), name


@pytest.mark.parametrize("side", L.SIDES)
def test_encoder_rows_face_the_edge_and_t4(side):
    """On BOTH halves the A-C-B row lies along the nearest PCB edge, 2.203 mm inside it (the 1.203 mm pad
    copper to outline of the trials plus the 1.0 mm pad radius), and no other pad comes within 4 mm of the
    edge. The switch row is on the T4 side: T4 sits one thumb column over and half a row up, 26.6 deg off
    the direction from the shaft to that row (cos 0.8944)."""
    t3, t4 = t3_and_t4(side)
    pads = L.encoder_pads(t3, side)
    edge = L.outline(side).exterior
    to_edge = [(name, edge.distance(Point(at))) for name, at in pads]
    assert [d for name, d in to_edge if name in "ACB"] == pytest.approx([2.2032] * 3, abs=1e-4)
    assert min(d for name, d in to_edge if name not in "ACB") > 4.0

    def from_shaft(p):
        n = math.dist(p, (t3.x, t3.y))
        return ((p[0] - t3.x) / n, (p[1] - t3.y) / n)
    s1, s2 = dict(pads)["S1"], dict(pads)["S2"]
    row = from_shaft(((s1[0] + s2[0]) / 2, (s1[1] + s2[1]) / 2))
    t4_dir = from_shaft((t4.x, t4.y))
    assert row[0] * t4_dir[0] + row[1] * t4_dir[1] == pytest.approx(0.8944, abs=1e-4)


@pytest.mark.parametrize("side", L.SIDES)
def test_encoder_pose_keeps_the_trial_clearances(side):
    """Why the left half turns the part: the nearest pad stays 3.795 mm from the centre of a dia 4.0
    stabiliser hole of T4 (0.795 mm pad copper to hole; an unturned left part leaves 0.295 mm against the
    0.25 mm rule). The T3 diode is on the key centre: its nearest pad centre is a lug, 5.6 mm away (4.0 mm
    pad to pad; at the diode point of an MX key it would be 1.30 mm from a lug joint soldered on its side)."""
    t3, t4 = t3_and_t4(side)
    pads = L.encoder_pads(t3, side)
    dx, dy = L.stab_dir(t4, side)
    housing_holes = [(x + STAB_HOUSING_ACROSS * dx, y + STAB_HOUSING_ACROSS * dy)
                     for x, y in L.stab_holes(t4)]
    assert min(math.dist(at, h) for _, at in pads for h in housing_holes) == pytest.approx(3.795, abs=1e-3)
    diode = L.diode_point(side, "T3")
    nearest, at = min(pads, key=lambda pad: math.dist(pad[1], diode))
    assert (nearest, math.dist(at, diode)) == ("MP", pytest.approx(5.6, abs=1e-3))


def test_envelope_equals_spec():
    """Rev C design spec, section 4: the worse value of EC11E15244B2 and EC11E15244G1 (Alps STEP models,
    z from the mounting face). Each terminal rib face is 0.225 mm outside its pad row."""
    assert (ENC.SHAFT_AXIS, ENC.BODY, ENC.BODY_TOP_Z, ENC.LUG_SPAN) == ((7.5, 2.5), (12.0, 11.7), 4.5, 12.5)
    assert (ENC.COLLAR_D, ENC.COLLAR_TOP_Z) == (7.0, 11.5)
    assert (ENC.SHAFT_D, ENC.SHAFT_FLAT, ENC.SHAFT_TIP_Z, ENC.TERMINAL_TIP_Z) == (6.0, 4.5, 24.5, -3.7)
    rows = {name: abs(x - ENC.SHAFT_AXIS[0]) for name, (x, _) in ENC.PADS}
    assert (ENC.RIB_ACB - rows["A"], ENC.RIB_SWITCH - rows["S1"]) == pytest.approx((0.225, 0.225))
    assert (ENC.RIB_ACB, ENC.RIB_SWITCH) == (7.725, 7.225)
