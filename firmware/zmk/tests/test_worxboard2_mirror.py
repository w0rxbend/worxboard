# SPDX-License-Identifier: GPL-3.0-or-later
"""worxboard2 (RP2350A) keeps a hand copy of the worxboard board files, and fw_check.py gates only the
worxboard builds: the copy's knob config and LED chain length must stay the same text as worxboard's."""
import re
import unittest
from pathlib import Path

BOARDS = Path(__file__).parents[1] / "boards/worxbend"
# what must match -> (file in worxboard/, its copy in worxboard2/, pattern of the text to compare)
MIRRORED = {
    "encoder nodes and sensor list": ("worxboard.dtsi", "worxboard.dtsi",
                                      r"/\* Rotary encoders.*?\n    sensors: sensors \{.*?\n    \};"),
    "EC11 trigger mode": ("Kconfig.defconfig", "Kconfig.defconfig",
                          r"choice EC11_TRIGGER_MODE\n.*?endchoice"),
    "LED chain length": ("worxboard.dtsi", "worxboard.dtsi", r"chain-length = <\d+>;"),
    "left knob enabled": ("worxboard_left_rp2040_zmk.dts", "worxboard2_left_rp2350a_m33_zmk.dts",
                          r"&\w+_encoder \{.*?\};"),
    "right knob enabled": ("worxboard_right_rp2040_zmk.dts", "worxboard2_right_rp2350a_m33_zmk.dts",
                           r"&\w+_encoder \{.*?\};"),
}


def matches(path: Path, pattern: str) -> list[str]:
    return re.findall(pattern, path.read_text(), flags=re.S)


class Worxboard2MirrorTest(unittest.TestCase):
    def test_knob_and_led_chain_config_match_worxboard(self):
        for what, (original, copy, pattern) in MIRRORED.items():
            with self.subTest(what=what):
                want = matches(BOARDS / "worxboard" / original, pattern)
                self.assertTrue(want, f"no {what} in worxboard/{original}")
                self.assertEqual(matches(BOARDS / "worxboard2" / copy, pattern), want,
                                 f"worxboard2/{copy}: {what} differs from worxboard/{original}")
