# SPDX-License-Identifier: GPL-3.0-or-later
"""The rev C encoder on the committed boards: its nets, its place and its holes.

Thumb key T3 of each half carries an Alps EC11E15244B2 in place of the MX switch (docs/deviations.md
REVC). The firmware side of the knob is in test_pins.py, the pad table in test_datasheet_pins.py and
the part counts in test_stock.py. Here the board is held to

    the layout     which key it is, and where each pad and the key's diode are (layout/encoder.py)
    the pin map    the click as a matrix key; the phases on their GPIOs, each with one pull-up
    the drawing    Alps EC11 catalogue (LCSC C470754), p. 3, drawing No. 5: the hole pattern
    the fab        holes that take the part and that JLCPCB makes

Each test says what is wrong with a board that fails it.
"""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

import layout
import pcbdata
from layout import pins

SIDES = ("left", "right")
ENCODER, DIODE = "ENC135", "D135"          # T3 is key 35 of a half; SK135 is the reference that went
PHASE_GPIO = {"A": pins.ENC_A, "B": pins.ENC_B}
COMMON, LUG = "C", "MP"                    # KiCad pad names; both mounting lugs are "MP"
SWITCH_COL, SWITCH_NODE = "S2", "S1"       # push switch: the column side, and the side on the diode
PULL_UP, PULL_UP_RAIL, GND = "10k", "3V3", "GND"

# Drawing No. 5, "PCB mounting hole dimensions, viewed from the insertion side": x to the right and
# y up the page from the shaft axis, mm. Alps letters the push switch D-E; KiCad's pads are S2-S1
ALPS_HOLES = {"A": (-2.5, -7.5), "C": (0.0, -7.5), "B": (2.5, -7.5), "S2": (-2.5, 7.0), "S1": (2.5, 7.0)}
ALPS_HOLE_D = 1.0                          # "5-ø1 holes"
ALPS_LUG_SLOT = (2.6, 1.5)                 # the two lug slots, long side first
# REVC-4: a ø1.0 hole may finish at 0.92 mm at JLC and the terminal is 0.9 mm wide, so ø1.1; JLC's PCB
# capabilities ask for a plated slot at least twice as long as wide, so 3.0 x 1.5 (KiCad's stock: 2.8)
SIGNAL_DRILL = (1.1,)
LUG_SLOT = (3.0, 1.5)                      # long side first
SLOT_SQUARE_TOL = 0.1                      # degrees: a slot's long side off square to the line from the shaft
JLC_SLOT_RATIO = 2

Point = tuple[float, float]


def encoder_key(side: str) -> layout.Key:
    (key,) = [k for k in layout.keys(side) if k.encoder]
    return key


def misplaced(part: pcbdata.Part, wanted: list[tuple[str, Point]]) -> list[str]:
    """Each wanted (pad name, point) that no pad of that name is on, and each pad that is on none."""
    loose, errors = list(part.pads), []
    for name, point in wanted:
        on_point = [p for p in loose if p.name == name and math.dist(p.at, point) < pcbdata.POSITION_TOL]
        if on_point:
            loose.remove(on_point[0])
        else:
            errors.append(f"no pad {name} at ({point[0]:.3f}, {point[1]:.3f})")
    return errors + [f"pad {p.name} at ({p.at[0]:.3f}, {p.at[1]:.3f}) is on no wanted point" for p in loose]


def shaft_axis(encoder: pcbdata.Part) -> Point:
    """Where the shaft of this part stands on the board: midway between its two lugs."""
    lugs = [p.at for p in encoder.named(LUG)]
    assert len(lugs) == 2, f"{len(lugs)} lug pads, want two"
    return (lugs[0][0] + lugs[1][0]) / 2, (lugs[0][1] + lugs[1][1]) / 2


def alps_holes(encoder: pcbdata.Part) -> list[tuple[str, Point]]:
    """Where drawing No. 5 puts the five terminals of this part, in board coordinates seen from the top.
    The part gives the frame: its shaft axis, and the page's "up", which runs from terminal C to the
    axis."""
    axis = shaft_axis(encoder)
    common = encoder.pad(COMMON).at
    reach = math.dist(axis, common)
    up = ((axis[0] - common[0]) / reach, (axis[1] - common[1]) / reach)
    right = (-up[1], up[0])                # a quarter turn of "up" on a board drawn y down: no mirror
    return [(name, (axis[0] + x * right[0] + y * up[0], axis[1] + x * right[1] + y * up[1]))
            for name, (x, y) in ALPS_HOLES.items()]


def terminals(encoder: pcbdata.Part) -> pcbdata.Part:
    """The encoder without its lugs: the five pads that carry a signal."""
    return replace(encoder, pads=[p for p in encoder.pads if p.name != LUG])


def long_side(slot: pcbdata.Pad) -> Point:
    """Unit vector along a slot's long side, on the board. The drill gives the slot's size along its pad's
    own x and y, and the pad's x points at the pad angle (KiCad: counter-clockwise on screen, y down)."""
    width, height = slot.drill
    a = math.radians(slot.angle if width >= height else slot.angle + 90)
    return math.cos(a), -math.sin(a)


def turned_slots(encoder: pcbdata.Part) -> list[str]:
    """Each lug slot whose long side is more than SLOT_SQUARE_TOL off square to the line from the shaft
    axis to its lug."""
    axis, errors = shaft_axis(encoder), []
    for lug in encoder.named(LUG):
        (ux, uy), (rx, ry) = long_side(lug), (lug.at[0] - axis[0], lug.at[1] - axis[1])
        # 0 when the long side is square to that line, 90 when the slot points at the shaft
        off = math.degrees(math.asin(min(abs(ux * rx + uy * ry) / math.hypot(rx, ry), 1.0)))
        if off > SLOT_SQUARE_TOL:
            errors.append(f"lug slot at ({lug.at[0]:.3f}, {lug.at[1]:.3f}) is {off:.1f} deg off square")
    return errors


# ---- the encoder key ---------------------------------------------------------------------------------

@pytest.mark.parametrize("side", SIDES)
def test_encoder_key_holds_the_encoder_and_its_diode_only(side):
    """Nothing else stands at the encoder key. A socket there lies where the encoder's terminals and
    lugs come through, and an LED or its capacitor sits among their joints, which are soldered on the
    LEDs' side. A rev B board has SK135, LED134 and C134 here, and no encoder."""
    assert sorted(pcbdata.board(side).at_key(encoder_key(side).id)) == [DIODE, ENCODER]


@pytest.mark.parametrize("side", SIDES)
def test_click_is_a_matrix_key(side):
    """The push reads like any key of the col2row scan: column, S2, S1, diode, row, at the (row, column)
    that the keymap binds for this key. With the diode turned round the scan never sees the click; on
    another row or column it types another key. A third pad on the switch node is a path past the
    diode: ghost keys."""
    key, pcb = encoder_key(side), pcbdata.board(side)
    encoder, diode = pcb.encoder(), pcb.parts[DIODE]
    node = encoder.net(SWITCH_NODE)
    assert encoder.net(SWITCH_COL) == f"COL{key.col}"
    assert (diode.net(pcbdata.DIODE_A), diode.net(pcbdata.DIODE_K)) == (node, f"ROW{key.row}")
    assert sorted(pcb.on_net(node)) == [(DIODE, pcbdata.DIODE_A), (ENCODER, SWITCH_NODE)]


# ---- the phases --------------------------------------------------------------------------------------

@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("terminal", sorted(PHASE_GPIO))
def test_phase_reaches_its_gpio(side, terminal):
    """Terminal A ends on the RP2040's GPIO24 pad and B on GPIO25 (layout/pins.py ENC_A, ENC_B). The
    firmware crosses the two for exactly this wiring (test_pins.py). Swapped on the copper, the knob
    counts backwards; on any other pin it does nothing."""
    pcb = pcbdata.board(side)
    assert pcb.gpio(pcb.encoder().net(terminal)) == PHASE_GPIO[terminal]


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("terminal", sorted(PHASE_GPIO))
def test_phase_has_one_pull_up_and_nothing_else(side, terminal):
    """One 10k from the phase to 3V3, found by its nets, whatever its reference (REVC-7: R17, R18). The
    net joins the terminal, the GPIO pad and that resistor: no series resistor, no capacitor, no test
    pad. With the RP2040's own 50-80k pull-up alone, contact noise that Alps allows reads as a closed
    contact. A second 10k halves the value, and one to another rail puts that rail on a 3.3 V pin."""
    pcb = pcbdata.board(side)
    net = pcb.encoder().net(terminal)
    assert pcb.through(net, PULL_UP) == [PULL_UP_RAIL]
    assert len(pcb.on_net(net)) == 3, f"{side} {net} joins {pcb.on_net(net)}"


@pytest.mark.parametrize("side", SIDES)
def test_common_and_both_lugs_are_on_gnd(side):
    """C is the common of both phases: off GND, no phase is ever pulled low and the knob is dead. The
    lugs are the metal frame that carries the shaft, grounded by the pin map (REVC-3). They are two
    pads with one name, so both are counted: a reader keyed by pad name passes a board with one lug
    floating."""
    encoder = pcbdata.board(side).encoder()
    assert encoder.net(COMMON) == GND
    assert [lug.net for lug in encoder.named(LUG)] == [GND, GND]


# ---- the board follows the layout and the drawing ------------------------------------------------------

@pytest.mark.parametrize("side", SIDES)
def test_encoder_stands_where_the_layout_puts_it(side):
    """On the top side, with each of the seven pads on its layout/encoder.py point: the shaft is then on
    the key centre. The plate, the spacer and the case are cut for the shaft and the body from the same
    layout, so a part off its point does not go through them. The left part is turned half way round
    (REVC-5): left unturned, it fails here."""
    key, encoder = encoder_key(side), pcbdata.board(side).encoder()
    assert encoder.layer == "F.Cu"
    assert not (errors := misplaced(encoder, layout.encoder_pads(key, side))), f"{side}: " + "; ".join(errors)


@pytest.mark.parametrize("side", SIDES)
def test_hole_pattern_is_the_alps_drawing(side):
    """Pad A is where terminal A of the part comes through, seen from the side the part goes in. The
    pattern is its own mirror image, so the part also fits a mirrored footprint, with A and B exchanged:
    every net is then right and the knob counts backwards. The pitch is held on the way: rows of 5 mm,
    7.5 and 7 mm from the shaft axis."""
    encoder = pcbdata.board(side).encoder()
    assert not (errors := misplaced(terminals(encoder), alps_holes(encoder))), f"{side}: " + "; ".join(errors)


@pytest.mark.parametrize("side", SIDES)
def test_key_diode_is_under_the_shaft(side):
    """D135 is on the bottom side on the key centre, which is layout's diode point of an encoder key
    (REVC-6). At the diode point of an MX key, 8.5 mm down the key, a diode pad is 1.3 mm from a lug
    joint that is soldered on the same side: a bridge there ties the matrix to GND."""
    key, diode = encoder_key(side), pcbdata.board(side).parts[DIODE]
    assert diode.layer == "B.Cu"
    assert math.dist(diode.centre(), layout.diode_point(side, key.id)) < pcbdata.POSITION_TOL
    assert math.dist(diode.centre(), (key.x, key.y)) < pcbdata.POSITION_TOL


@pytest.mark.parametrize("side", SIDES)
def test_holes_take_the_part_and_suit_the_fab(side):
    """Five round holes of 1.1 mm for the terminals and two plated slots of 3.0 x 1.5 mm for the lugs
    (REVC-4). Like the drawing's slots, each runs across the line from the shaft axis to its lug. A slot
    turned a quarter round points at the shaft and is 1.5 mm wide where the drawing's is 2.6: the frame
    does not go in, yet the slot has the right size and stands in the right place."""
    encoder = pcbdata.board(side).encoder()
    assert [p.drill for p in terminals(encoder).pads] == [SIGNAL_DRILL] * len(ALPS_HOLES)
    assert [p.drill for p in encoder.named(LUG)] == [LUG_SLOT, LUG_SLOT]
    assert not (errors := turned_slots(encoder)), f"{side}: " + "; ".join(errors)


def test_signal_drill_and_lug_slot_take_the_part_and_suit_the_fab():
    """The sizes the board test asks for. Under the drawing's ø1 holes and 2.6 x 1.5 slots the part does
    not go in. JLC's capabilities ask for a plated slot at least twice as long as wide: the 2.8 x 1.5 slot
    of KiCad's stock footprint is not."""
    assert SIGNAL_DRILL[0] >= ALPS_HOLE_D
    assert LUG_SLOT[0] >= ALPS_LUG_SLOT[0] and LUG_SLOT[1] >= ALPS_LUG_SLOT[1]
    assert LUG_SLOT[0] >= JLC_SLOT_RATIO * LUG_SLOT[1]


# ---- the checks catch the mistakes they exist for ------------------------------------------------------

MIRRORED = {"A": "B", "B": "A", "S1": "S2", "S2": "S1"}   # pad -> the pad whose hole it takes


def test_hole_pattern_check_rejects_a_mirrored_footprint():
    encoder = pcbdata.board("left").encoder()
    hole = {p.name: p.at for p in terminals(encoder).pads}
    mirrored = replace(encoder, pads=[replace(p, at=hole[MIRRORED[p.name]]) if p.name in MIRRORED else p
                                      for p in encoder.pads])
    errors = misplaced(terminals(mirrored), alps_holes(mirrored))
    assert len(errors) == 2 * len(MIRRORED) and errors[0].startswith("no pad A at")


def test_slot_check_rejects_slots_turned_a_quarter_round():
    encoder = pcbdata.board("left").encoder()
    turned = replace(encoder, pads=[replace(p, angle=encoder.angle + 90) if p.name == LUG else p
                                    for p in encoder.pads])
    assert len(turned_slots(turned)) == 2
