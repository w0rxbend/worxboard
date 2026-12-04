# SPDX-License-Identifier: GPL-3.0-or-later
"""The case must stand its encoder envelope and spacer opening where `layout.encoder` puts the footprint.
Both are longer on the A-C-B side and turn together, so the model's own encoder_check passes a half that
is turned the wrong way."""
import math

import pytest
from build123d import Vector

import layout as L
from case import worxboard_case as E
from layout import encoder as ENC

ENVELOPE_PART_OF_PAD = {"A": "terminals", "C": "terminals", "B": "terminals", "S2": "terminals",
                        "S1": "terminals", "MP": "lugs"}


@pytest.mark.parametrize("side", L.SIDES)
def test_envelope_stands_on_the_footprint_pads(side):
    key = E.ENCODER(side)
    envelope = E.encoder_parts(side)
    below_the_board = E.Z_SPLIT - 0.5       # the lugs and terminals reach through the PCB to Z 4.9
    for pad, (x, y) in L.encoder_pads(key, side):
        part = envelope[ENVELOPE_PART_OF_PAD[pad]]
        assert part.is_inside(Vector(*E.P(x, y), below_the_board)), f"{side} pad {pad} is not in its envelope"


@pytest.mark.parametrize("side", L.SIDES)
def test_spacer_opening_is_longer_on_the_acb_side(side):
    key = E.ENCODER(side)
    pad_c = dict(L.encoder_pads(key, side))["C"]        # middle of the A-C-B row, on the terminal axis
    reach = math.dist(pad_c, (key.x, key.y))
    to_acb = ((pad_c[0] - key.x) / reach, (pad_c[1] - key.y) / reach)
    (opening,) = E.encoder_opening(side).faces()

    def in_opening(along_terminal_axis: float) -> bool:
        return opening.is_inside(Vector(*E.P(key.x + along_terminal_axis * to_acb[0],
                                             key.y + along_terminal_axis * to_acb[1])))

    assert in_opening(ENC.RIB_ACB + E.ENC_CLEAR)
    assert in_opening(-(ENC.RIB_SWITCH + E.ENC_CLEAR))
    assert not in_opening(-(ENC.RIB_ACB + E.ENC_CLEAR))    # towards T4 the spacer web allows no more
