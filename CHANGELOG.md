# Changelog

This project uses [Semantic Versioning](https://semver.org/). Hardware releases are tagged with the
board revision, `v<version>-rev<X>` (rev C, `v0.4.0-revC`, is the last released design), and
publish gerbers, BOM/CPL, UF2 firmware and case files.

## [Unreleased]

### Added

- [docs/electrical.md](docs/electrical.md#power-and-voltage-review-rev-c-2026-12-07): a power and
  voltage review of rev C. It finds no blocker, lists the margins with their findings (the cable-fed
  half's LED voltage, the left VBUS neck, the current before enumeration, TRRS hot-plug, the left
  flash GND path), and names the bring-up steps that measure them.

## [0.4.0-revC] - 2026-12-04

Rev C, at the owner's request (December 2026): a rotary encoder with push switch at thumb key T3 of
both halves, in place of the End and PgDn switches
([deviations REVC-1 to REVC-12](docs/deviations.md#revc-rev-c-a-rotary-encoder-with-push-switch-at-thumb-key-t3-layout-pcb-firmware-case-docs)).
On 2026-12-04 the owner confirmed its defaults, the part, the pins, the pose, the pull-ups and the
knob functions ([PLANS.md](PLANS.md#owner-decisions), D-5 to D-19), and accepted the places where
the routed boards depart from the spec (REVC-12). Its gates passed locally on 2026-12-04, and CI is
green on its commit `3b7e127` ([verification.md](docs/verification.md#rev-c-results)). It is not
built: [docs/bringup.md](docs/bringup.md) is the procedure for the first boards, and the stock of
the BOM lines must still be checked on the order day. To buy the assembled boards at PCBWay, take
the release's `worxboard-v0.4.0-revC-pcbway-pcba.zip` ([ordering-pcbway.md](docs/ordering-pcbway.md)).

### Added

- **Rotary encoders** (REVC-1, REVC-2): an Alps Alpine EC11E15244B2 with push switch (LCSC C470754;
  second source EC11E15244G1, C370970) stands on the PCB top side at thumb key T3 of each half.
  JLCPCB fits it as `ENC135`; the builder adds a knob. A press is still the T3 key (`END` on the
  left, `PGDN` on the right). The keyboard has 74 key positions, 72 switches and 2 encoders.
- Firmware (REVC-10, [firmware.md](docs/firmware.md#knobs)): the left knob turns the volume up and
  down, the right knob pages down and up, on every layer. Both boards define the two `alps,ec11`
  nodes (60 steps, 30 triggers per turn, one action per detent) and default the EC11 interrupt
  trigger. `just fw-check` fails a build whose knob has no trigger, the wrong pins or step counts,
  or the other half's node; `just fw-keymap-check` checks the two knob bindings.
- `layout/encoder.py`: the footprint pose and the part envelope of the encoder, for the PCB
  placement, the case model and the tests. `Key.encoder` marks the encoder key, and `layout.json`
  carries `"encoder": true` for it.
- PCB library: `worxboard:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm`, a generated copy of
  KiCad's stock footprint with 1.1 mm signal drills, 3.0 × 1.5 mm lug slots, a cross-shaped
  courtyard and no 3D model (REVC-4).
- Two 10 kΩ pull-ups, R17 and R18, on the encoder phases (REVC-7).
- Gates: `netcmp.py` and `checks.py` check the encoder's nets, pull-ups and pose and the T3 diode
  (12 and 16 checks per half; rev B 11 and 15); `jlc_check.py` fails on a plated slot shorter than
  twice its width; `encoder_check()` in `just model` and the fit check hold the case clear of the
  encoder envelope.
- Tests: `tests/integration/test_encoder_board.py` (the encoder's nets, pull-ups, pose, hole
  pattern and diode on the boards); knob tests in `test_pins.py` (the crossed phases, each
  half's own knob, the step counts, the turn direction from the board to the firmware); the LED
  chain against the layout in `test_datasheet_pins.py`; the part counts of the design, the boards
  and the order packages in `test_stock.py`; the encoder pose in `layout/tests/test_encoder.py` and
  `case/tests/test_encoder.py`; the keymap gate in `firmware/zmk/tests/test_check_keymap.py`.
  333 tests and 67 subtests pass (242 integration, 52 layout, 14 case, 25 firmware), the
  review's included.
- Gates from the review of the change set (T-26, REVC-12): `encoder_check()` holds the published
  knob limits (`KNOB_LIMIT`, Ø18.0 and a bottom 13.5 mm above the PCB top); the PCB generators stop
  with a named message on inconsistent input (an encoder footprint and a `layout.json` flag that
  disagree, a missing or second switch part or diode at a key, a keyed part with no placement rule,
  more than one encoder per half), and the zone gate exempts only the encoder footprint;
  `cpl_check.py` prints an `INFO` line for the five encoder pins that have no lead shape in JLC's
  record; `site/gen_docs.py` also stops when a board has a part that `design.py` dropped.
- Tests from the review (39): `tests/integration/test_netcmp_encoder.py` (10 wrong netlists per
  half for the encoder gate of `netcmp.py`); each order package placed for its own half and each
  order zip equal to the files beside it (`test_stock.py`); the lug slot orientation and a
  constants self-check (`test_encoder_board.py`, now 25 tests); the firmware's chain length against
  the layout's and the board's LED count (`test_pins.py`); the `worxboard2` knob and LED chain
  settings against `worxboard`'s (`firmware/zmk/tests/test_worxboard2_mirror.py`).
- Placement proof `docs/images/cpl-enc135-rotary-encoder.svg`: JLC's footprint of C470754 over the
  encoder pads, 2 placed, 2 pass.
- Docs: the rev C section of `docs/deviations.md`; the knob steps of `docs/bringup.md`; the knob
  limits in `docs/shopping-list.md`; the rev C decisions, tasks and findings PR-20 to PR-22 in
  `PLANS.md`.
- **Microsite redesign** (owner's request, 2026-12-04): a studio render as the hero, a row of five
  close-ups, a finish picker with a render of each of the six finishes, tiles of figures and
  materials, the pair on a desk, and the open-source section over machined chips. Every keyboard in
  these pictures is rendered from the design files: `site/studio/render.py` (`just site-renders`)
  drives the page's own three.js model in headless Chromium with soft boxes, soft shadows and depth
  of field, and composites it over a backdrop. Only the backdrops, the desk, two aluminium textures, a
  study of coloured light and the chips were generated with xAI's Grok Imagine (`just site-imagine`, prompts in `site/studio/grok/prompts.json`).
  The pictures are AVIF with a WebP fallback, 2.3 MB in all, and `renders/og.jpg` is the new link
  preview. `tests/integration/test_site_pictures.py` checks that every picture the page names is
  committed and every committed one is used. New dependency group `renders` (NumPy, Pillow,
  Playwright), for the renders only. CI is green on `7b11ca7`.
- **A PCBWay PCBA zip in every release**: `worxboard-<version>-pcbway-pcba.zip` holds what a PCBWay
  turnkey order of both halves uploads, from the committed `pcb/production/<side>/` (the panel and
  bare-board Gerbers, `pcbway/bom.csv`, both centroid files and the side README), without the JLC
  BOM and CPL, and `GUIDE.md`: [docs/ordering-pcbway.md](docs/ordering-pcbway.md) with its links
  pointing into the zip and to the tagged repository. `tests/integration/release.py` builds it, and
  `test_release.py` fails if a file is missing, a JLC file is in it, or a file link of the guide or
  of a side README leads outside it.

### Changed

- Microsite: the hero leaves the scroll tour, which now opens under the close-ups and renders only
  while it is on screen. The page moves to black film and silver paper with grey secondary text; the
  footer moves onto paper and says which images were generated. The case finishes move from
  `model.js` to `data.js`, so the finish picker and the 3D model share one list, and a pick in the
  picker also colours the model. The open-source section has its own class: its `.open` rule also
  matched the status list `ul.open`.
- **Thumb key T3 has no hot-swap socket and no LED** (REVC-1). A half carries 36 sockets
  (`SK135` is gone), 37 diodes and 36 LEDs with their capacitors; the fitted parts stay 201 per
  half. The LED chain is LED101–LED136: T2 / T0 / T1 are now LED134 / LED135 / LED136, and the
  firmware's `chain-length` is 36. Full white at the 8 % cap is about 104 mA per half (rev B: 107 mA).
- **GP24 and GP25 are `ENC_A` and `ENC_B`** (REVC-8). The spare test pads TP6 and TP7 are gone; the
  encoder's own pins are the probe points. Do not flash an image built for the Raspberry Pi Pico
  board: it drives GP25.
- **The T3 diode D135 sits on the key centre**, under the encoder, 4.0 mm from the encoder's lug
  pads (REVC-6). Every other diode stays 8.5 mm below its switch centre.
- **Plate spacer** (REVC-9): the opening at T3 is 16.0 × 15.0 mm. A spacer printed for rev B does
  not fit a rev C board. The machined case parts and the plates do not change, so the case revision
  stays A5.
- **Both boards are re-routed** (REVC-12), with the rev B seeds: 3798 track segments and 599 vias on
  the left, 3614 and 542 on the right; DRC 0 / 0 / 0, and a local rebuild from scratch writes the
  same bytes. A half now fits 56 parts on the top and 145 on the bottom (rev B 53 / 148), and has
  16 plated holes (rev B 9), 6 slots (4) and 36 LED cut-outs (37). R17 / R18 sit 6.6–6.8 mm pad to
  pad from U1 pins 36 and 37.
- **Order packages** (REVC-12): the JLC BOM has 28 lines and 27 LCSC numbers, with the `ENC135`
  row (C470754); the CPL places it at 65° on the left and 295° on the right; 201 placements per
  half, 145 on the bottom; the panel has 16 tabs. The PCBWay BOM has 27 lines (199 SMD, 2 THT:
  ENC135 and J3), and its rule for `ENC135` is "no substitute: ask first". The JLC and PCBWay
  remarks carry the Alps soldering limits for `ENC135`, no washing, and packing with partitions
  (`package.py`, `pcbway.py`). The panel text says rev C.
- **Order READMEs** (review fixes): the JLC PCBA table has the row "Board cleaning | **No**", and
  the PCBWay assembly table "Board cleaning | **No**, if the form asks". The JLC README says that
  `cpl_check.py` checks the five pins of `ENC135` by position only.
- `jlc_footprints.py` sends the generic browser User-Agent of `mpn.py`, without the project name.
- The microsite viewer reads the encoder envelope (`layout/encoder.py`) and the knob size (the case
  model's `KNOB`) from `manifest.json`, with no hand copy in `model.js`. A site built without the
  case module draws the encoders without knobs.
- `docs/pinout.md` "Part positions" has a Side column. The line that called all of those parts
  top-side parts is gone: 72 of the rows are on the bottom.
- The PCB renders and the placement drawings of the sockets, LEDs and 0402 parts are redrawn from
  the rev C boards. The two viewer images show rev C, with a knob at thumb key T3.
- `layout.svg` shows a knob at T3 and says rev C. The microsite's viewer draws the encoder and a
  stand-in knob there.
- [docs/ordering-pcbway.md](docs/ordering-pcbway.md) starts from the release's PCBWay zip ("Get the
  files"), and the release notes send PCBWay buyers to it.
- The README, STATUS, PLANS, the deviations, the ordering and build guides and `firmware.md` record
  the owner's confirmation of the rev C defaults (T-30) and name `v0.4.0-revC` as the release to
  order and flash rev C from.

### Fixed

- Docs: the README's footer, the gate summary of `docs/bom.md` and the rev C note of the build
  guide no longer say that no CI has run on rev C; they say it passed in CI on `3b7e127`.
- Microsite on phones: the page no longer scrolls sideways. The board cross-section of the layers
  section widened its grid column to the drawing's 460 px minimum, so on every phone up to 412 px
  wide the whole page could pan; the drawing now scrolls in its own box. On a 320 px phone the four
  light effects of the scroll tour sit in a 2 × 2 grid instead of a row wider than the screen.
- Microsite: a focused colour swatch shows a focus ring. The transparent outline that rings the
  selected swatch had hidden it.

### Known issues

- No rev C board is built. The knob direction, one action per detent, the click and the right knob over the split link are checked in bring-up first
  ([bringup.md](docs/bringup.md), [firmware.md](docs/firmware.md#known-issues)).
- The fab, JLCPCB or PCBWay, must confirm at file confirmation how it solders the encoder (iron or
  wave), that it can handle and pack a part 24.5 mm high, and that it does not wash the boards
  (REVC-11).
- The encoder contacts carry less than the Alps minimum currents (REVC-7).
- The encoder has no 3D model: the PCB renders and the board STEP show bare pads at T3 (REVC-4).
- The routed boards depart from the spec in three places, and one ground path is longer than in
  rev B; the owner accepted all four on 2026-12-04 (REVC-12): R17 / R18 are 6.6–6.8 mm from U1's
  pins, not beside them; vias and phase tracks under the encoder body rely on the solder mask and
  tented vias; the left `ENC_A` crosses `ROW4` on In2 for 3.2 mm (about 17 mV, estimated). The
  longer path is the left board's flash GND path: C5 to U2 pin 4 is 24.4 mm of GND copper (rev B
  15.1 mm, gate 30 mm). The review found it. Its fix, for a later revision, re-routes both halves
  (PLANS.md PR-22).

## [0.3.0-revB] - 2026-11-28

The production-readiness review of rev B ([PLANS.md](PLANS.md), findings PR-01 to PR-19) and the
fixes it led to. The crystal swap (REVB-10) re-routes both boards, so this release's gerbers differ
from `v0.2.0-revB`'s. No rev B board was ever ordered, so the revision letter stays B. It is designed,
not built: [docs/bringup.md](docs/bringup.md) is the procedure for the first boards. The stock of
the BOM lines must still be checked on the order day.

### Added

- Microsite: a "Four layers of copper" section on the product page. It shows the left board's copper
  as a stack pulled apart or one layer at a time, with the track figures of each layer read from the
  committed board, and a cut through the board that explains the move from two layers to four.
  `just pcb-layers <side>` plots the layer drawings with KiCad into `build/<side>/layers/`; the
  `pages` workflow runs it before `just site`, and the section says so when the drawings are missing.
- `GOALS.md`, `PLANS.md` and `STATUS.md`: the production-readiness goals, the rev B review findings
  (PR-01 to PR-19) and the task plan.
- `tests/integration/test_datasheet_pins.py`: U3, U4, U5, U6, U7 and every LED on both committed
  boards against the pin tables of their datasheets, plus the LED data direction (PR-15). netcmp
  checks pins by symbol name; this catches a symbol that numbers its pins wrongly.
- `just fw-check` fails a core build whose LED bit timing leaves the SK6812MINI-E datasheet window
  (T0H 250–400 ns, T1H 700–1000 ns, T0L ≥ 800 ns, T1L ≥ 200 ns). The current 375/750/875/500 ns
  passes; the 625 ns T1H a review proposed would not (PLANS.md PR-R1).
- `docs/bringup.md`: the first-article procedure for the rev B boards. It covers inspection, first
  power with 20 cold boot-ROM starts, the matrix and split, the LED chain, VLED and the current at
  the cap, the displays and long runs, and the fit. Each step has a pass value and a results table,
  and every open item of verification.md maps to a step.
- `docs/firmware.md` Known issues: the LEDs draw an estimated 105–135 mA before USB enumeration and
  stay lit in USB suspend (PLANS.md PR-11).

### Changed

- **Crystal** (REVB-10): Y1 is the Abracon ABM8-272-T3 (C20625731; CL 10 pF, ESR 50 Ω), the crystal of
  the RP2040 hardware design guide and the Pico, with 15 pF load caps C6/C7 (C1548). It was the YXC
  C49304726 (CL 18 pF, ESR 80 Ω) with 27 pF caps, which gave the boot ROM's fixed start-up wait little
  margin. Both boards are regenerated from scratch and re-routed; every gate passes.
- JLC order remark (`package.py`, both packages regenerated): asks the engineer to confirm the
  reverse-mount LED joint (about 57 % of each lead on its pad) and to route the LED cutouts with a
  cutter of 1.0 mm or less (PLANS.md PR-02, PR-18; owner decision D-1).

### Fixed

- `checks.py` `GndRaster` crashed on a GND track on In2 (`KeyError: 6`), which the maze router may
  lay across the VLED plane. The raster now leaves In2 out.
- Docs: rev A values left after rev B (PLANS.md PR-03). F1 is the 500 mA C70076 and R11/R12 are
  470 Ω in the README, build guide, BOM notes and pin notes. The BOM's G3 row and the verification
  summary and stock table are labelled as rev A's, and rev B's stock check is marked open. The README
  shows the rev B placement proofs (LEDs, 0603 capacitors, U6, U7). `electrical.md` notes the
  phantom power through the UART in split-power mode with one half unpowered (PR-12).

## [0.2.0-revB] - 2026-11-12

Rev B is the order revision after the rev A pre-order review of 2026-11-04
([deviations REVB-1 to REVB-9](docs/deviations.md#revb-rev-b-per-key-rgb-display-setback-and-review-fixes-layout-pcb-firmware-case-docs)). It is designed, not built; its gate results are
recorded in `docs/verification.md` from the final routed boards, which passed locally and in CI.
The stock of the BOM lines must still be checked on the order day. This section also carries rev
A's entries, because the pre-release `v0.1.0-revA` did not cut one: entries not marked rev B are
rev A's.

### Added

- **Microsite redesign.** The site is now a product page and a build guide. The product page tours
  the keyboard in 3D as you scroll (case, lights, display, exploded stack, tent legs), states that
  the project is free and open source, and keeps the free viewer, the specs, the status and the
  gallery. The viewer draws rounded keycaps, lit LEDs with the four ZMK effects and a keycap set per
  case finish. The build guide is one page per step, rendered by `site/build_site.py` from the
  Markdown in `docs/` and `case/production/` (new dependency group `site`: markdown-it-py).
- **`docs/soldering-at-home.md`**: what it takes to solder the boards yourself instead of ordering
  them assembled. The path is untested.
- **Rev B, per-key RGB** ([REVB-1](docs/deviations.md#revb-1-per-key-rgb-an-sk6812mini-e-under-every-switch-vled-switched-data-buffered-3-6-7-8-11)):
  - an SK6812MINI-E (C5149201) under every switch, 37 per half, reverse-mounted on the bottom in a
    3.4 × 3.0 mm cutout, its lens in the switch's south-facing LED window, each with its own 100 nF
    (C101–C137); one serpentine chain per half (`layout/leds.py`, `layout.json` `leds`);
  - U6 SY6280AAC (C55136) switches VSYS to VLED, enabled by GP23 with a 10k pull-down and a 0.45 A
    limit; U7 SN74LV1T34DBVR (C100024) buffers GP22 to the VLED level, with R16 470 Ω into LED101;
  - the footprint `worxboard:LED_SK6812MINI-E_ReverseMount` (KiCad's, pads 0.1 mm out) and a
    `.kicad_dru` that lets copper come within 0.3 mm of the LED cutouts;
  - checks: `netcmp.py` "per-key RGB chain" (the chain order, U6/U7 wiring, VLED's members),
    `checks.py` "per-key RGB" (each LED at its window with its cutout, turned along the chain, its
    cap near VDD), layout tests, and `cpl_check.py` gating the reverse-mount LED at 55 % of each
    terminal on its pad;
  - firmware: the chain as ZMK underglow on PIO0 / GP22 with ext-power on GP23, the RGB controls on
    the layer-1 thumbs, brightness capped at 8 % for the one-cable case (`just fw-check` fails a
    higher cap), auto-off after 30 s idle, and RGB settings kept on both halves
    ([firmware.md](docs/firmware.md#rgb)).
- **PCBWay order package** ([REVB-4](docs/deviations.md#revb-4-a-pcbway-order-package-beside-the-jlc-one-pcbscriptspcbwaypy-mpnpy-mpnjson)): stage P step P6 (`pcb/scripts/pcbway.py`) writes
  `pcb/production/<side>/pcbway/` (BOM with manufacturer part numbers, KiCad-native centroids for the
  panel and the bare board, README with the form values and a remark), byte-checked in CI.
  `pcbway.py` fails unless re-applying JLC's corrections to its centroids gives the JLC CPL.
  `mpn.json` and `mpn.py` (`just pcb-mpn`, `pcb-mpn-check`), `just pcb-pcbway`, and the guide
  `docs/ordering-pcbway.md`.
- `layout/`, the single source of truth for both halves:
  - 37 keys per half from the original ErgoDox PCB, with the 25° thumb cluster
  - the nice!view display in the old C6R0 slot
  - USB-C and TRRS anchors, the mounting holes (#7 moved), the PCB outline and the top-side zones
  - the frozen RP2040 GPIO map (`pins.py`)
- `python -m layout.export` writes `layout/build/layout.json`, `docs/images/layout.svg` and
  `build/kle.json`. `just layout-check` runs the WS0 acceptance tests and the no-diff check.
- Root `justfile` that imports each stream's `*.just`. `pyproject.toml` and `uv.lock`
  (Python 3.12; groups `layout`, `case`, `dev`).
- `tools/kicad_env.sh` and `tools/images.lock`.
- CI: `.github/workflows/layout.yml`.
- `LICENSE-HARDWARE` (CERN-OHL-S-2.0), `THIRD_PARTY.md` and `docs/deviations.md`.
- Firmware: a ZMK module for the on-board RP2040 halves (`zephyr/module.yml`, `firmware/zmk/`) with
  wired split over TRRS, the right half's reversed `col-gpios` and `col-offset`, a 74-key 3-layer
  keymap, the physical layout generated from `layout.json`, the nice!view on PIO1 SPI and a custom
  right-half screen. `build.yaml` builds six UF2s: left central, right peripheral, two
  `_EXPERIMENTAL` role swaps and two `_EXPERIMENTAL` RP2350A (`worxboard2`) rows. `just fw`, CI
  `firmware.yml`.
- PCB: both halves generated headless in KiCad 10 (`pcb/`): vendored MX hot-swap and 2u stabiliser
  footprints, schematics with netlist checks against `design.py`, seeded placement, locked critical routes and
  the repo's own router, DRC with schematic parity at 0 violations / 0 unconnected, and JLCPCB gerbers,
  BOM, CPL, STEP, Edge DXF and renders. `just pcb-all`, CI `pcb.yml` (it also rebuilds both boards
  from scratch and requires them to equal the committed ones).
- Case and plates: a build123d port of the ErgoDox CNC case (`case/`) with the display pocket and
  window, USB-C on both halves, the TRRS side notch, the tent legs, the fit check against the PCB
  STEPs and the plate DXFs (`plates/`). `just model`, `just fitcheck`, CI `case.yml`.
- Docs and microsite: build guide, generated BOM, pinout and matrix, electrical, ordering, case,
  legs and firmware pages (`docs/`), and a three.js viewer (`site/`). `pages.yml` deploys by hand.
- Integration (`tests/integration/`): every switch is traced from its PCB socket and diode through
  the RP2040 GPIOs to its firmware matrix position and keymap slot, plus the TRRS TX/RX crossover,
  the display header and the RP2350A pinout, against the committed boards, the WS2 netlists and the
  built `zephyr.dts` files. Gates G1 and G2 are checked against the part drawings.
- `tests/integration/release.py` packs the `just all` outputs into `dist/`; `stock.py` checks every
  LCSC line against JLCPCB stock for an order (gate G3).
- `.github/workflows/release.yml`: on a `v*` tag, builds the firmware, both PCBs and the case,
  runs the integration tests and publishes a GitHub pre-release with the per-half PCB zips
  (gerbers, BOM, CPL, STEP), the six UF2s, the case STEP/STL zips and `SHA256SUMS.txt`.
- `docs/verification.md`: integration results, the clean-clone `just all` run and gates G1–G3.
- **Turnkey JLCPCB order package** per half in `pcb/production/<side>/` (deviations PKG-1 to PKG-4):
  - a KiKit customer panel: rails, a milled slot, 14 mouse-bite tabs, fiducials and tooling holes;
  - Gerbers, BOM and CPL in JLC's own formats, a README, an order zip, and a `bare-board/` fallback;
  - `just pcb-production`, `pcb-production-check` and `pcb-stock`, and the CI `production` job,
    which requires a byte-identical rebuild.
- `pcb/scripts/cpl_check.py` and `jlc_footprints.py`: every CPL placement is proven against JLC's
  own footprint of the part, 119 of 119 per half. `docs/images/cpl-*.svg` are the overlays (CI
  `cpl-images` job).
- `netcmp.py --board` in stages C and D: the board must carry the `design.py` parts, LCSC numbers and
  flags, no retired part, and J3 with its pin 1 under the nice!view's pin 1 (ELEC-6, ELEC-8).
- **Case order package** in `case/production/` (now case revision A5, see Changed): JLCCNC STEP + PDF
  per part with the order notes, JLC3DP STLs, `hardware.csv`. `just corners` checks every internal corner against
  JLCCNC's radius-for-depth rule, and `just production-check` holds the package to the model, both
  in CI (CASE-1 to CASE-9).
- Firmware: both displays are laid out portrait and turned in the LVGL flush
  (`worx_display_rotation.c`, Kconfig `WORXBOARD_DISPLAY_ROTATION`), with the `just fw-rotate-check`
  host test (WS1-7).
- Docs: the step-by-step turnkey guide `docs/ordering-jlcpcb.md`, with a cost estimate dated
  2026-11-04; `docs/shopping-list.md`; the README "Order it" section.

### Changed

- **Rev B is a four-layer board** (REVB-8): F.Cu signal, In1 solid GND plane, In2 VLED plane, B.Cu
  signal, 1.6 mm. Every LED cell is locked, scripted copper (GND and VLED vias, the data lane to the
  next LED). **Freerouting is removed**: `pcb/scripts/route.py` (the former `import_ses.py`) drives the
  repo's own maze router; `export_dsn.py`, `tools/fetch_freerouting.sh`, the `pcb-route` recipe and the
  `eclipse-temurin` image pin are deleted. `just pcb <side>` is `pcb-sch`, `pcb-place`, `pcb-finish`,
  `pcb-fab`. The two-layer boards failed only on ground-return gates, and Freerouting oscillated at
  50–130 unrouted connections on either half. Order as 4 layers, default stack-up.
  The maze router may cross the In2 VLED plane at three times the cost of an outer layer (87 mm of
  track on the left half, 45 mm on the right), keeps the lane ahead of each U1 fan-out stub free, and
  searches more greedily in its late rounds. Both halves pass every gate locally (verification.md,
  rev B results).
- **BOM** (REVB-9): F1 is nSMD050-24V, 500 mA hold (C70076; was nSMD025-24V, 250 mA, C70069): the far
  half's LED load crosses two F1 in series and was 78 % of the old hold current. R11/R12 are 470 Ω
  (C25117; were 1 kΩ): the UART low level at the receiver is 0.28 V instead of 0.55 V.
- Firmware: RGB idle-off is no longer set (`CONFIG_ZMK_RGB_UNDERGLOW_AUTO_OFF_IDLE`): it saved "off",
  so the keyboard booted dark after an idle spell. The 8 % brightness cap stays; `fw-check` rejects
  idle-off.
- CI and release: container images run by the digests in `tools/images.lock`
  (`tools/pull_images.sh`, `firmware.just`, `firmware.yml`); `layout.yml` also runs the generated-docs
  check and `pytest tests/integration`; the `rebuild` job is `pcb-sch`, `pcb-place`, `pcb-finish`, then
  the byte compare. `tests/integration/release.py` publishes the committed order packages
  (`worxboard-<tag>-order-<side>.zip` with `bare-board/` and `pcbway/`, `worxboard-<tag>-case-order.zip`)
  and no longer has `--production`.
- `site/gen_docs.py`: a BOM line with parts on both sides (the 100 nF caps) shows both counts instead
  of failing.
- **Case revision A5** (CASE-10): the USB-C and TRRS openings are U-slots through the wall, open to the
  parting face, so ordinary cables seat fully (no "extended tip" USB-C plug, TRRS plug bodies up to
  Ø8 mm) and the tops need no side operation for them; T1 and T5 are tapped through and all 16 case
  screws are M2.5 × 12 (the 4 × M2.5 × 10 are gone); the T0/T3 keycaps clear the key well by 0.77 mm;
  the drawings carry tolerances for the hole patterns, cavity wall, boss heights and slots; new
  `case/production/pcbway/ORDER_NOTES.md`; the plate spacers are optional and not in the first order.
  New gates: `plug_check`, `tap_probe`, keycap-to-well clearance.
- Rev B board and case changes ([deviations REVB](docs/deviations.md#revb-rev-b-per-key-rgb-display-setback-and-review-fixes-layout-pcb-firmware-case-docs)):
  - the nice!view module, J3 (now y 38.925) and the case window move 1.0 mm back: the module ends
    about 0.2–0.3 mm short of the C6R1 key well instead of 0.6–0.8 mm into it, where the C6R1 keycap had only
    0.12–0.30 mm at bottom-out. The pocket's far end stays at y 75.125; `just model` passes
    ([REVB-2](docs/deviations.md#revb-2-the-display-moves-10-mm-back-from-the-c6r1-key-well-4-pre-order-review));
  - the matrix diodes move from 5.0 to 8.5 mm below the switch centre, under the LEDs (REVB-1);
  - GP22 and GP23 become RGB data and VLED enable; rev A's test pads TP4/TP5 are gone (REVB-1);
  - C1–C3 become 10 µF 0603 10 V X5R (C19702), and the 0402 6.3 V C15525 is retired
    ([REVB-3](docs/deviations.md#revb-3-review-notes-c1c3-0603-plug-in-capacitance-flash-size-rp2350-stepping-6-7-13));
  - 201 assembled parts per half (53 top, 148 bottom), up from 119; the board label reads
    `worxboard L rev B` / `worxboard R rev B`;
  - JLC CPL: U7 (C100024) carries a per-part `JLCPCB_CORRECTION` of 0;0;180, because JLC's footprint
    has pin 1 in the other corner from the SOT-23-5 row; the LEDs need no correction (REVB-1);
  - `jlc_footprints.json` gains the rev B parts and keeps the 2025-06-19 record of the TRRS jack
    C95562 that rev A's J2 correction was proven on ([REVB-5](docs/deviations.md#revb-5-jlcs-footprint-record-for-the-trrs-jack-c95562-is-kept-as-verified));
  - documented, not changed: about 60 µF on VSYS at plug-in (30 µF per half; REVB-9 corrects 40), the firmware's 4 MB of the 16 MB
    flash, and the A4 stepping a future RP2350 board needs (REVB-3).
- Docs for rev B: README, microsite, both ordering guides, shopping list (switches with an LED
  window, shine-through caps), build guide, electrical, firmware, case and verification pages.
- `.gitignore` no longer ignores `/zephyr/` (the ZMK module lives at `zephyr/module.yml`). It now
  ignores `/build/`, `pcb/.tools/`, `case/exports/` and `pcb/production/`. The two order packages are
  force-added on `main` (PKG-4).
- Parts (ELEC-1 to ELEC-3):
  - hot-swap sockets C41430893, replacing the discontinued C2803348;
  - flash C97521 (basic) and crystal C49304726, replacing C113767 and C91749;
  - J3 is now fitted by JLC: the 5.0 mm THT socket C27985230, which a stock nice!view plugs into;
  - U4's clamp reference is on VSYS, so USB-C VBUS can no longer be back-driven.
- Both boards re-placed and re-routed (BOARD-1 to BOARD-14):
  - J3 turned 180° and moved to the module's header row (y 39.925);
  - C2 at U4's reference pin;
  - every U1 cap's GND return within 13 mm of the exposed pad, with a TESTEN via to the plane;
  - no unlocked dangling copper.
- CPL corrections: QFN-56 0° (was 270°) and USB-C 0;−1.394;0 (was 180°), plus new rows for the
  PJ-320D, J3 and the hot-swap sockets (PKG-2).
- Layout: the PJ-320D body is its drawing size, 14.1 × 6.1 × 5.0 mm (BOARD-13).
- Case:
  - a raised display bezel and a pocket to Z 18.6 over the 5.0 mm J3 stack;
  - blind threads per JLCCNC's guideline, with M2.5 × 12 and × 10 screws;
  - JLCCNC's corner radii;
  - a 0.75 mm TRRS relief;
  - the leg caps as one TPU tree, and the spacer without webs under 1.0 mm.
- Firmware: the right screen sets its own paper and ink and gets an 8 KB LVGL heap (WS1-8); the
  XOSC start-up waits 64× for the new crystal (WS1-9).
- Docs: G1–G3 recorded as passed; the BOM regenerated from the turnkey parts (no `[G3]` flags, one
  loading fee for basic and extended parts); the build guide without any PCB soldering; case, legs,
  electrical and firmware pages updated to match.
- README and microsite redesigned. The microsite adds specs, build, order, firmware, case Z-stack and
  pipeline sections, a filterable gallery with a lightbox and captions for every render and
  placement proof, Iso / Top / Front / Side camera presets and fullscreen; it renders only while the
  viewer is on screen. The concept sketch `docs/images/concept-annotated.png` (notes over an
  ErgoDox EZ image, not a worxboard image) is removed.

### Fixed

- Project review: case order checks compare STEP solids in both directions, STL triangle coordinates
  and winding, and PDF drawings rendered at 600 dpi; equal bulk properties or text no longer hide
  moved holes or changed drawings. Regression tests run in case CI.
- Viewer: switching between the pair and either half reuses the same scene objects, keeping GPU
  allocations and the clipping-material list bounded.
- Firmware: the post-build gate accepts either supported portrait orientation (90° or 270°), while
  still requiring the rotating flush to be linked. Regression tests run locally and in firmware CI.
- Release: the tag workflow uses the existing pixel-tolerant PCB render check so harmless raytracer
  noise does not block publishing.

Post-integration review (deviations REVIEW-FIX-1 to -8):

- Firmware: the display's PIO SPI no longer takes GP0 (UART0 TX, the wired-split link) on its first
  transfer; `nice_view_spi` names MOSI as its `miso-gpios`. The integration tests now fail if a PIO
  SPI pin lands on a UART, row or column pin. The right-central build has a USB product name again.
- PCB, decoupling: every RP2040 supply cap sits at the exit of the pins it serves and is joined to it
  and to its own GND via with locked copper; DVDD pin 23 has its own 100 nF and VREG_VOUT's 1 µF sits
  at the 1V1 exit. On the left half seven 3V3 caps had reached U1 only through a 75–86 mm detour.
  `checks.py` now measures the pin-to-cap copper paths.
- PCB: no via in an SMD pad any more (router, session import and a check); a B.Cu keepout under the
  crystal, with R7 beside it and a short locked XOUT; the left stabiliser holes face the same way as
  the case cut-outs; JLC CPL rotation corrections for the QFN, SOIC, SOT-23 and USB-C parts.
- Case: Cherry-spec stabiliser cut-outs on the PCB holes' side (left = mirror of right, checked to
  0.005 mm); the display window is centred on the LCD viewing area (G1 open item 3), which also
  widens the skin bar to the C6R1 well from 1.0 to 4.5 mm; the fit check covers the USB-C, TRRS,
  display and socket envelopes the PCB STEP has no body for; drawing and order-note feature ids
  match the PCB parts (J1 USB-C, J2 TRRS).
- Docs: the display-socket build steps (pin-1 end per half, a 6.0–6.3 mm socket stack), the TRRS
  plug-head limit, the VBUS back-drive note, the leg bearing faces and fold limit, and the README,
  BOM, case, ordering and microsite status brought in line with verification.md, which now records
  the re-checks of these fixes.

Turnkey work (ELEC, BOARD, PKG, CASE, WS1-7 to WS1-9):

- The completion router keyed its shape cache by `id()`, so the left board differed between hosts;
  it now keys by the item (BOARD-2). `checks.py` no longer loops on a zero-length edge (BOARD-6).
- The right status screen showed nothing: no theme on an uncleared I1 buffer (WS1-8).
- The TRRS jack's far corners came within 0.022 mm of the case top; now 0.376 mm, gated (CASE-9).
- `just docs-gen` crashed on the new LCSC numbers (`KeyError: 'C97521'`).

Order review of the turnkey packages (deviations ORDER-1 to ORDER-9):

- PCB: J1's four through-hole shell legs are on the paste layer (pin-in-paste, `pin_in_paste.py`),
  and the remark asks JLC to solder them; the build guide checks them (ORDER-1).
- PCB, left half: U1's ground reached the planes through one 0.15 mm track and the TESTEN via.
  `gnd_ties.py` adds four locked GND ties, and `checks.py` gates the separate EP links and the U4
  and U2/C5 GND paths (ORDER-4).
- Order docs: the bottom-side warning names the 12 thumb parts as the tell for JLC's other
  rotation reading (ORDER-2); the remark covers the two stabiliser hole pairs under JLC's 0.45 mm
  hole spacing, which `jlc_check.py` gates (ORDER-3).
- Case: collarless DIN 653 leg thumbscrews only (ORDER-5); a stabiliser-wire channel in the plate
  spacers (ORDER-6); USB-C plugs with at least 8 mm of bare shell (ORDER-7); the stabilisers go in
  before the case is closed (ORDER-8); the Strict anodize tier (ORDER-9).

### Known issues

- Not built or tested on hardware: the displays (including their orientation), the wired split,
  the forwarded lock indicators and the crystal start-up
  ([verification.md](docs/verification.md#not-verified-until-a-board-is-built)).
- Rev B, untested on hardware: the LED chain and its timing through U7, VLED switching and U6's
  limit, the current at the 8 % cap, the relayed RGB commands and the display setback's fit. The
  right half's settings writes lock interrupts; their effect on the split UART is unmeasured
  ([firmware.md](docs/firmware.md#known-issues)). ZMK drives the LEDs as underglow: no per-key
  colours.
- JLC does not document its bottom-side CPL convention; check the sockets, diodes and LEDs in its
  placement preview. Never upload the JLC CPL to PCBWay. The hot-swap socket C41430893 has no field
  report of JLC assembling it.
