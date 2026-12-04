# SPDX-License-Identifier: GPL-3.0-or-later
"""Gate G3 offline: the JLC BOM that design.py gives, that the committed boards carry it (kikit pairs
the schematic's bom.csv with the board's pos.csv and copper), that the committed order packages list
it, and the verdicts of stock.py on canned shop records (stock.py itself needs the network; run it on
the day of ordering)."""
from __future__ import annotations

import math
import zipfile
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

import stock  # first: puts pcb/scripts on sys.path
import netcmp  # noqa: I001
import pcbdata
from design import design

ROOT = Path(__file__).resolve().parents[2]
SIDES = ("left", "right")
COPPER_ONLY = ("JP", "TP", "H")          # solder jumper, test pads, mounting holes: nothing to fit
# Rev C, per half. The parts that stand at a key, by reference: 36 sockets and the encoder, 37 matrix
# diodes, 36 LEDs with their capacitors. A 37th socket, LED or capacitor can only be at the encoder key,
# where the encoder's terminals and lugs come through the board
KEYED_PARTS = {"SK": 36, "ENC": 1, "D": 37, "LED": 36, "C": 36}
# The parts JLC fits. Rev B has 201 too: a socket, an LED and its capacitor went, the encoder and two
# pull-ups came. So this total does not tell the revisions apart; KEYED_PARTS and the order test do
FITTED = 201
NOT_FITTED = {"board_only", "dnp", "exclude_from_bom", "exclude_from_pos_files"}    # footprint attributes
ORDER_LCSC = "LCSC"                      # column prefix: "LCSC Part #" (JLC), "LCSC # (alternate source)" (PCBWay)
ENCODER = "ENC135"
# How a placement table places ENC135 on its KiCad footprint, whose origin is pad A: (offset in the
# footprint's frame, turn). PCBWay takes KiCad's origin and angle. JLC's own footprint of the part has its
# origin midway between the two pin rows and lies a quarter turn round (docs/deviations.md REVC-4)
ENCODER_PLACEMENT = {"jlc": ((7.25, 2.5), 270.0), "pcbway": ((0.0, 0.0), 0.0)}
# The placement tables of an order package: path -> (shop, in board coordinates; else the panel's)
PLACEMENTS = {"cpl.csv": ("jlc", False), "bare-board/cpl.csv": ("jlc", True),
              "pcbway/centroid-panel.csv": ("pcbway", False),
              "pcbway/centroid-bare-board.csv": ("pcbway", True)}
PLACEMENT_TOL = 0.01                     # mm and degrees: JLC's tables round to 0.01


def kind(ref: str) -> str:
    """Reference without its number: SK135 -> SK."""
    return ref.rstrip("0123456789")


def fitted(side: str) -> dict[str, str]:
    """Reference -> LCSC number of the parts JLC fits."""
    return {p.ref: p.lcsc for p in design(side) if p.in_bom and not p.dnp}


def order_lines(table: Path) -> list[tuple[str, str | None]]:
    """(designator, LCSC number) of each part an order table names; a placement table has no number."""
    lines = []
    for row in netcmp.read_csv(table):
        codes = [value for column, value in row.items() if column.startswith(ORDER_LCSC)]
        lines += [(ref.strip(), codes[0] if codes else None) for ref in row["Designator"].split(",")]
    return lines


@pytest.mark.parametrize("side", SIDES)
def test_jlc_fits_every_part(side):
    """Turnkey: every part with a body is in the JLC BOM with an LCSC number; nothing is DNP."""
    for p in design(side):
        assert not p.dnp, f"{p.ref} is DNP"
        if p.in_bom:
            assert p.lcsc, f"{p.ref} has no LCSC number"
        else:
            assert kind(p.ref) in COPPER_ONLY and not p.lcsc, f"{p.ref} left out of the BOM"


def test_display_socket_is_assembled():
    per_board, refs = stock.bom()
    j3 = next(p for p in design("right") if p.ref == "J3")
    assert refs[j3.lcsc] == ["J3"] and j3.footprint.endswith("_H5.0mm")


def test_encoder_is_assembled():
    """JLC fits the encoder as it fits J3: a through-hole part on a BOM line of its own. Left to the
    builder, the board is not turnkey. The number is the 30-detent, 15-pulse part with the 1.5 mm push
    that the firmware's steps and triggers-per-rotation are set for."""
    _, refs = stock.bom()
    encoder = next(p for p in design("right") if p.ref == "ENC135")
    assert refs[encoder.lcsc] == ["ENC135"]
    assert (encoder.value, encoder.lcsc) == ("EC11E15244B2", "C470754")


@pytest.mark.parametrize("side", SIDES)
def test_design_part_counts(side):
    """What design.py puts at the keys, and how many parts JLC fits. The next generated board, its BOM
    and its price follow these numbers: a 37th socket or LED here comes back at the encoder key."""
    parts = design(side)
    assert Counter(kind(p.ref) for p in parts if p.key) == KEYED_PARTS
    assert len(fitted(side)) == FITTED


@pytest.mark.parametrize("side", SIDES)
def test_committed_board_part_counts(side):
    """A rev B board fails here with 37 sockets, LEDs and capacitors and no encoder."""
    keyed = Counter(kind(ref) for ref, p in pcbdata.board(side).parts.items() if p.key)
    assert keyed == KEYED_PARTS
    footprints = netcmp.load_board(pcbdata.board_path(side))
    assert sum(not b.attrs & NOT_FITTED for b in footprints) == FITTED


def test_no_retired_part_is_back():
    per_board, _ = stock.bom()
    assert not set(per_board) & set(stock.RETIRED)


def test_both_halves_share_one_bom():
    lines = [sorted((p.ref, p.lcsc) for p in design(s) if p.in_bom) for s in SIDES]
    assert lines[0] == lines[1]


@pytest.mark.parametrize("side", SIDES)
def test_committed_board_orders_the_design_parts(side):
    """kikit takes bom.csv from the schematic but pos.csv, its rotation corrections and the gerbers from
    the board, and KiCad's parity ignores LCSC: the committed board must carry design.py's footprints,
    values, LCSC numbers and DNP flags, and no retired part. Fails until both halves are re-placed
    from the ELEC schematics (docs/deviations.md ELEC-5, ELEC-6)."""
    errs = netcmp.check_board(netcmp.load_board(ROOT / f"pcb/{side}/worxboard-{side}.kicad_pcb"), design(side))
    assert not errs, "\n".join(errs)


@pytest.mark.parametrize("side", SIDES)
def test_order_package_lists_exactly_the_fitted_parts(side):
    """pcb/production/<side>/ is what the fab gets: the JLC panel, bare-board/ and pcbway/. Every BOM and
    placement table in it must name the parts design.py fits, each once, and every BOM line the LCSC
    number of design.py. A package built before a design change keeps the old parts: a rev B package
    orders a socket, an LED and a capacitor at T3 and no encoder, under the same total of 201."""
    want = fitted(side)
    each_once = Counter(list(want))
    tables = sorted((ROOT / "pcb/production" / side).rglob("*.csv"))
    assert tables, f"no order package in pcb/production/{side} (just pcb-production {side})"
    for table in tables:
        lines, name = order_lines(table), table.relative_to(ROOT)
        listed = Counter(ref for ref, _ in lines)
        extra, missing = listed - each_once, each_once - listed
        assert not extra and not missing, \
            f"{name} lists {sorted(extra)}, which design.py does not fit, and lacks {sorted(missing)}"
        wrong = {ref: code for ref, code in lines if code is not None and code != want[ref]}
        assert not wrong, f"{name}: LCSC numbers differ from design.py: {wrong}"


def placement(row: dict[str, str]) -> tuple[float, float, float]:
    """x, y and rotation of a placement row, y up as the fab files have it: JLC's "Mid X" columns or
    PCBWay's "Mid X (mm)"."""
    cell = {column.removesuffix(" (mm)"): value for column, value in row.items()}
    return float(cell["Mid X"]), float(cell["Mid Y"]), float(cell["Rotation"])


@pytest.mark.parametrize("side", SIDES)
def test_order_package_places_the_encoder_of_its_half(side):
    """Both halves fit the same parts, so their BOMs are alike: of the tables, only the placements tell the
    two packages apart. Every placement table turns ENC135 as this half's board does (at JLC: 65 on the
    left, 295 on the right), and the bare-board tables put it where the board does. The other half's
    tables place it at the other end of the board and at the other angle; a table half a turn off sets
    the A-C-B row over the push-switch holes."""
    encoder = pcbdata.board(side).parts[ENCODER]
    for path, (shop, on_board) in PLACEMENTS.items():
        name = f"pcb/production/{side}/{path}"
        rows = [r for r in netcmp.read_csv(ROOT / name) if r["Designator"] == ENCODER]
        assert len(rows) == 1, f"{name}: {len(rows)} rows for {ENCODER}"
        x, y, rotation = placement(rows[0])
        offset, turn = ENCODER_PLACEMENT[shop]
        assert rotation % 360 == pytest.approx((encoder.angle + turn) % 360, abs=PLACEMENT_TOL), name
        if on_board:
            assert math.dist((x, -y), encoder.point(*offset)) < PLACEMENT_TOL, \
                f"{name}: {ENCODER} at {x}, {y}"


@pytest.mark.parametrize("side", SIDES)
def test_order_zip_holds_the_files_beside_it(side):
    """worxboard-<side>-jlc-order.zip is what the orderer hands to JLC: the panel files beside it, byte for
    byte. The tests above read the loose files; a zip left from an earlier build orders that build. The
    rev B zip lists SK135 and LED137."""
    package = ROOT / "pcb/production" / side
    order = package / f"worxboard-{side}-jlc-order.zip"
    assert order.exists(), f"pcb/production/{side} has no {order.name}"
    with zipfile.ZipFile(order) as z:
        held = {member: z.read(member) for member in z.namelist()}
    beside = {p.name: p.read_bytes() for p in package.iterdir() if p.is_file() and p != order}
    assert sorted(held) == sorted(beside), f"{order.name} holds {sorted(held)}, beside it: {sorted(beside)}"
    stale = sorted(member for member in held if held[member] != beside[member])
    assert not stale, f"{order.name}: {stale} differ from the files beside it"


def as_board(side: str) -> list[netcmp.BoardPart]:
    """The board design.py asks for, with one board-only stabiliser."""
    out = [netcmp.BoardPart(p.ref, p.footprint, p.value, p.lcsc, frozenset(
        ["smd"] + ["dnp"] * p.dnp + ["exclude_from_bom", "exclude_from_pos_files"] * (not p.in_bom)))
        for p in design(side)]
    return out + [netcmp.BoardPart("STAB_T5", "worxboard:Stab_MX_2u", "Stab_MX_2u", "",
                                   frozenset({"board_only", "exclude_from_bom", "exclude_from_pos_files"}))]


def test_board_check_catches_a_stale_board():
    assert netcmp.check_board(as_board("left"), design("left")) == []
    stale = [replace(b, lcsc="C2803348") if b.ref.startswith("SK") else
             replace(b, attrs=b.attrs | {"dnp"}) if b.ref == "J3" else b for b in as_board("left")]
    errs = netcmp.check_board(stale, design("left"))
    assert len(errs) == 2 and "SK101..SK137 (36 parts) LCSC 'C2803348'" in errs[1] and "retired" in errs[1]
    assert errs[0] == "J3 is dnp on the board, fitted in design.py"


def write_fab(path: Path, side: str, swap: dict[str, str] | None = None, extra_pos: str = "") -> Path:
    """bom.csv / pos.csv as kikit writes them (CRLF, quoted designator lists)."""
    swap, lines = swap or {}, {}
    for p in design(side):
        if p.in_bom and not p.dnp:
            lines.setdefault((p.value, p.footprint, swap.get(p.ref, p.lcsc)), []).append(p.ref)
    bom = ["Comment,Designator,Footprint,LCSC"] + [f'{v},"{",".join(r)}",{f},{c}' for (v, f, c), r in lines.items()]
    pos = ["Designator,Mid X,Mid Y,Layer,Rotation"] + [f"{r},0,0,T,0" for rs in lines.values() for r in rs]
    path.mkdir(parents=True, exist_ok=True)
    (path / "bom.csv").write_text("\r\n".join(bom) + "\r\n", newline="")
    (path / "pos.csv").write_text("\r\n".join(pos + [extra_pos] * bool(extra_pos)) + "\r\n", newline="")
    return path


def test_fab_check_on_kikit_outputs(tmp_path):
    assert netcmp.check_fab(write_fab(tmp_path / "ok", "right"), design("right")) == []
    errs = netcmp.check_fab(write_fab(tmp_path / "bad", "right", {"U2": "C113767"}, "JP1,0,0,T,0"), design("right"))
    assert errs == ["bom.csv line U2 carries retired C113767 (" + stock.RETIRED["C113767"] + ")",
                    "bom.csv gives U2 'C113767', design.py 'C97521'",
                    "pos.csv places JP1, which JLC must not fit"]


GOOD = {"stockCount": 5000, "lossNumber": 2, "componentLibraryType": "expand", "assemblyProcess": "SMT"}


@pytest.mark.parametrize("jl, lc, flags", [
    (GOOD, {"productCycle": "normal"}, []),
    ({**GOOD, "stockCount": 49}, {}, ["SHORT"]),                       # under the floor of 50
    ({**GOOD, "stockCount": 300}, {}, ["SHORT"]),                      # 2 x (36 x 5 + 2) = 364 needed
    ({**GOOD, "noBuyReason": "This product is no longer manufactured."}, {}, ["DISCONTINUED"]),
    (GOOD, {"productCycle": "stop_product"}, ["DISCONTINUED"]),
    ({}, {}, ["UNKNOWN-AT-JLC", "SHORT"]),
])
def test_assess_flags(jl, lc, flags):
    qty = 36 if jl.get("stockCount") == 300 else 1
    assert stock.assess("C41430893", qty, 5, jl, lc).flags == flags


def test_assess_need_counts_both_designs_and_attrition():
    r = stock.assess("C1525", 11, 5, {**GOOD, "lossNumber": 10, "componentLibraryType": "base"}, {})
    assert (r.need, r.library, r.process, r.flags) == (2 * (11 * 5 + 10), "basic", "SMT", [])


def test_assess_flags_a_retired_part():
    assert stock.assess("C2803348", 36, 5, {**GOOD, "stockCount": 10**6}, {}).flags == ["RETIRED"]
