# SPDX-License-Identifier: GPL-3.0-or-later
"""The WS2 connectivity the integration tests read, from either source:

    netlist(side)     build/<side>/<side>.net, exported by `just pcb-sch <side>` (pin names known)
    board(side)       pcb/<side>/worxboard-<side>.kicad_pcb, the committed board (pad nets, places, holes)

On the board the RP2040 pads are mapped to GPIOs by their QFN numbers in layout/pins.py (RP2040
datasheet pinout); the netlist names them, and a test checks that the two maps agree.

A part keeps its pads as a list, one entry per pad. A footprint may give several pads one name: both
mounting lugs of the rev C encoder are "MP", the four shield pads of J1 are "SH". A map keyed by the
name alone shows one of them and hides the rest, so a lug off its net would pass every test.
"""
from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass, field, replace
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcb/scripts"))

from netcmp import find, find_all, load, parse, val  # noqa: E402  (WS2's own netlist reader)

from layout.pins import PINS  # noqa: E402

MCU = "U1"
GPIO_NAME = re.compile(r"^GPIO(\d+)")
QFN_GPIO = {str(p.qfn): int(GPIO_NAME.match(p.name).group(1)) for p in PINS if GPIO_NAME.match(p.name)}
# A key's switch part and its diode, by reference (LED<n> and its C<n> carry a Key field too)
SWITCH_REF = re.compile(r"(SK|ENC)\d+$")       # MX hot-swap socket, or the encoder at an encoder key (rev C)
DIODE_REF = re.compile(r"D\d+$")
DIODE_K, DIODE_A = "1", "2"                    # Diode:1N4148W / D_SOD-123 pad numbers
ENCODER_REF = "ENC"
ENCODER_SWITCH_PADS = ("S1", "S2")             # the push switch of Device:RotaryEncoder_Switch_MP
POSITION_TOL = 0.01                            # mm: on its layout point (the figure of checks.py "encoder")


def netlist_path(side: str) -> Path:
    return ROOT / f"build/{side}/{side}.net"


def board_path(side: str) -> Path:
    return ROOT / f"pcb/{side}/worxboard-{side}.kicad_pcb"


@dataclass(frozen=True)
class Pad:
    name: str                                 # pad number; not unique within a part
    net: str                                  # "" = no net
    pin: str = ""                             # symbol pin name (netlist only)
    at: tuple[float, float] | None = None     # board x, y of the pad centre (board only)
    drill: tuple[float, ...] = ()             # hole: (diameter,), or a slot's size along the pad's x and y
    angle: float = 0.0                        # angle on the board, the footprint's included (board only)


@dataclass
class Part:
    value: str
    key: str | None                           # Key field: the layout key the part stands at
    pads: list[Pad] = field(default_factory=list)
    layer: str = ""                           # side of the footprint, F.Cu or B.Cu (board only)
    at: tuple[float, float] | None = None     # board x, y of the footprint origin (board only)
    angle: float = 0.0                        # footprint orientation, degrees (board only)

    def point(self, u: float, v: float) -> tuple[float, float]:
        """Board x, y of the point (u, v) of the footprint's own frame (board only). KiCad turns a footprint
        counter-clockwise on screen, with y down."""
        a = math.radians(self.angle)
        return self.at[0] + u * math.cos(a) + v * math.sin(a), self.at[1] - u * math.sin(a) + v * math.cos(a)

    def named(self, name: str) -> list[Pad]:
        """Every pad with this name: two for the encoder's lugs."""
        return [p for p in self.pads if p.name == name]

    def pad(self, name: str) -> Pad:
        """The one pad with this name."""
        pads = self.named(name)
        if len(pads) != 1:
            raise AssertionError(f"{len(pads)} pads named {name}, want exactly one")
        return pads[0]

    def net(self, name: str) -> str:
        return self.pad(name).net

    def centre(self) -> tuple[float, float]:
        """Mean of the pad centres (board only): the footprint origin of a diode or an LED."""
        return (sum(p.at[0] for p in self.pads) / len(self.pads), sum(p.at[1] for p in self.pads) / len(self.pads))

    def rewired(self, nets: dict[str, str]) -> Part:
        """A copy with other nets on the named pads: the wrong boards of the tests' own mistake checks."""
        return replace(self, pads=[replace(p, net=nets.get(p.name, p.net)) for p in self.pads])


@dataclass
class Pcb:
    side: str
    source: str
    parts: dict[str, Part]
    gpio_pads: dict[str, int]                             # U1 pad number -> GPIO

    def gpio(self, net: str) -> int:
        """The one RP2040 GPIO on a net."""
        mcu = self.parts[MCU]
        hits = {g for pad, g in self.gpio_pads.items() if mcu.net(pad) == net}
        if len(hits) != 1:
            raise AssertionError(f"{self.source}: net {net} reaches GPIOs {sorted(hits)}, want exactly one")
        return hits.pop()

    def through(self, net: str, value: str) -> list[str]:
        """The far net of each two-pad part of this value on `net` (a series or pull resistor): one entry
        per part, so two resistors in parallel are two entries."""
        out = []
        for p in self.parts.values():
            nets = [pad.net for pad in p.pads]
            if p.value == value and len(nets) == 2 and net in nets:
                out.append(nets[1 - nets.index(net)])
        return out

    def on_net(self, net: str) -> list[tuple[str, str]]:
        """(reference, pad name) of every pad on a net."""
        return [(ref, pad.name) for ref, part in self.parts.items() for pad in part.pads if pad.net == net]

    def at_key(self, key: str) -> dict[str, Part]:
        """Reference -> part of every part with this Key field."""
        return {ref: p for ref, p in self.parts.items() if p.key == key}

    def encoder(self) -> Part:
        """The half's one rotary encoder (rev C: ENC135, at thumb key T3)."""
        found = [ref for ref in self.parts if ref.startswith(ENCODER_REF)]
        if len(found) != 1:
            raise AssertionError(f"{self.source}: encoders {found}, want exactly one")
        return self.parts[found[0]]

    def matrix(self) -> dict[str, tuple[Part, Part]]:
        """Key id -> (switch, diode). The switch is the key's MX socket or, at an encoder key, the encoder
        cut down to its push-switch pads: either way two contacts in series with the diode."""
        out = {}
        for key in sorted({p.key for p in self.parts.values() if p.key}):
            here = self.at_key(key)
            switches = [ref for ref in here if SWITCH_REF.match(ref)]
            diodes = [ref for ref in here if DIODE_REF.match(ref)]
            if len(switches) != 1 or len(diodes) != 1:
                raise AssertionError(f"{self.source} key {key}: switch parts {switches}, diodes {diodes}, "
                                     "want one of each")
            switch = here[switches[0]]
            if switches[0].startswith(ENCODER_REF):
                switch = replace(switch, pads=[p for p in switch.pads if p.name in ENCODER_SWITCH_PADS])
            out[key] = (switch, here[diodes[0]])
        return out


@cache
def netlist(side: str) -> Pcb:
    nl = load(netlist_path(side))
    parts = {ref: Part(c.value, c.fields.get("Key") or None,
                       [Pad(number, net, pin=name) for number, (name, net) in c.pins.items()])
             for ref, c in nl.comps.items()}
    gpio_pads = {p.name: int(m.group(1)) for p in parts[MCU].pads if (m := GPIO_NAME.match(p.pin))}
    return Pcb(side, f"{side} netlist", parts, gpio_pads)


def _pose(node: list) -> tuple[float, float, float]:
    """x, y and angle of a node's (at x y [angle]); KiCad leaves out an angle of 0."""
    x, y, *angle = map(float, find(node, "at")[1:])
    return x, y, angle[0] if angle else 0.0


def _board_pads(fp: list, part: Part) -> list[Pad]:
    """The named pads of a board footprint. A pad without a name is a bare hole or a paste aperture."""
    out = []
    for pad in find_all(fp, "pad"):
        if not pad[1]:
            continue
        u, v, angle = _pose(pad)
        drill = tuple(float(t) for t in (find(pad, "drill") or [])[1:] if isinstance(t, str) and t != "oval")
        out.append(Pad(pad[1], val(pad, "net"), at=part.point(u, v), drill=drill, angle=angle))
    return out


@cache
def board(side: str) -> Pcb:
    root = parse(board_path(side).read_text())
    parts = {}
    for fp in find_all(root, "footprint"):
        props = {p[1]: p[2] for p in find_all(fp, "property")}
        x, y, angle = _pose(fp)
        part = Part(props.get("Value", ""), props.get("Key") or None, layer=val(fp, "layer"), at=(x, y),
                    angle=angle)
        parts[props["Reference"]] = replace(part, pads=_board_pads(fp, part))
    return Pcb(side, f"{side} board", parts, dict(QFN_GPIO))
