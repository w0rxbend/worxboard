# SPDX-License-Identifier: GPL-3.0-or-later
"""Rotary encoder at an encoder key (rev C: T3, `Key.encoder`): footprint pose and part envelope.

One Alps EC11E vertical encoder with push switch stands on the PCB top side (F.Cu, not flipped) in place
of the MX switch, with its shaft axis on the key centre. pcb/scripts/place.py, the case model and the
tests read the pose from here, so that nobody else hard-codes it (docs/deviations.md REVC).

Frames and angles:
- Footprint frame: the stock KiCad 10.0.7 footprint
  `Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm` seen from the top side, mm, +y down on
  screen like the board. Its origin is pad A, not the shaft. +x runs from the A-C-B row to the push
  switch row, +y from A to B.
- Board frame: the KiCad frame of one half, the one `layout.keys(side)` uses (mm, +y towards the user).
- Angles: degrees, positive counter-clockwise on screen, like `Key.rot` and a KiCad footprint
  orientation. A footprint at angle a has its +x along `local_axes(a)[0]` = (cos a, -sin a) and its +y
  along `local_axes(a)[1]` = (sin a, cos a) in the board frame.
"""
from __future__ import annotations

from .keys import Key, local_axes

# Stock footprint, footprint frame
SHAFT_AXIS = (7.5, 2.5)
PADS = (                         # pad name in the KiCad footprint, pad centre
    ("A", (0.0, 0.0)), ("C", (0.0, 2.5)), ("B", (0.0, 5.0)),     # phases and common: 7.5 mm from the axis
    ("S2", (14.5, 0.0)), ("S1", (14.5, 5.0)),                    # push switch (Alps D, E): 7.0 mm, other side
    ("MP", (7.5, -3.1)), ("MP", (7.5, 8.1)),                     # the two mounting lugs: 5.6 mm
)

# Footprint angle minus key rot. The part cannot be mirrored, so the left half turns it half way round:
# on both halves the A-C-B row then lies along the PCB edge beside T3 and the switch row faces T4, its
# pads 0.79 mm clear of T4's stabiliser hole (0.29 mm on a left half that is not turned)
TURN = {"right": 0.0, "left": 180.0}

# Envelope for the case: the worse value of EC11E15244B2 (LCSC C470754) and its second source
# EC11E15244G1 (C370970), measured on the Alps STEP models EC11E-15SW and EC11E-05SW. The body, the lugs,
# the collar and the shaft are centred on SHAFT_AXIS; a z is mm above the mounting face, the PCB top
BODY = (12.0, 11.7)              # along footprint x and y
BODY_TOP_Z = 4.5
# Along footprint y, over the two lug slots of the Alps hole pattern: not a STEP measure. In the STEP the
# lugs are 11.7 over all above the PCB top and their free snap kinks reach 13.1 about 1.6 mm below it
LUG_SPAN = 12.5
COLLAR_D = 7.0
COLLAR_TOP_Z = 11.5
SHAFT_D = 6.0
SHAFT_FLAT = 4.5                 # across the D flat
SHAFT_TIP_Z = 24.5
TERMINAL_TIP_Z = -3.7            # below the PCB top
# Terminal rib faces: the outer faces of the terminals, from their tips to 1.7 mm above the PCB top
RIB_ACB, RIB_SWITCH = 7.725, 7.225   # from SHAFT_AXIS: A-C-B row (-x), switch row (+x)


def encoder_angle(k: Key, side: str) -> float:
    """Footprint angle of the encoder at k, a key of `keys(side)`: k.rot + TURN[side], in degrees,
    positive counter-clockwise on screen. T3: 25.0 on the right half, 155.0 on the left."""
    return k.rot + TURN[side]


def _board_point(k: Key, side: str, at: tuple[float, float]) -> tuple[float, float]:
    """Board-frame position of the footprint-frame point `at`; SHAFT_AXIS lands on the key centre."""
    ax, ay = local_axes(encoder_angle(k, side))
    dx, dy = at[0] - SHAFT_AXIS[0], at[1] - SHAFT_AXIS[1]
    return (k.x + dx * ax[0] + dy * ay[0], k.y + dx * ax[1] + dy * ay[1])


def encoder_origin(k: Key, side: str) -> tuple[float, float]:
    """Board-frame position (mm) of the footprint origin, pad A, of the encoder at k, a key of
    `keys(side)`. A footprint placed here at `encoder_angle(k, side)` has its shaft on the key centre."""
    return _board_point(k, side, (0.0, 0.0))


def encoder_pads(k: Key, side: str) -> list[tuple[str, tuple[float, float]]]:
    """(pad name, board-frame pad centre in mm) of the encoder at k, a key of `keys(side)`: seven pads in
    PADS order. The two lugs share the name MP, so a dict of the result keeps only one of them."""
    return [(name, _board_point(k, side, at)) for name, at in PADS]
