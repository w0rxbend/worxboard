# SPDX-License-Identifier: GPL-3.0-or-later
"""netcmp's rev C encoder gate turns down the netlists it exists for (docs/deviations.md REVC).

Stage A runs netcmp.check_encoder on each exported netlist, and the design passes it. A gate gone soft
passes that run as well: one that lets a second part onto a phase net, say. So here the gate also gets
build/<side>/<side>.net (`just pcb-sch <side>`) with one mistake in it, and must report it. The netlists
are build outputs: without them the module skips, like the other netlist tests.

checks.check_encoder, the board's gate (the encoder's pads and its diode on their layout points), needs
pcbnew and is not run here; test_encoder_board.py holds the committed boards to the same points.
"""
from __future__ import annotations

import copy
from functools import cache

import pytest

import pcbdata  # first: puts pcb/scripts on sys.path
import netcmp  # noqa: I001
from layout import pins

SIDES = ("left", "right")
ENCODER, PULL_UP_A, PULL_UP_B = "ENC135", "R17", "R18"     # REVC-7: R17 pulls ENC_A up, R18 ENC_B
QFN = {gpio: qfn for qfn, gpio in pcbdata.QFN_GPIO.items()}  # RP2040 pad number of each GPIO

pytestmark = pytest.mark.skipif(not all(pcbdata.netlist_path(s).exists() for s in SIDES),
                                reason="netlists not exported (just pcb-sch-all)")


@cache
def exported(side: str) -> netcmp.Netlist:
    return netcmp.load(pcbdata.netlist_path(side))


def move(netlist: netcmp.Netlist, ref: str, pin: str, net: str) -> None:
    """Put pin `pin` of part `ref` on another net."""
    name, old = netlist.comps[ref].pins[pin]
    netlist.nets[old].discard((ref, pin))
    netlist.nets.setdefault(net, set()).add((ref, pin))
    netlist.comps[ref].pins[pin] = (name, net)


def phases_swapped(netlist: netcmp.Netlist) -> None:
    """terminal A on ENC_B and B on ENC_A"""
    move(netlist, ENCODER, "A", "ENC_B")
    move(netlist, ENCODER, "B", "ENC_A")


def gpios_swapped(netlist: netcmp.Netlist) -> None:
    """GPIO24 on ENC_B and GPIO25 on ENC_A"""
    move(netlist, "U1", QFN[pins.ENC_A], "ENC_B")
    move(netlist, "U1", QFN[pins.ENC_B], "ENC_A")


def pull_up_missing(netlist: netcmp.Netlist) -> None:
    """R17 off ENC_A"""
    move(netlist, PULL_UP_A, "1", "unconnected-(R17-Pad1)")


def pull_up_1k(netlist: netcmp.Netlist) -> None:
    """R18 of 1k"""
    netlist.comps[PULL_UP_B].value = "1k"


def pull_up_to_gnd(netlist: netcmp.Netlist) -> None:
    """R17 from ENC_A to GND"""
    move(netlist, PULL_UP_A, "2", "GND")


def second_part_on_a_phase(netlist: netcmp.Netlist) -> None:
    """test pad TP8 on ENC_A as well"""
    move(netlist, "TP8", "1", "ENC_A")


def common_floating(netlist: netcmp.Netlist) -> None:
    """terminal C on no net"""
    move(netlist, ENCODER, "C", "unconnected-(ENC135-C)")


def lugs_floating(netlist: netcmp.Netlist) -> None:
    """the lugs on no net"""
    move(netlist, ENCODER, "MP", "unconnected-(ENC135-MP)")


def at_another_key(netlist: netcmp.Netlist) -> None:
    """the encoder's Key field on T2"""
    netlist.comps[ENCODER].fields["Key"] = "T2"


def no_encoder(netlist: netcmp.Netlist) -> None:
    """the encoder drawn with KiCad's symbol without lugs"""
    netlist.comps[ENCODER].lib_id = "Device:RotaryEncoder_Switch"


MISTAKES = (phases_swapped, gpios_swapped, pull_up_missing, pull_up_1k, pull_up_to_gnd,
            second_part_on_a_phase, common_floating, lugs_floating, at_another_key, no_encoder)


@pytest.mark.parametrize("side", SIDES)
def test_encoder_gate_passes_the_exported_netlist(side):
    assert netcmp.check_encoder(exported(side), side) == []


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("mistake", MISTAKES, ids=lambda mistake: mistake.__name__)
def test_encoder_gate_reports(side, mistake):
    netlist = copy.deepcopy(exported(side))
    mistake(netlist)
    assert netcmp.check_encoder(netlist, side), \
        f"{side}: check_encoder passes a netlist with {mistake.__doc__}"
