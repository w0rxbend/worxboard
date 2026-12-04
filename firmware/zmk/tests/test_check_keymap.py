# SPDX-License-Identifier: GPL-3.0-or-later
"""The keymap gate must check the knob bindings and must not take them for key bindings."""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/check_keymap.py"
spec = importlib.util.spec_from_file_location("check_keymap", SCRIPT)
check_keymap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_keymap)

KEY_LINE = "bindings = <&kp A &lt SYMB B>;"
KNOB_LINE = "sensor-bindings = <&inc_dec_kp C_VOL_UP C_VOL_DN &inc_dec_kp PG_DN PG_UP>;"
KEYMAP = """
#define SYMB 1

/ {
    keymap {
        compatible = "zmk,keymap";

        base {
            display-name = "Base";
            bindings = <&kp A &lt SYMB B>;
            sensor-bindings = <&inc_dec_kp C_VOL_UP C_VOL_DN &inc_dec_kp PG_DN PG_UP>;
        };

        symb {
            display-name = "Sym";
            bindings = <&trans &trans>;
        };
    };
};
"""
KNOBS_FIRST = KEYMAP.replace(KNOB_LINE, "").replace(KEY_LINE, f"{KNOB_LINE}\n            {KEY_LINE}")


class KnobBindingsTest(unittest.TestCase):
    """Rev C: the base layer alone binds the knobs, left then right, clockwise then counter-clockwise."""

    def errors(self, keymap):
        return check_keymap.knob_errors(keymap, "base")

    def test_base_layer_knob_bindings_pass(self):
        for case, keymap in (("after the keys", KEYMAP), ("before the keys", KNOBS_FIRST)):
            with self.subTest(case=case):
                self.assertEqual(self.errors(keymap), [])

    def test_sensor_bindings_are_not_read_as_key_bindings(self):
        keys = {"base": ["&kp A", "&lt 1 B"], "symb": ["&trans", "&trans"]}
        for case, keymap in (("after the keys", KEYMAP), ("before the keys", KNOBS_FIRST)):
            with self.subTest(case=case):
                self.assertEqual(check_keymap.layers(keymap, "bindings"), keys)

    def test_wrong_knob_bindings_fail(self):
        wrong = {
            "no knob bindings": "",
            "right knob unbound": "sensor-bindings = <&inc_dec_kp C_VOL_UP C_VOL_DN>;",
            "knobs swapped": "sensor-bindings = <&inc_dec_kp PG_DN PG_UP &inc_dec_kp C_VOL_UP C_VOL_DN>;",
            "left reversed": "sensor-bindings = <&inc_dec_kp C_VOL_DN C_VOL_UP &inc_dec_kp PG_DN PG_UP>;",
            "right reversed": "sensor-bindings = <&inc_dec_kp C_VOL_UP C_VOL_DN &inc_dec_kp PG_UP PG_DN>;",
        }
        for case, line in wrong.items():
            with self.subTest(case=case):
                errors = self.errors(KEYMAP.replace(KNOB_LINE, line))
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("sensor-bindings", errors[0])

    def test_only_the_base_layer_binds_the_knobs(self):
        symb_with_knobs = f'display-name = "Sym";\n            {KNOB_LINE}'
        errors = self.errors(KEYMAP.replace('display-name = "Sym";', symb_with_knobs))
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("symb", errors[0])
