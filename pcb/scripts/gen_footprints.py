# SPDX-License-Identifier: GPL-3.0-or-later
"""Write the vendored worxboard library (spec §9 stage 1). Idempotent, stdlib only.

  pcb/lib/worxboard.pretty/SW_MX_Hotswap_Kailh.kicad_mod   Kailh CPG151101S11 MX hot-swap socket
  pcb/lib/worxboard.pretty/Stab_MX_2u.kicad_mod            MX 2u plate-stabiliser NPTHs (board only)
  pcb/lib/worxboard.pretty/LED_SK6812MINI-E_ReverseMount.kicad_mod   rev B per-key LED (from stock)
  pcb/lib/worxboard.pretty/RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm.kicad_mod
                                                           rev C T3 encoder (from stock)
  pcb/lib/worxboard.kicad_sym                              SW_Push_MX, SY6280AAC symbols

Hot-swap geometry follows the CPG151101S11 datasheet and ceoloide `switch_mx` (MIT,
Marco Massarelli). The socket is a B.Cu part: the library footprint is drawn as seen
when it is placed on F.Cu, so `place.py` flips it (left/right) onto B.Cu, where it lands
on the spec coordinates: pads (-7.085, -2.54) / (5.842, -5.08), socket holes
(-3.81, -2.54) / (2.54, -5.08). Pad 1 = COL side, pad 2 = diode anode side.
"""
from __future__ import annotations

import re
import sys
import uuid
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "lib"
PRETTY = LIB / "worxboard.pretty"
NS = uuid.UUID("6f0c3f0e-7a51-4c55-9a43-776f72786264")   # stable UUIDs per item

FP_VERSION = 20260206      # KiCad 10 footprint format
SYM_VERSION = 20251024     # KiCad 10 symbol format

# MX switch (front view, mm)
MX_CENTRE_D = 4.0
MX_PEG_D = 1.75
MX_PEG_X = 5.08
CELL = 19.05               # 1u keycap outline on F.Fab
MX_CUT = 14.0              # plate cut-out outline on Dwgs.User
# Kailh socket, mirrored here so the flip onto B.Cu gives the spec coordinates
SOCKET_HOLE_D = 3.0
SOCKET_HOLES = ((3.81, -2.54), (-2.54, -5.08))
SOCKET_PAD = (2.55, 2.5)
SOCKET_PADS = (("1", 7.085, -2.54), ("2", -5.842, -5.08))
SOCKET_BODY = (-5.0, -7.6, 7.0, -0.4)          # x0, y0, x1, y1 of the socket body (library frame)
CRTYD_MARGIN = 0.25
# Rev B LED: KiCad's stock SK6812MINI-E reverse-mount footprint (3.4 x 3.0 mm cutout, pads at x +-2.725)
# leaves 0.247 mm from the pad corners to the cutout's corner arcs. The copy moves the four pads 0.1 mm
# outward: >= 0.3 mm to the cutout, the 1.34 mm leads (body edge 1.6 -> tip 2.94) still land 0.79 mm on
# the pads (docs/deviations.md REVB-1). Read from the pinned kicad/kicad:10.0.7 image (stage A runs there)
STOCK_LED = Path("/usr/share/kicad/footprints/LED_SMD.pretty/LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount.kicad_mod")
LED_NAME = "LED_SK6812MINI-E_ReverseMount"
LED_PAD_X, LED_PAD_SHIFT = 2.725, 0.1
# Rev C encoder (docs/deviations.md REVC): KiCad's stock Alps EC11E footprint under its stock name,
# origin on pad A, from the same image. The copy has
#  - the five signal drills at 1.1 mm (stock 1.0, which JLC may finish at 0.92: the terminals are 0.9 +-0.1);
#  - the two lug slots at 3.0 x 1.5 mm in 3.4 x 2.0 mm pads (stock 2.8 x 1.5 in 3.2 x 2.0: JLC asks for a
#    plated slot at least twice as long as wide, and its own footprint for the part has 3.0 x 1.5);
#  - a cross-shaped courtyard, the stock F.Fab body and the pads each grown by CRTYD_MARGIN (the stock
#    rectangle, x -1.5..16 and y -4.6..9.6, overlaps the courtyard of mounting hole H1);
#  - no 3D model (the pinned image has none for it; the case fit reads layout/encoder.py).
STOCK_ENC = Path("/usr/share/kicad/footprints/Rotary_Encoder.pretty",
                 "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm.kicad_mod")
ENC_NAME = STOCK_ENC.stem
ENC_DESCR = ("worxboard: stock footprint, signal drills 1.1 mm, lug slots 3.0 x 1.5 mm, cross courtyard, "
             "no 3D model. Alps EC11E rotary encoder with push switch, vertical, 20 mm shaft (Alps Alpine "
             "EC11E15244B2, LCSC C470754; second source EC11E15244G1, C370970), "
             "https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/")
ENC_SIGNAL_PADS, ENC_LUG_PADS = 5, 2             # A, B, C, S1, S2 and the two MP lugs
ENC_SIGNAL_DRILL = 1.1
ENC_LUG_PAD, ENC_LUG_SLOT = (3.4, 2.0), (3.0, 1.5)
ENC_CRTYD_BODY = (1.25, -3.55, 13.75, 8.55)      # x0, y0, x1, y1 in the footprint frame
ENC_CRTYD_PINS = (-1.25, -1.25, 15.75, 6.25)     # the A-C-B and S2-S1 pad columns: one bar across the body
ENC_CRTYD_LUGS = (5.55, -4.35, 9.45, 9.35)       # the two lug pads: one bar along the body
# MX 2u stabiliser (long axis along x)
STAB_X = 11.938
STAB_TOP = (-6.985, 3.05)                      # y, diameter (wire end)
STAB_BOTTOM = (8.255, 4.0)


def _u(*parts: object) -> str:
    return str(uuid.uuid5(NS, "/".join(map(str, parts))))


def _f(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".") if v != int(v) else str(int(v))


def _text(kind: str, value: str, at: tuple[float, float], layer: str, name: str, hide: bool = False) -> str:
    h = " (hide yes)" if hide else ""
    return (f'\t(property "{kind}" "{value}" (at {_f(at[0])} {_f(at[1])} 0) (layer "{layer}"){h}'
            f' (uuid "{_u(name, kind)}") (effects (font (size 1 1) (thickness 0.15))))\n')


def _rect(x0: float, y0: float, x1: float, y1: float, layer: str, width: float, name: str) -> str:
    return (f'\t(fp_rect (start {_f(x0)} {_f(y0)}) (end {_f(x1)} {_f(y1)})'
            f' (stroke (width {width}) (type solid)) (fill no) (layer "{layer}")'
            f' (uuid "{_u(name, layer, x0, y0)}"))\n')


def _npth(x: float, y: float, d: float, name: str) -> str:
    return (f'\t(pad "" np_thru_hole circle (at {_f(x)} {_f(y)}) (size {_f(d)} {_f(d)}) (drill {_f(d)})'
            f' (layers "*.Cu" "*.Mask") (uuid "{_u(name, "npth", x, y)}"))\n')


def _footprint(name: str, descr: str, attr: str, body: str) -> str:
    return (f'(footprint "{name}"\n\t(version {FP_VERSION})\n\t(generator "worxboard_gen_footprints")\n'
            f'\t(generator_version "10.0")\n\t(layer "F.Cu")\n\t(descr "{descr}")\n'
            + _text("Reference", "REF**", (0, -8.5), "F.SilkS", name)
            + _text("Value", name, (0, 8.5), "F.Fab", name)
            + f'\t(attr {attr})\n' + body + '\t(embedded_fonts no)\n)\n')


def mx_hotswap() -> str:
    n = "SW_MX_Hotswap_Kailh"
    body = _npth(0, 0, MX_CENTRE_D, n) + _npth(-MX_PEG_X, 0, MX_PEG_D, n) + _npth(MX_PEG_X, 0, MX_PEG_D, n)
    body += "".join(_npth(x, y, SOCKET_HOLE_D, n) for x, y in SOCKET_HOLES)
    for num, x, y in SOCKET_PADS:
        body += (f'\t(pad "{num}" smd rect (at {_f(x)} {_f(y)}) (size {_f(SOCKET_PAD[0])} {_f(SOCKET_PAD[1])})'
                 f' (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{_u(n, "pad", num)}"))\n')
    c = CELL / 2
    body += _rect(-c, -c, c, c, "F.Fab", 0.1, n)
    body += _rect(-MX_CUT / 2, -MX_CUT / 2, MX_CUT / 2, MX_CUT / 2, "Dwgs.User", 0.1, n)
    px, py = SOCKET_PAD[0] / 2, SOCKET_PAD[1] / 2
    xs = [SOCKET_BODY[0], SOCKET_BODY[2], *(x + d for _, x, _ in SOCKET_PADS for d in (-px, px))]
    ys = [SOCKET_BODY[1], SOCKET_BODY[3], *(y + d for _, _, y in SOCKET_PADS for d in (-py, py))]
    m = CRTYD_MARGIN
    body += _rect(min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m, "F.CrtYd", 0.05, n)
    body += _rect(*SOCKET_BODY, "F.SilkS", 0.12, n)
    return _footprint(n, "Kailh CPG151101S11 MX hot-swap socket (B.Cu after flip), MX centre and peg NPTHs",
                      "smd", body)


def stab_2u() -> str:
    n = "Stab_MX_2u"
    body = ""
    for sx in (-STAB_X, STAB_X):
        for y, d in (STAB_TOP, STAB_BOTTOM):
            body += _npth(sx, y, d, n)
    return _footprint(n, "Cherry MX 2u plate-mount stabiliser holes, long axis along x",
                      "board_only exclude_from_pos_files exclude_from_bom", body)


def sk6812mini_e() -> str | None:
    """The stock reverse-mount footprint with the pads 0.1 mm further out (None outside the container)."""
    if not STOCK_LED.is_file():
        return None
    text = STOCK_LED.read_text()
    n = 0

    def out(m: re.Match) -> str:
        nonlocal n
        n += 1
        return f"(at {m.group(1)}{LED_PAD_X + LED_PAD_SHIFT:g} {m.group(2)})"
    text = re.sub(r"\(at (-?)2\.725 (-?0\.75)\)", out, text)
    if n != 4:
        raise SystemExit(f"{STOCK_LED.name}: expected 4 pads at x +-2.725, found {n}")
    text = text.replace('(footprint "LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount"', f'(footprint "{LED_NAME}"', 1)
    return text.replace('(descr "RGB LED with integrated controller',
                        '(descr "worxboard: stock footprint, pads moved 0.1 mm out (>= 0.3 mm to the cutout). RGB LED with integrated controller', 1)


def _cross(body: tuple, across: tuple, along: tuple) -> list[tuple[float, float]]:
    """Outline of a rectangle joined with a wider bar across it and a taller bar along it, each given as
    (x0, y0, x1, y1): 20 corners, from the top left of the bar along it."""
    bx0, by0, bx1, by1 = body
    ax0, ay0, ax1, ay1 = across
    lx0, ly0, lx1, ly1 = along
    return [(lx0, ly0), (lx1, ly0), (lx1, by0), (bx1, by0), (bx1, ay0), (ax1, ay0), (ax1, ay1), (bx1, ay1),
            (bx1, by1), (lx1, by1), (lx1, ly1), (lx0, ly1), (lx0, by1), (bx0, by1), (bx0, ay1), (ax0, ay1),
            (ax0, ay0), (bx0, ay0), (bx0, by0), (lx0, by0)]


def _poly(points: list[tuple[float, float]], layer: str, width: float, name: str) -> str:
    pts = " ".join(f"(xy {_f(x)} {_f(y)})" for x, y in points)
    return (f'\t(fp_poly (pts {pts}) (stroke (width {width}) (type solid)) (fill no) (layer "{layer}")'
            f' (uuid "{_u(name, layer, "poly")}"))\n')


def _edit(text: str, pattern: str, new: str, count: int) -> str:
    """The stock encoder footprint with every match of `pattern` replaced by `new`; it must have `count`."""
    text, found = re.subn(pattern, lambda _: new, text, flags=re.MULTILINE)
    if found != count:
        raise SystemExit(f"{STOCK_ENC.name}: expected {count} x {pattern!r}, found {found}")
    return text


def ec11e() -> str | None:
    """The stock Alps EC11E footprint with wider signal drills and lug slots, a cross-shaped courtyard and
    no 3D model (None outside the container)."""
    if not STOCK_ENC.is_file():
        return None
    text = STOCK_ENC.read_text()
    text = _edit(text, r'^\t\(descr "[^"\n]*"\)$', f'\t(descr "{ENC_DESCR}")', 1)
    text = _edit(text, r"^\t\t\(drill 1\)$", f"\t\t(drill {_f(ENC_SIGNAL_DRILL)})", ENC_SIGNAL_PADS)
    text = _edit(text, r"^\t\t\(size 3\.2 2\)\n\t\t\(drill oval 2\.8 1\.5\)$",
                 f"\t\t(size {_f(ENC_LUG_PAD[0])} {_f(ENC_LUG_PAD[1])})\n"
                 f"\t\t(drill oval {_f(ENC_LUG_SLOT[0])} {_f(ENC_LUG_SLOT[1])})", ENC_LUG_PADS)
    stock_edge = (r'\t\(fp_line\n\t\t\(start [^)]*\)\n\t\t\(end [^)]*\)\n'
                  r'\t\t\(stroke\n(?:\t\t\t.*\n)*\t\t\)\n'
                  r'\t\t\(layer "F\.CrtYd"\)\n\t\t\(uuid "[^"]*"\)\n\t\)\n')
    cross = _poly(_cross(ENC_CRTYD_BODY, ENC_CRTYD_PINS, ENC_CRTYD_LUGS), "F.CrtYd", 0.05, ENC_NAME)
    text = _edit(text, f"(?:{stock_edge}){{4}}", cross, 1)      # the stock rectangle: four lines in a row
    if text.count('(layer "F.CrtYd")') != 1:
        raise SystemExit(f"{STOCK_ENC.name}: more courtyard items than the four lines of the stock rectangle")
    return _edit(text, r'^\t\(model "[^"\n]*"\n(?:\t\t.*\n)*\t\)\n', "", 1)


def _prop(name: str, value: str, y: float, hide: bool = True) -> str:
    h = " (hide yes)" if hide else ""
    return f'\t\t(property "{name}" "{value}" (at 0 {_f(y)} 0){h} (effects (font (size 1.27 1.27))))\n'


def _pin(num: str, x: float, angle: int) -> str:
    return (f'\t\t\t(pin passive line (at {_f(x)} 0 {angle}) (length 2.54)'
            f' (name "{num}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))\n')


def _pin_at(kind: str, name: str, num: str, x: float, y: float, angle: int) -> str:
    return (f'\t\t\t(pin {kind} line (at {_f(x)} {_f(y)} {angle}) (length 2.54)'
            f' (name "{name}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))\n')


def sy6280() -> str:
    """Silergy SY6280AAC current-limited load switch, SOT-23-5 (datasheet AN_SY6280 pinout: 1 OUT,
    2 GND, 3 ISET, 4 EN, 5 IN; Ilim = 6800 / Rset). Rev B VLED switch for the per-key RGB."""
    g = '(stroke (width 0.254) (type default)) (fill (type background))'
    return ('\t(symbol "SY6280AAC" (pin_names (offset 1.016))\n'
            '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            + _prop("Reference", "U", 6.35, hide=False) + _prop("Value", "SY6280AAC", -6.35, hide=False)
            + _prop("Footprint", "Package_TO_SOT_SMD:SOT-23-5", -8.89)
            + _prop("Datasheet", "https://www.lcsc.com/datasheet/C55136.pdf", -8.89)
            + _prop("Description", "Current-limited high-side load switch, 2.4-5.5 V, Ilim = 6800/Rset", 0)
            + '\t\t(symbol "SY6280AAC_0_1"\n'
            f'\t\t\t(rectangle (start -5.08 5.08) (end 5.08 -5.08) {g})\n'
            '\t\t)\n\t\t(symbol "SY6280AAC_1_1"\n'
            + _pin_at("power_in", "IN", "5", -7.62, 2.54, 0) + _pin_at("input", "EN", "4", -7.62, -2.54, 0)
            + _pin_at("power_out", "OUT", "1", 7.62, 2.54, 180) + _pin_at("passive", "ISET", "3", 7.62, -2.54, 180)
            + _pin_at("power_in", "GND", "2", 0, -7.62, 90)
            + '\t\t)\n\t\t(embedded_fonts no)\n\t)\n')


def symbols() -> str:
    g = '(stroke (width 0) (type default)) (fill (type none))'
    return (f'(kicad_symbol_lib\n\t(version {SYM_VERSION})\n\t(generator "worxboard_gen_footprints")\n'
            '\t(generator_version "10.0")\n'
            '\t(symbol "SW_Push_MX" (pin_numbers (hide yes)) (pin_names (offset 1.016) (hide yes))\n'
            '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            + _prop("Reference", "SK", 2.54, hide=False) + _prop("Value", "SW_Push_MX", -1.524, hide=False)
            + _prop("Footprint", "worxboard:SW_MX_Hotswap_Kailh", 5.08)
            + _prop("Datasheet", "", 5.08)
            + _prop("Description", "MX key switch in a Kailh hot-swap socket", 0)
            + '\t\t(symbol "SW_Push_MX_0_1"\n'
            f'\t\t\t(circle (center -2.032 0) (radius 0.508) {g})\n'
            f'\t\t\t(circle (center 2.032 0) (radius 0.508) {g})\n'
            f'\t\t\t(polyline (pts (xy 2.54 1.27) (xy -2.54 1.27)) {g})\n'
            f'\t\t\t(polyline (pts (xy 0 1.27) (xy 0 3.048)) {g})\n'
            '\t\t)\n\t\t(symbol "SW_Push_MX_1_1"\n'
            + _pin("1", -5.08, 0) + _pin("2", 5.08, 180)
            + '\t\t)\n\t\t(embedded_fonts no)\n\t)\n' + sy6280() + ')\n')


def main() -> int:
    PRETTY.mkdir(parents=True, exist_ok=True)
    out = {PRETTY / "SW_MX_Hotswap_Kailh.kicad_mod": mx_hotswap(),
           PRETTY / "Stab_MX_2u.kicad_mod": stab_2u(),
           LIB / "worxboard.kicad_sym": symbols()}
    for name, text in ((LED_NAME, sk6812mini_e()), (ENC_NAME, ec11e())):
        if text is not None:                       # outside the container: the committed copy stays
            out[PRETTY / f"{name}.kicad_mod"] = text
    for path, text in out.items():
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            print(f"wrote {path.relative_to(LIB.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
