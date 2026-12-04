# SPDX-License-Identifier: GPL-3.0-or-later
"""Both documented portrait orientations must pass the post-build display gate."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("fw_check", Path(__file__).parents[1] / "scripts/fw_check.py")
fw_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fw_check)


class DisplayCheckTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.build = Path(temp.name)
        (self.build / "zmk.map").write_text("worx_display_rotation_init\nflush_rotated\n")

    def config(self, *angles):
        (self.build / ".config").write_text("".join(
            f"CONFIG_WORXBOARD_DISPLAY_ROTATION_{angle}=y\n" for angle in angles))

    def test_both_supported_orientations_pass(self):
        for angle in (90, 270):
            with self.subTest(angle=angle):
                self.config(angle)
                self.assertEqual(fw_check.check_display("core", self.build), [])

    def test_missing_or_conflicting_orientation_fails(self):
        for angles in ((), (90, 270)):
            with self.subTest(angles=angles):
                self.config(*angles)
                self.assertTrue(fw_check.check_display("core", self.build))

    def test_rotation_must_still_be_linked(self):
        for angle in (90, 270):
            with self.subTest(angle=angle):
                self.config(angle)
                (self.build / "zmk.map").write_text("worx_display_rotation_init\n")
                errors = fw_check.check_display("core", self.build)
                self.assertEqual(len(errors), 1)
                self.assertIn("flush_rotated missing", errors[0])


# The RGB part of a generated zephyr.dts, in the format edtlib writes it (core rows, rev C: 36 LEDs)
GOOD_DTS = """/dts-v1/;

/ {
	chosen {
		zephyr,display = &nice_view;
		zmk,underglow = &led_strip;
	};
	vled: vled {
		compatible = "zmk,ext-power-generic";
		control-gpios = < &gpio0 0x17 0x0 >;
	};
	soc {
		pio0: pio@50200000 {
			compatible = "raspberrypi,pico-pio";
			status = "okay";
			pio0_ws2812: pio0_ws2812 {
				compatible = "worldsemi,ws2812-rpi_pico-pio";
				status = "okay";
				bit-waveform = < 0x3 >, < 0x3 >, < 0x4 >;
				led_strip: ws2812 {
					status = "okay";
					gpios = < &gpio0 0x16 0x0 >;
					chain-length = < 0x24 >;
					color-mapping = < 0x2 0x1 0x3 >;
					reset-delay = < 0x118 >;
					frequency = < 0xc3500 >;
				};
			};
		};
	};
};
"""
GOOD_CONFIG = "".join(f"{key}=y\n" for key in fw_check.RGB_KCONFIG) + "CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX=8\n"
GOOD_MAP = "".join(f" .text.{s}\n" for s in fw_check.RGB_SYMBOLS)


class RgbCheckTest(unittest.TestCase):
    """Core rows must carry the 36-LED strip on PIO0/GP22, ext-power on GP23 and the brightness cap."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.build = Path(temp.name)
        self.write(GOOD_CONFIG, GOOD_DTS, GOOD_MAP)

    def write(self, config, dts, link_map):
        (self.build / ".config").write_text(config)
        (self.build / "zephyr.dts").write_text(dts)
        (self.build / "zmk.map").write_text(link_map)

    def errors(self):
        return fw_check.check_rgb("core", self.build)

    def test_rev_c_build_passes(self):
        self.assertEqual(self.errors(), [])

    def test_brightness_cap(self):
        for line, ok in (("=8", True), ("=5", True), ("=9", False), ("=12", False), ("=100", False), (None, False)):
            with self.subTest(brt_max=line):
                config = GOOD_CONFIG.replace("CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX=8\n",
                                             f"CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX{line}\n" if line else "")
                self.write(config, GOOD_DTS, GOOD_MAP)
                self.assertEqual(self.errors() == [], ok, self.errors())

    def test_rgb_kconfig_is_required(self):
        for key in fw_check.RGB_KCONFIG:
            with self.subTest(key=key):
                self.write(GOOD_CONFIG.replace(f"{key}=y\n", ""), GOOD_DTS, GOOD_MAP)
                self.assertEqual(self.errors(), [f"core: {key} is not set"])

    def test_idle_off_is_rejected(self):
        self.write(GOOD_CONFIG + f"{fw_check.IDLE_OFF}=y\n", GOOD_DTS, GOOD_MAP)
        self.assertEqual(self.errors(), [f"core: {fw_check.IDLE_OFF} is set, the keyboard would boot dark "
                                         "after an idle spell"])

    def test_led_strip_is_required(self):
        broken = {
            "no chosen strip": GOOD_DTS.replace("\t\tzmk,underglow = &led_strip;\n", ""),
            "strip on pio1": GOOD_DTS.replace("pio0: pio@50200000", "pio1: pio@50300000"),
            "strip disabled": GOOD_DTS.replace('"worldsemi,ws2812-rpi_pico-pio";\n\t\t\t\tstatus = "okay"',
                                               '"worldsemi,ws2812-rpi_pico-pio";\n\t\t\t\tstatus = "disabled"'),
            "short chain": GOOD_DTS.replace("< 0x24 >", "< 0x23 >"),
            "rev B chain with the T3 LED": GOOD_DTS.replace("< 0x24 >", "< 0x25 >"),
            "wrong data pin": GOOD_DTS.replace("< &gpio0 0x16 0x0 >", "< &gpio0 0x18 0x0 >"),
            "RGB order": GOOD_DTS.replace("< 0x2 0x1 0x3 >", "< 0x1 0x2 0x3 >"),
        }
        for case, dts in broken.items():
            with self.subTest(case=case):
                self.write(GOOD_CONFIG, dts, GOOD_MAP)
                self.assertEqual(len(self.errors()), 1, self.errors())

    def test_waveform_stays_in_the_sk6812_window(self):
        # bit-waveform T0/T1/T2 at the strip frequency -> T0H, T1H, T0L, T1L in ns (PLANS.md PR-R1)
        cases = {
            "rev B 3/3/4 at 800 kHz (375/750/875/500)": ("< 0x3 >, < 0x3 >, < 0x4 >", "< 0xc3500 >", True),
            "T1H 625 ns, under 700": ("< 0x3 >, < 0x2 >, < 0x5 >", "< 0xc3500 >", False),
            "T0H 500 ns, over 400": ("< 0x4 >, < 0x2 >, < 0x4 >", "< 0xc3500 >", False),
            "3/3/4 at 1 MHz: T1H 600 ns": ("< 0x3 >, < 0x3 >, < 0x4 >", "< 0xf4240 >", False),
        }
        for case, (waveform, frequency, ok) in cases.items():
            with self.subTest(case=case):
                dts = (GOOD_DTS.replace("< 0x3 >, < 0x3 >, < 0x4 >", waveform)
                       .replace("< 0xc3500 >", frequency))
                self.write(GOOD_CONFIG, dts, GOOD_MAP)
                errors = self.errors()
                self.assertEqual(errors == [], ok, errors)
                if not ok:
                    self.assertEqual(len(errors), 1, errors)
                    self.assertIn("SK6812", errors[0])

    def test_waveform_must_be_readable(self):
        self.write(GOOD_CONFIG, GOOD_DTS.replace("\t\t\t\t\tfrequency = < 0xc3500 >;\n", ""), GOOD_MAP)
        self.assertEqual(self.errors(), ["core: underglow strip needs a 3-cell bit-waveform and a frequency "
                                         "to check its timing"])

    def test_ext_power_is_required(self):
        broken = {
            "missing": GOOD_DTS.replace('"zmk,ext-power-generic"', '"vnd,other"'),
            "wrong pin": GOOD_DTS.replace("< &gpio0 0x17 0x0 >", "< &gpio0 0x18 0x0 >"),
            "active low": GOOD_DTS.replace("< &gpio0 0x17 0x0 >", "< &gpio0 0x17 0x1 >"),
        }
        for case, dts in broken.items():
            with self.subTest(case=case):
                self.write(GOOD_CONFIG, dts, GOOD_MAP)
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("ext-power", errors[0])

    def test_rgb_must_be_linked(self):
        for symbol in fw_check.RGB_SYMBOLS:
            with self.subTest(symbol=symbol):
                self.write(GOOD_CONFIG, GOOD_DTS, GOOD_MAP.replace(f" .text.{symbol}\n", ""))
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"{symbol} missing", errors[0])


# The knob part of a generated zephyr.dts (core rows, rev C): a-gpios on GP25 = 0x19 and b-gpios on
# GP24 = 0x18, both with the pull-up flag 0x10, 60 steps and 30 triggers per turn
KNOB_DTS = """/dts-v1/;

/ {
	left_encoder: encoder_left {
		compatible = "alps,ec11";
		a-gpios = < &gpio0 0x19 0x10 >;
		b-gpios = < &gpio0 0x18 0x10 >;
		steps = < 0x3c >;
		status = "%(left)s";
	};
	right_encoder: encoder_right {
		compatible = "alps,ec11";
		a-gpios = < &gpio0 0x19 0x10 >;
		b-gpios = < &gpio0 0x18 0x10 >;
		steps = < 0x3c >;
		status = "%(right)s";
	};
	sensors: sensors {
		compatible = "zmk,keymap-sensors";
		sensors = < &left_encoder &right_encoder >;
		triggers-per-rotation = < 0x1e >;
	};
};
"""
LEFT_DTS = KNOB_DTS % {"left": "okay", "right": "disabled"}
RIGHT_DTS = KNOB_DTS % {"left": "disabled", "right": "okay"}
KNOB_CONFIG = "".join(f"{key}=y\n" for key in fw_check.ENCODER_KCONFIG)
KNOB_MAP = "".join(f" .text.{s}\n" for s in fw_check.ENCODER_SYMBOLS)
LEFT_PHASES = "a-gpios = < &gpio0 0x19 0x10 >;\n\t\tb-gpios = < &gpio0 0x18 0x10 >;"


class EncoderCheckTest(unittest.TestCase):
    """Each core row must enable its own knob on GP24/GP25 with pull-ups and an interrupt trigger."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.build = Path(temp.name)
        self.write(KNOB_CONFIG, LEFT_DTS, KNOB_MAP)

    def write(self, config, dts, link_map):
        (self.build / ".config").write_text(config)
        (self.build / "zephyr.dts").write_text(dts)
        (self.build / "zmk.map").write_text(link_map)

    def errors(self, name=fw_check.LEFT):
        return fw_check.check_encoder(name, self.build)

    def test_each_half_passes_with_its_own_knob(self):
        self.assertEqual(self.errors(fw_check.LEFT), [])
        self.write(KNOB_CONFIG, RIGHT_DTS, KNOB_MAP)
        self.assertEqual(self.errors(fw_check.RIGHT), [])

    def test_only_the_halfs_own_knob_may_be_enabled(self):
        wrong = {
            "the other half's knob": RIGHT_DTS,
            "none enabled": KNOB_DTS % {"left": "disabled", "right": "disabled"},
            "both enabled": KNOB_DTS % {"left": "okay", "right": "okay"},
        }
        for case, dts in wrong.items():
            with self.subTest(case=case):
                self.write(KNOB_CONFIG, dts, KNOB_MAP)
                self.assertEqual(self.errors(), [f"{fw_check.LEFT}: want &left_encoder as the only enabled "
                                                 "alps,ec11 node"])

    def test_encoder_kconfig_is_required(self):
        # without a trigger mode the build passes and the knob is dead (EC11_TRIGGER_NONE is the default)
        for key in fw_check.ENCODER_KCONFIG:
            with self.subTest(key=key):
                self.write(KNOB_CONFIG.replace(f"{key}=y\n", ""), LEFT_DTS, KNOB_MAP)
                self.assertEqual(self.errors(), [f"{fw_check.LEFT}: {key} is not set"])

    def test_knob_pins_are_checked(self):
        # case -> (the left node's phase lines, the properties the gate must name)
        broken = {
            "phases not crossed": ("a-gpios = < &gpio0 0x18 0x10 >;\n\t\tb-gpios = < &gpio0 0x19 0x10 >;",
                                   ["a-gpios", "b-gpios"]),
            "wrong pin": (LEFT_PHASES.replace("0x18", "0x15"), ["b-gpios"]),
            "no pull-up": (LEFT_PHASES.replace("0x19 0x10", "0x19 0x0"), ["a-gpios"]),
            "pull-down": (LEFT_PHASES.replace("0x18 0x10", "0x18 0x20"), ["b-gpios"]),
        }
        for case, (phases, props) in broken.items():
            with self.subTest(case=case):
                self.write(KNOB_CONFIG, LEFT_DTS.replace(LEFT_PHASES, phases, 1), KNOB_MAP)
                errors = self.errors()
                self.assertEqual(len(errors), len(props), errors)
                for prop, error in zip(props, errors):
                    self.assertIn(f"encoder {prop} is", error)

    def test_steps_match_the_part(self):
        # the EC11E15244B2 gives 15 pulses per turn, 60 edges; 80 is the common 20-pulse EC11
        for case, steps in (("20-pulse part", "\t\tsteps = < 0x50 >;\n"), ("missing", "")):
            with self.subTest(case=case):
                self.write(KNOB_CONFIG, LEFT_DTS.replace("\t\tsteps = < 0x3c >;\n", steps, 1), KNOB_MAP)
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("encoder steps is", errors[0])

    def test_both_halves_list_the_knobs_in_one_order(self):
        listed = "sensors = < &left_encoder &right_encoder >;"
        broken = {
            "right knob first": LEFT_DTS.replace(listed, "sensors = < &right_encoder &left_encoder >;"),
            "one knob listed": LEFT_DTS.replace(listed, "sensors = < &left_encoder >;"),
            "no sensors node": LEFT_DTS.replace('"zmk,keymap-sensors"', '"vnd,other"'),
        }
        for case, dts in broken.items():
            with self.subTest(case=case):
                self.assertNotEqual(dts, LEFT_DTS)
                self.write(KNOB_CONFIG, dts, KNOB_MAP)
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("zmk,keymap-sensors", errors[0])

    def test_one_trigger_per_detent(self):
        # the part has 30 detents per turn; 20 is ZMK's default when the property is missing
        detents = "\t\ttriggers-per-rotation = < 0x1e >;\n"
        for case, triggers in (("20 detents", "\t\ttriggers-per-rotation = < 0x14 >;\n"), ("missing", "")):
            with self.subTest(case=case):
                self.write(KNOB_CONFIG, LEFT_DTS.replace(detents, triggers), KNOB_MAP)
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("triggers-per-rotation is", errors[0])

    def test_encoder_must_be_linked(self):
        for symbol in fw_check.ENCODER_SYMBOLS:
            with self.subTest(symbol=symbol):
                self.write(KNOB_CONFIG, LEFT_DTS, KNOB_MAP.replace(f" .text.{symbol}\n", ""))
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"{symbol} missing", errors[0])
