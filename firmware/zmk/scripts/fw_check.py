# SPDX-License-Identifier: GPL-3.0-or-later
"""Post-build checks on the core builds (design.md §14 WS1).

    python3 firmware/zmk/scripts/fw_check.py [build/fw]

Checks every core artifact present under the output directory (CI builds one row per job and
runs this in the two core jobs); at least one must be there:
- both core rows: one portrait orientation (90 or 270 degrees) is selected and the rotating
  flush (src/worx_display_rotation.c) is linked
- both core rows, per-key RGB (docs/firmware.md#rgb): the zmk,underglow strip is a 36-LED GRB
  ws2812 PIO strip on PIO0 at the RGB_DATA GPIO, a zmk,ext-power-generic node switches the RGB_EN
  GPIO (layout/pins.py), underglow drives ext-power and does not turn off when idle, BRT_MAX is
  at most BRT_CAP, the bit timing is inside the SK6812MINI-E datasheet window, and the strip,
  ext-power and rgb_ug behaviour (which the central relays) are linked
- both core rows, rotary encoders (rev C, docs/firmware.md#knobs): the half's own alps,ec11 node is
  the only one enabled, its a-gpios / b-gpios are the ENC_B / ENC_A GPIOs (layout/pins.py) with
  pull-ups, steps and triggers-per-rotation fit the part, both halves list the knobs in one order
  (left, right), the driver has an interrupt trigger, and the driver and the sensor code are linked
- right peripheral: its link map has no zmk_ble_ (or battery) symbols, the custom screen is in,
  its LVGL heap is at least CUSTOM_HEAP, and its FLASH use grew less than FLASH_BUDGET over the
  seed build (zmk @ 4dd95d78)
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

LEFT = "worxboard_left_central"
RIGHT = "worxboard_right_peripheral"
SEED_FLASH = 165400        # bytes, seed right build (scratchpad zmktest/right.log)
FLASH_BUDGET = 40 * 1024   # bytes of allowed growth
CUSTOM_HEAP = 8192         # bytes, CONFIG_LV_Z_MEM_POOL_SIZE with the custom screen (Kconfig.defconfig)
FORBIDDEN = re.compile(r"\bzmk_ble_\w*|\bzmk_battery_\w*")
ROTATION_SYMBOLS = ("worx_display_rotation_init", "flush_rotated")

# Per-key RGB (rev B). layout/pins.py is the GPIO contract; it is loaded on its own because the
# layout package imports shapely.
PINS_PY = Path(__file__).resolve().parents[3] / "layout/pins.py"
_spec = importlib.util.spec_from_file_location("worxboard_pins", PINS_PY)
pins = sys.modules[_spec.name] = importlib.util.module_from_spec(_spec)   # @dataclass looks it up
_spec.loader.exec_module(pins)
BRT_CAP = 8                # %, CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX in the board *_defconfig files
LED_COUNT = 36             # SK6812MINI-E per half: every key but the knob (layout/leds.py CHAIN)
GRB = [2, 1, 3]            # LED_COLOR_ID_GREEN, _RED, _BLUE
RGB_KCONFIG = ("CONFIG_ZMK_RGB_UNDERGLOW", "CONFIG_WS2812_STRIP_RPI_PICO_PIO", "CONFIG_ZMK_EXT_POWER",
               "CONFIG_ZMK_RGB_UNDERGLOW_EXT_POWER")
IDLE_OFF = "CONFIG_ZMK_RGB_UNDERGLOW_AUTO_OFF_IDLE"   # saves "off": the board would boot dark
# SK6812MINI-E data timing, ns (min, max; None = no limit): OPSCO SK6812MINI-E-012 rev B/1, LCSC
# C5149201, p. 7. A 625 ns T1H was once proposed from memory and is out of spec (PLANS.md PR-R1)
SK6812_NS = {"T0H": (250, 400), "T1H": (700, 1000), "T0L": (800, None), "T1L": (200, None)}
RGB_SYMBOLS = ("ws2812_led_strip_update_rgb", "ext_power_generic_init", "zmk_rgb_underglow_init",
               "behavior_rgb_underglow_driver_api")

# Rotary encoders (rev C): one Alps EC11E15244B2 per half at thumb key T3, 15 pulses and 30 detents
# per turn. A knob's index is its place in zmk,keymap-sensors: left, then right, on both halves
ENCODER = {LEFT: "left_encoder", RIGHT: "right_encoder"}
# The driver's own trigger mode is none: the build passes and the knob is dead
ENCODER_KCONFIG = ("CONFIG_ZMK_KEYMAP_SENSORS", "CONFIG_EC11", "CONFIG_EC11_TRIGGER_GLOBAL_THREAD")
PULL_UP = 0x10             # GPIO_ACTIVE_HIGH | GPIO_PULL_UP (zephyr/dt-bindings/gpio/gpio.h)
ENCODER_STEPS = 60         # edges per turn, 4 per pulse: the driver reports 360 / steps degrees per edge
ENCODER_DETENTS = 30       # triggers-per-rotation: one binding press per detent
ENCODER_SYMBOLS = ("ec11_trigger_set", "zmk_sensors_init")


def kconfig(bdir: Path) -> dict[str, str]:
    lines = (bdir / ".config").read_text().splitlines()
    return dict(line.split("=", 1) for line in lines if line.startswith("CONFIG_"))


def link_errors(what: str, symbols: tuple[str, ...], bdir: Path) -> list[str]:
    """Kconfig and the devicetree can be right and the code still left out: look in the link map."""
    link_map = (bdir / "zmk.map").read_text()
    missing = [s for s in symbols if not re.search(rf"\b{s}\b", link_map)]
    return [f"{what} not linked ({', '.join(missing)} missing)"] if missing else []


def check_display(name: str, bdir: Path) -> list[str]:
    errors = []
    cfg = kconfig(bdir)
    rotations = [angle for angle in (90, 270) if cfg.get(f"CONFIG_WORXBOARD_DISPLAY_ROTATION_{angle}") == "y"]
    if len(rotations) != 1:
        errors.append(f"{name}: select exactly one display rotation (90 or 270 degrees)")
    return errors + link_errors(f"{name}: display rotation", ROTATION_SYMBOLS, bdir)


def dt_nodes(dts: str) -> list[dict]:
    """The nodes of a generated zephyr.dts: name, labels, parent and raw property values."""
    nodes, stack = [], []
    for line in dts.splitlines():
        s = line.strip()
        if s.endswith("{"):
            *labels, name = s[:-1].split()
            node = {"name": name, "labels": [lb.rstrip(":") for lb in labels],
                    "parent": stack[-1] if stack else None, "props": {}}
            nodes.append(node)
            stack.append(node)
        elif s == "};" and stack:
            stack.pop()
        elif stack and s.endswith(";"):
            key, _, value = s[:-1].partition("=")
            stack[-1]["props"][key.strip()] = value.strip()
    return nodes


def cells(node: dict, prop: str) -> list:
    """`< &gpio0 0x16 0x0 >` -> ['&gpio0', 22, 0]; [] when the property is missing."""
    raw = node["props"].get(prop, "").replace("<", " ").replace(">", " ").replace(",", " ")
    return [tok if tok.startswith("&") else int(tok, 0) for tok in raw.split()]


def prop_errors(what: str, node: dict, want: dict[str, list]) -> list[str]:
    """One error per property of the node whose cells are not the wanted ones."""
    return [f"{what} {prop} is {cells(node, prop)}, want {value}"
            for prop, value in want.items() if cells(node, prop) != value]


def okay(node: dict | None, compatible: str) -> bool:
    return (node is not None and f'"{compatible}"' in node["props"].get("compatible", "")
            and node["props"].get("status", '"okay"') == '"okay"')


def bit_times_ns(pio: dict, strip: dict) -> dict[str, float]:
    """T0H/T1H/T0L/T1L of the ws2812-rpi_pico-pio driver: bit-waveform T0, T1, T2 share one bit period
    of 1 / frequency; a 0 is high for T0, a 1 for T0 + T1 (the binding's own definition)."""
    t0, t1, t2 = cells(pio, "bit-waveform")
    unit = 1e9 / cells(strip, "frequency")[0] / (t0 + t1 + t2)
    return {"T0H": t0 * unit, "T1H": (t0 + t1) * unit, "T0L": (t1 + t2) * unit, "T1L": t2 * unit}


def waveform_errors(name: str, pio: dict, strip: dict) -> list[str]:
    if len(cells(pio, "bit-waveform")) != 3 or len(cells(strip, "frequency")) != 1:
        return [f"{name}: underglow strip needs a 3-cell bit-waveform and a frequency to check its timing"]
    times = bit_times_ns(pio, strip)
    out = [f"{key} {times[key]:.0f} ns" for key, (lo, hi) in SK6812_NS.items()
           if times[key] < lo or (hi is not None and times[key] > hi)]
    if not out:
        return []
    return [f"{name}: underglow waveform outside the SK6812 datasheet window: {', '.join(out)}"]


def check_rgb(name: str, bdir: Path) -> list[str]:
    errors = []
    cfg = kconfig(bdir)
    errors += [f"{name}: {key} is not set" for key in RGB_KCONFIG if cfg.get(key) != "y"]
    if cfg.get(IDLE_OFF) == "y":
        errors.append(f"{name}: {IDLE_OFF} is set, the keyboard would boot dark after an idle spell")
    brt = cfg.get("CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX")
    if brt is None or int(brt) > BRT_CAP:
        errors.append(f"{name}: CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX is {brt or 'unset'}, cap {BRT_CAP} %")
    if cfg.get("CONFIG_USB_DEVICE_STACK") == "y" and (cfg.get("CONFIG_USB_MAX_POWER") != "250"
                                                      or cfg.get("CONFIG_USB_SELF_POWERED") == "y"):
        errors.append(f"{name}: the USB descriptor must declare 500 mA, bus powered (USB_MAX_POWER=250, "
                      f"USB_SELF_POWERED off), got {cfg.get('CONFIG_USB_MAX_POWER')} / {cfg.get('CONFIG_USB_SELF_POWERED')}")

    nodes = dt_nodes((bdir / "zephyr.dts").read_text())
    by_label = {lb: n for n in nodes for lb in n["labels"]}
    chosen = next((n for n in nodes if n["name"] == "chosen"), {"props": {}})
    strip = by_label.get(chosen["props"].get("zmk,underglow", "").lstrip("&"))
    if strip is None:
        errors.append(f"{name}: no zmk,underglow LED strip in the devicetree")
    else:
        pio = strip["parent"]
        if not (okay(pio, "worldsemi,ws2812-rpi_pico-pio") and "pio0" in pio["parent"]["labels"]):
            errors.append(f"{name}: the underglow strip is not a ws2812-rpi_pico-pio strip on &pio0")
        want = {"chain-length": [LED_COUNT], "gpios": ["&gpio0", pins.RGB_DATA, 0], "color-mapping": GRB}
        errors += prop_errors(f"{name}: underglow strip", strip, want)
        errors += waveform_errors(name, pio, strip)
    ext = [n for n in nodes if okay(n, "zmk,ext-power-generic")]
    if [cells(n, "control-gpios") for n in ext] != [["&gpio0", pins.RGB_EN, 0]]:
        errors.append(f"{name}: want one zmk,ext-power-generic node on GP{pins.RGB_EN}, active high")
    return errors + link_errors(f"{name}: RGB", RGB_SYMBOLS, bdir)


def knob_errors(name: str, nodes: list[dict]) -> list[str]:
    """The half's own knob is the only one enabled, on the crossed phase GPIOs with pull-ups."""
    knobs = [n for n in nodes if okay(n, "alps,ec11")]
    if [n["labels"] for n in knobs] != [[ENCODER[name]]]:
        return [f"{name}: want &{ENCODER[name]} as the only enabled alps,ec11 node"]
    # a-gpios is terminal B: ZMK counts "B leads A" as clockwise, the part turns clockwise with A leading
    want = {"a-gpios": ["&gpio0", pins.ENC_B, PULL_UP], "b-gpios": ["&gpio0", pins.ENC_A, PULL_UP],
            "steps": [ENCODER_STEPS]}
    return prop_errors(f"{name}: encoder", knobs[0], want)


def sensor_list_errors(name: str, nodes: list[dict]) -> list[str]:
    """Both halves list both knobs in one order: the central uses the peripheral's index as it comes."""
    sensor_lists = [n for n in nodes if okay(n, "zmk,keymap-sensors")]
    if len(sensor_lists) != 1:
        return [f"{name}: want one zmk,keymap-sensors node, found {len(sensor_lists)}"]
    want = {"sensors": [f"&{label}" for label in ENCODER.values()],
            "triggers-per-rotation": [ENCODER_DETENTS]}
    return prop_errors(f"{name}: zmk,keymap-sensors", sensor_lists[0], want)


def check_encoder(name: str, bdir: Path) -> list[str]:
    cfg = kconfig(bdir)
    errors = [f"{name}: {key} is not set" for key in ENCODER_KCONFIG if cfg.get(key) != "y"]
    nodes = dt_nodes((bdir / "zephyr.dts").read_text())
    errors += knob_errors(name, nodes) + sensor_list_errors(name, nodes)
    return errors + link_errors(f"{name}: encoder", ENCODER_SYMBOLS, bdir)


def check_right(out: Path, bdir: Path) -> list[str]:
    errors = []
    hits = sorted(set(FORBIDDEN.findall((bdir / "zmk.map").read_text())))
    if hits:
        errors.append(f"forbidden symbols in {RIGHT}: {', '.join(hits[:10])}")

    cfg = kconfig(bdir)
    if cfg.get("CONFIG_WORXBOARD_STATUS_SCREEN") != "y":
        errors.append(f"{RIGHT}: CONFIG_WORXBOARD_STATUS_SCREEN is not set")
    heap = int(cfg.get("CONFIG_LV_Z_MEM_POOL_SIZE", "0"))
    if heap < CUSTOM_HEAP:
        errors.append(f"{RIGHT}: CONFIG_LV_Z_MEM_POOL_SIZE {heap} < {CUSTOM_HEAP}")

    log = out / f"{RIGHT}.log"   # written by fw_build.py
    m = re.search(r"^\s*FLASH:\s+(\d+) B", log.read_text(), flags=re.M)
    used = int(m.group(1)) if m else None
    if used is None:
        errors.append(f"FLASH usage not found in {log}")
    else:
        grow = used - SEED_FLASH
        print(f"{RIGHT}: FLASH {used} B (seed {SEED_FLASH} B, {grow:+d} B, budget {FLASH_BUDGET} B)")
        if grow >= FLASH_BUDGET:
            errors.append(f"FLASH grew {grow} B, budget {FLASH_BUDGET} B")
    return errors


def main(argv: list[str]) -> int:
    out = Path(argv[0] if argv else "build/fw")
    present = [a for a in (LEFT, RIGHT) if (out / a / "zephyr" / ".config").exists()]
    errors = [] if present else [f"neither {LEFT} nor {RIGHT} is built under {out}"]

    for name in present:
        bdir = out / name / "zephyr"
        found = check_display(name, bdir) + check_rgb(name, bdir) + check_encoder(name, bdir)
        if name == RIGHT:
            found += check_right(out, bdir)
        if not found:
            what = f"portrait display, {LED_COUNT}-LED RGB strip with ext-power, SK6812 timing, BRT_MAX <= {BRT_CAP}"
            what += f", EC11 knob on GP{pins.ENC_A}/GP{pins.ENC_B}"
            what += ", no zmk_ble_/zmk_battery_ symbols" if name == RIGHT else ""
            print(f"{name}: {what}")
        errors += found

    for e in errors:
        print(e, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
