# Plan: rev B to production

Goals and the definition of done are in [`GOALS.md`](GOALS.md). Live progress is in
[`STATUS.md`](STATUS.md). This file has the review findings (`PR-*`), the owner decisions (`D-*`)
and the tasks (`T-*`), in the order they run.

**Rev C** (December 2026) is an owner request that came before any board was ordered: rotary
encoders at thumb key T3. Its decisions are D-5 to D-19 and its tasks are T-19 to T-30
([Phase 6](#phase-6-rev-c-rotary-encoders-at-thumb-key-t3-owner-request-december-2026)). Phases 3 to
5 then apply to the rev C boards.

## How a workflow run uses this file

1. Read `STATUS.md`. It names the current phase and the next task.
2. Take the first task that is unchecked, has all its dependencies done, and is not tagged **[owner]**.
3. Work on a branch `prod/<task-id>`. Each task is one PR. Branch from the previous task's branch
   while its PR is unmerged, and open the PR against that branch (a stack), so `PLANS.md` and
   `STATUS.md` do not conflict. Once the owner merges, base new branches on `main` again.
4. Run the task's **Verify** commands. Then run the Definition of Done below. Both must pass.
5. Tick the task here, add a line to the `STATUS.md` log, and set the next task.
6. When the next task is **[owner]**, or a decision `D-*` is open, write the question under
   "Waiting on owner" in `STATUS.md` and stop. Stop at the same point if you find a new BLOCKER.

A new finding gets the next free `PR-` number, a row in the findings table and a task. Never
renumber the existing ones.

### Definition of done (every task)

- CI is green on the PR: `layout`, `firmware`, `pcb`, `case`.
- `just layout-check`, `just docs-check` and `uv run pytest layout/tests case/tests tests/integration -q` pass locally.
- A task that changes a board also passes `just pcb-drc <side>` and `just pcb-production-check <side>`
  for both sides, and commits the regenerated boards, renders and `pcb/production/`.
- A design change has a `docs/deviations.md` entry and a `CHANGELOG.md` line under `[Unreleased]`.

## Phase 0: baseline review (done 2026-11-26, at `b3728c9`)

Four independent reviews ran against the committed rev B: electrical, PCB layout, firmware against
hardware, and mechanical fit with the order packages. The three parts with custom symbols were
checked against their datasheets from LCSC.

| Check | Result |
|---|---|
| KiCad 10.0.8 DRC, both halves | 0 errors, 0 unconnected, 0 parity issues. Warnings only: silk (~190), dangling locked vias and tracks (L 36 + 3, R 46 + 4), J1 `lib_footprint_mismatch` |
| ERC, both halves | 0 errors. 37 `lib_symbol_mismatch` warnings (the 1N4148W symbol) |
| `pytest layout/tests case/tests` / `tests/integration` / `firmware/zmk/tests` | 48 / 118 / 10 passed, 0 skipped |
| Firmware build, offline | left central and right peripheral built; `fw-check` passed; rotation host test passed |
| Case model, fit check, corners, `production-check` | pass; 0 mm³ interference; 15 files identical; plates byte-identical |
| BOM / CPL / gerbers | 201 parts per half (53 top, 148 bottom), 1:1 designators, complete 4-layer gerber set, order zips equal the loose files |
| CI on `main` | green (layout, firmware, pcb, case, pages) |

Datasheet facts (LCSC PDFs, fetched 2026-11-26). All of these match the design:

| Part | Fact | Source |
|---|---|---|
| SK6812MINI-E, C5149201 | Pins 1 GND, 2 DIN, 3 VDD, 4 DOUT. VDD 3.7–5.5 V. VIH 0.65 × VDD | rev B/1, p. 5 and p. 6 |
| SK6812MINI-E | T0H 0.25–0.40 µs, T1H 0.70–1.00 µs, T0L ≥ 0.80 µs, T1L ≥ 0.20 µs, reset > 200 µs | p. 7 |
| SK6812MINI-E | Recommended pads 1.8 × 0.82 mm, 1.5 mm pitch, running out from the body edge | p. 5 |
| SY6280AAC, C55136 | Pins 1 OUT, 2 GND, 3 ISET, 4 EN, 5 IN. Ilim = 6800 / Rset (A, Ω). EN high = on. 150 Ω output discharge | p. 1–2 |
| SN74LV1T34DBVR, C100024 | Pins 1 NC, 2 A, 3 GND, 4 Y, 5 VCC. 5 V-tolerant input. 3.3 V to 5.0 V up-translation at VCC 5 V | p. 1 |

**Verdict: no BLOCKER in the board, the firmware or the case.** The only order blocker is the
stock check (PR-01). The highest build risks are the LED solder joints (PR-02) and the crystal
start-up (PR-04).

## Findings

Severity: **BLOCKER** stops the order. **MAJOR** is a likely failure or a misleading order doc.
**MINOR** is a reliability or margin issue. **VERIFY** can only be closed on a datasheet, at the fab
or on a built board. **COSMETIC** has no effect on function.

| ID | Sev | Area | Finding | Fix | Task |
|---|---|---|---|---|---|
| PR-01 | BLOCKER | order | The G3 stock check has never run for rev B. The G3 table in `docs/verification.md` is rev A's (C70069, 21 lines). The new lines C5149201, C55136, C100024, C19702, C70076 and C25117 have never been stock-checked | Run `just pcb-stock left 5` and `right 5` on the order day. Rewrite the G3 table | T-12 |
| PR-02 | MAJOR | PCB | LED joints. `gen_footprints.py` moves the stock pads 0.1 mm out (x 2.15–3.5) so copper stays 0.35 mm from the cutout. Only 57 % of each JLC lead (x 1.55–2.94) sits on its pad; stock gives 64 %, and `cpl_check.py` was lowered to 55 % to pass. One open DIN/DOUT joint darkens the rest of the chain | Decision D-1 | T-08 |
| PR-03 | MAJOR | docs | Rev A values left in the docs: `README.md` F1 "nSMD025-24V, 250 mA, C70069" (l. 92, 145, 159, 163, 636), TRRS "1 kΩ" (l. 169), tag list (l. 616), rev A cost (l. 307), CPL table "rev A's" (l. 334). `layout/pins.py:34-35` "1k", copied into `layout.json` and `docs/pinout.md`. `docs/buildguide_en.md:140`, `docs/bom.md:70, 111`, `docs/verification.md:51-57` (unlabelled rev A summary), `:406` (250 mA), `docs/ordering-jlcpcb.md:319` (rev A cost), `fw_check.py:12` (says idle-off) | Correct each to the rev B value. Regenerate `layout.json` and the generated docs | T-01 |
| PR-04 | VERIFY | electrical | Crystal C49304726: CL 18 pF and ESR up to 80 Ω with 27 pF caps and 1 kΩ on XOUT. The RP2040 reference is CL 10 pF and ESR 50 Ω, so the oscillator needs about 5× the gain margin. The app waits 64× (`worxboard.dtsi:157`), but the boot ROM uses its own fixed XOSC wait. If the crystal starts late, BOOTSEL never enumerates and the half cannot be flashed. Corne v4.1 runs the same caps with a 100 Ω part | Decision D-2 | T-07, T-09 |
| PR-05 | MINOR | PCB | Left VBUS has 29 segments necked to 0.25 mm within 6 mm of J1. The right half is 0.5 mm everywhere. The worst case is about 0.95 A (U6 limit plus F1 to the far half plus logic), against about 0.88 A for a 10 °C rise | `complete_routes.py:40`: no 0.25 fallback for VBUS, or a locked 0.5 mm J1 VBUS bridge in `route_critical.py` | T-10 (D-3), then T-27 (D-8) |
| PR-06 | MINOR | PCB | Dead locked copper: `route_critical.leds()` (`:661`) lays the DIN/DOUT via spurs even when the F.Cu lane fails. About 20 one-sided vias per half, plus pass-through COL vias. The BOARD-14 counts are stale (29/5 and 34/3, now 36/3 and 46/4) | Skip the spurs when the lane fails, or add them unlocked so `prune.py` removes them | T-10 (D-3), then T-27 (D-8) |
| PR-07 | MINOR | PCB | IOVDD pin 22's nearest cap (C18) is 8.23 mm away, with 11.64 mm of copper against the 12 mm gate in `checks.py:65` | Put a 100 nF next to pin 22 in `place.py` | T-10 (D-3), then T-27 (D-8) |
| PR-08 | VERIFY | case | The stabiliser cut-out faces the PCB's Ø4.0 holes. Nobody has checked this against Cherry's drawing | Clip a 2u stabiliser into the printed test top | T-13 |
| PR-09 | VERIFY | order | Nobody has confirmed that the shopping-list switches (C49234236–C49234238) have a south-facing LED window | Check the switch drawing, or name a known windowed switch | T-02 |
| PR-10 | — | firmware | **Withdrawn 2026-11-28.** The finding said `&rgb_ug RGB_TOG` toggles each half's own state, so one missed press leaves the halves inverted. That is wrong: the central turns the toggle into an absolute `RGB_ON` or `RGB_OFF` from its own state before relaying it (`behavior_rgb_underglow.c:146`, `firmware.md` Split behaviour), so the next press re-syncs both halves | None | — |
| PR-11 | MINOR | firmware | VLED is on at boot and during USB suspend. That is about 105–135 mA before enumeration, against 100 mA, plus about 60 µF on the bus. No host is known to enforce either | Decision D-4 | T-11 |
| PR-12 | MINOR | electrical | Split-power mode (JP1 cut) with one half unpowered: about 3 mA flows through the TX high and 940 Ω into the dead RP2040's RX clamp and phantom-powers its 3V3 | Document it in `electrical.md` | T-01 |
| PR-13 | MINOR | electrical | TRRS hot-plug with both halves powered: Ring2 crosses the far sleeve, and a PTC does not limit microsecond surges. This is already documented, with silkscreen | Accept. A second SY6280 on VLINK is the rev C option | — |
| PR-14 | MINOR | PCB | U1's exposed pad has 9 open 0.3 mm vias. The 4 corner vias sit under paste squares, so expect voids | Move the paste windows off the vias (`gen_footprints.py`), or order plugged vias | T-10 (D-3), then T-27 (D-8) |
| PR-15 | MINOR | tooling | No gate holds a custom symbol (U6, U7, LED) to its datasheet pin table. Phase 0 checked them by hand | Add a test that compares the pad nets on both boards with a datasheet pin table | T-03 |
| PR-16 | COSMETIC | PCB | Footprint silk lines are 0.12 mm, below JLC's 0.15 mm | Widen them in `gen_footprints.py` | T-10 (D-3), then T-27 (D-8) |
| PR-17 | COSMETIC | PCB | J1 shows `lib_footprint_mismatch` because of the pin-in-paste layers (ORDER-1). This is intended | Accept | — |
| PR-18 | VERIFY | order | The LED cutouts' R0.5 dog-bones clear the body corners only with a cutter of 1.0 mm or less. The case's R0.5 switch-hole corners are exempt from the corner check | Ask JLC (PCB) and JLCCNC (case) at file confirmation | T-12 |
| PR-19 | VERIFY | electrical | Rev B power budget: F1's hold, U6's limit and the 8 % cap are all estimates until measured | Measure in bring-up (`docs/bringup.md`) | T-14 |
| PR-20 | MINOR | tooling | The case drawings are not byte-deterministic. `just order` runs `case/drawings.py` without a fixed hash seed, and each of the two top-shell drawing PDFs has two byte variants (`PYTHONHASHSEED=0` changes the right top, `=1` the left top). `just production-check` still passes: it compares the rendered drawings when the bytes differ ("same PDF drawings"). Found in the rev C case work, 2026-12-04; not fixed | Give the `order` recipe a fixed hash seed, as the PCB recipes have, or make `drawings.py` independent of the seed. Then regenerate `case/production/` once | T-28 |
| PR-21 | MINOR | firmware | `worxboard2` (RP2350A) is a copy kept by hand. Its knob nodes, its EC11 trigger default and its LED chain length equal the RP2040 board's today (checked by hand on all six `build.yaml` rows, 2026-12-04). But `just fw-check` gates only the two core rows, so no recipe keeps the copy right | Run the knob and chain rules of `fw_check.py` on the two `worxboard2` rows too, or compare the two board folders in a test. **Closed 2026-12-04** (a review fix, in `3b7e127`): `firmware/zmk/tests/test_worxboard2_mirror.py` compares the knob nodes, the EC11 trigger choice, the chain length and the `.dts` knob enables with `worxboard`'s text in `just fw-check-tests` | T-29 (done) |
| PR-22 | MINOR | PCB | Left board, rev C: the re-route dropped the GND via beside the flash U2 pin 4 and the locked GND tie at C5. `checks.py` "C5 (flash cap) GND -> U2 pin 4" gives 24.4 mm (rev B 15.1 mm; the right half 19.1 mm in both revisions; gate 30 mm, ORDER-4), so the margin fell from 14.9 to 5.6 mm. Found by the review (T-26), 2026-12-04 | **Accepted for rev C** by the owner on 2026-12-04 (T-30). Fix if wanted: lock one GND via beside U2 pin 4 and one beside C5's GND pad in `route_critical.py`, re-route both halves (about 50 min) and rebuild the order files (deviation REVC-12) | T-30 |

### Rejected finding (keep it rejected)

- **PR-R1. "Move the WS2812 waveform from `<3 3 4>` to `<3 2 5>` (T1H 625 ns)."** Two reviewers
  proposed this from memory. The SK6812MINI-E datasheet (p. 7) puts T1H at 0.70–1.00 µs, so 625 ns
  is out of spec. The current `<3>, <3>, <4>` at 800 kHz gives T0H 375 ns, T1H 750 ns, T0L 875 ns
  and T1L 500 ns, all in spec. T1H has 50 ns of margin and T0L has 75 ns. Do not change it.
  T-04 cites the datasheet in the DTS comment so the next reviewer does not try again.

## Owner decisions

Each decision blocks the tasks listed with it. Record the answer in `STATUS.md`.

- **D-1 (PR-02), LED pads.** Recommended: (a).
  - (a) Keep the pads. Ask JLC engineering about the joint at file confirmation, and order spare boards.
  - (b) Go back to the stock pads (64 %, x 2.05–3.4). Copper then comes within 0.247 mm of the cutout:
    JLC's minimum is 0.2 mm, but its routing tolerance can be about ±0.2 mm. The `.kicad_dru` rule
    and `LED_EDGE_CLEARANCE` drop to 0.24. This changes the copper.
- **D-2 (PR-04), crystal.** Recommended: (b).
  - (a) Keep C49304726 and test BOOTSEL cold-start on the first boards.
  - (b) Before ordering, switch to a 12 MHz 3225 part with CL 10–12 pF and ESR ≤ 50 Ω in JLC stock,
    with matching load caps (about 15–18 pF). This is a BOM and value change on the same footprint,
    with no new routing. T-09 finds the candidates first.
- **D-3 (PR-05, -06, -07, -14, -16), batch of copper fixes before the order?** Recommended: yes, as
  one rev B.1 re-route, if D-1 (b) or any other copper change happens. Otherwise none of them needs
  to hold the order.
- **D-4 (PR-10, -11), RGB behaviour.** Recommended: replace `RGB_TOG` with explicit `RGB_ON` and
  `RGB_OFF`, and leave suspend as it is, with a note in the docs.

### Rev C defaults (D-5 to D-19): chosen by the agent, confirmed by the owner

The owner asked for rotary encoders in place of the End and PgDn keys (December 2026). The choices
below are the agent's, made to carry that request out. **The owner confirmed all of them on
2026-12-04** (T-30). "Seed" marks a choice that is in the routed copper: a change
re-routes both boards. The reasons and the sources are in the
[REVC deviations](docs/deviations.md#revc-rev-c-a-rotary-encoder-with-push-switch-at-thumb-key-t3-layout-pcb-firmware-case-docs).
D-19 was added, and D-9 and D-14 were changed, by a design review on 2026-12-04, before routing.

- **D-5, encoder part (seed).** Default: Alps Alpine EC11E15244B2, LCSC C470754: 30 detents, 15
  pulses, 20 mm D shaft, push 1.5 mm / 4 N. Named second source: EC11E15244G1, C370970 (push
  0.5 mm / 6 N), with the same land pattern and firmware numbers. Every mechanical check uses the
  worse value of the two (REVC-2).
- **D-6, function.** Default: a press is the T3 key; the legends stay `END` (left) and `PGDN`
  (right). Rotation, on the base layer only: left knob clockwise volume up, counter-clockwise
  volume down; right knob clockwise Page Down, counter-clockwise Page Up (REVC-10).
- **D-7, revision.** Default: PCB rev C. Version 0.4.0 and the tag `v0.4.0-revC` only when the
  owner asks for the release. The case revision stays A5: only the printed spacers change (REVC-9).
- **D-8, the deferred findings PR-05, -06, -07, -14, -16.** Default: not in rev C, one change per
  re-route (Risks). They stay open as T-27.
- **D-9, pull-ups (seed).** Default: two 10 kΩ pull-ups on the PCB, R17 on `ENC_A` and R18 on
  `ENC_B` to 3V3 (C25744), with the firmware pull-up on as well. No series resistor, no capacitor.
  The first default was the firmware pull-up alone; at the Alps noise limit that fails VIL (REVC-7).
- **D-10, test pads TP6 / TP7 (seed).** Default: deleted. The encoder's own pins are the probe
  points (REVC-8).
- **D-11, GPIOs (seed).** Default: `ENC_A` = GP24 = terminal A, `ENC_B` = GP25 = terminal B. The
  firmware crosses them: `a-gpios` = GP25, `b-gpios` = GP24 (REVC-3, REVC-8).
- **D-12, identity (seed).** Default: reference `ENC135`. `Key.encoder` marks the key in `layout/`.
  T3 stays a key position and leaves the LED chain, so T2 / T0 / T1 are LED134 / 135 / 136 (REVC-1).
- **D-13, pin map (seed).** Default, the same on both halves: A to `ENC_A`, B to `ENC_B`, C and
  both lugs to GND, S1 to `MX_T3`, S2 to `COL3`. D135 keeps its nets (REVC-3).
- **D-14, footprint (seed).** Default: a generated copy of KiCad's stock EC11E footprint with
  1.1 mm signal drills, 3.0 × 1.5 mm lug slots, a cross-shaped courtyard and no 3D model. The first
  default kept the stock 2.8 × 1.5 mm slots, which are shorter than JLC's rule allows (REVC-4).
- **D-15, pose (seed).** Default: the shaft on the T3 centre. Footprint angle = key rotation + 0°
  on the right half, + 180° on the left (REVC-5).
- **D-16, case.** Default: an open key well. The top shell, the tray and the plates do not change;
  only the T3 opening of the printed spacer grows. A closed top with a round hole is not built
  (REVC-9).
- **D-17, knob.** Default: the builder buys it; it is not in the BOM or `hardware.csv`. Limits: a
  6 mm D shaft, at most 18 mm outer diameter, its bottom at least 13.5 mm above the PCB top (REVC-9).
- **D-18, who solders the encoder.** Default: JLCPCB, as a fitted BOM part with a CPL row and an
  order remark that carries the Alps limits (REVC-2).
- **D-19, the T3 diode (seed).** Default: D135 on the key centre, under the encoder, 4.0 mm from
  both lug pads. At the usual diode point a pad is 1.30 mm from a lug joint (REVC-6).

## Tasks

### Phase 1: desk fixes, no copper change (agent)

- [x] **T-01. Correct the rev A values in the docs (PR-03, PR-12).**
  - Accept: every location listed in PR-03 states the rev B value. PR-12 is in `docs/electrical.md`. `verification.md`'s rev A summary carries a "rev A" label.
  - Verify: `just layout`, `just docs-gen`, then `just layout-check` and `just docs-check`. `git grep -n -E "C70069|250 mA" -- README.md docs/buildguide_en.md docs/bom.md docs/verification.md` prints only lines labelled as rev A's record (the G3 stock table, the F1 history note). The GPIO0/GPIO1 notes in `pins.py` say 470. The XOUT "1k series" note is correct (R7) and stays.
  - Leave `docs/design.md` (the frozen rev A spec) and the history in `docs/deviations.md` alone.
  - Files: `README.md`, `layout/pins.py` (then the regenerated `layout/build/layout.json` and `docs/pinout.md`), `docs/{buildguide_en,bom,verification,electrical,ordering-jlcpcb}.md`, `firmware/zmk/scripts/fw_check.py`. Size: M.
  - Note: `pins.py` notes feed `layout.json`. Check that nothing downstream hashes them, for example `fwdt.py` or the site.
- [x] **T-02. Confirm the switches' LED window (PR-09).**
  - Accept: `docs/shopping-list.md` names switches whose drawing shows a south-facing LED window, and cites the drawing.
  - Verify: `just docs-check`.
  - Size: XS. Depends on: none.
- [x] **T-03. Datasheet pin gate (PR-15).**
  - Accept: a test reads both committed `.kicad_pcb` files and fails unless every pad of U6, U7, every LED, U3 and U4 carries the net its datasheet pin function implies. The datasheet table lives in one data file, with the PDF page cited.
  - Verify: `uv run pytest tests/integration -q`. The test fails if one LED's pads 1 and 3 are swapped in a scratch copy of the board.
  - Files: `tests/integration/test_datasheet_pins.py` and a pin table, for example `pcb/scripts/datasheet_pins.json`. Size: S.
- [x] **T-04. Put the SK6812 timing in the DTS comment (PR-R1).**
  - Accept: the comment in `worxboard.dtsi:104` cites the datasheet's T0H/T1H/T0L/T1L limits and the margins. `fw-check` fails if the waveform leaves the datasheet window.
  - Verify: `just fw-check-tests`, `just fw`, `just fw-check`.
  - Files: `worxboard.dtsi`, `fw_check.py`, `firmware/zmk/tests/test_fw_check.py`. Size: S.
- [x] **T-05. Write the bring-up procedure.**
  - Accept: `docs/bringup.md` has numbered steps with a pass value for each:
    - visual and AOI check of the LEDs and sockets;
    - power-up from a current-limited 5 V supply (expected idle current), then the rails VBUS, VSYS, 3V3 and 1V1;
    - BOOTSEL enumeration, 20 cold starts per half (PR-04);
    - flash both halves, then the matrix (every key), the split link, the displays and their orientation;
    - VLED off until GP23, then on; the U6 limit; the U7 waveform; the LED chain order and GRB;
    - the current at the 8 % cap at full white (PR-19); far-half VSYS over the cable;
    - J2 contact naming; the case fit.
  - Each step links to the item of `verification.md#not-verified-until-a-board-is-built` that it closes, and has a results table to fill in.
  - Verify: `just docs-check`. Each item of that `verification.md` section maps to at least one step.
  - Size: M. Depends on: none.

- [x] **T-07. Crystal candidates for D-2 (PR-04).**
  - Accept: `STATUS.md` lists 12 MHz 3225 crystals in JLC's catalogue with CL ≤ 12 pF and ESR ≤ 50 Ω. For each: LCSC number, basic or extended, stock, CL, ESR, and the load cap value it needs (2 × (CL − about 3 pF stray)).
  - Verify: each row links its LCSC page. Network: yes. Size: XS.

#### Checkpoint 1

- [ ] T-01 to T-05 and T-07 are merged and CI is green on `main`.
- [ ] Ask the owner D-1 to D-4 (write them to `STATUS.md`).

### Phase 2: owner decisions, then the changes they pick

- [x] **T-06 [owner].** Answer D-1 to D-4 in `STATUS.md`.
- [x] **T-08. Apply D-1 (PR-02).** (a): put the ask in both order READMEs' JLC remark (`package.py`) and in `docs/ordering-jlcpcb.md`. (b): `gen_footprints.py` `LED_PAD_SHIFT = 0`, the DRU and `LED_EDGE_CLEARANCE` at 0.24, `cpl_check.py` 0.6, then the T-10 rebuild.
  - Verify: the Definition of Done, including the board steps for (b). Depends on: T-06.
- [x] **T-09. Apply D-2 (PR-04).** Depends on: T-06, T-07.
  - If (a) is chosen: nothing to change. Bring-up's 20 cold starts close it.
  - If (b) is chosen: change `LCSC_XTAL` and the C6/C7 values in `design.py`, add the part to `jlc_footprints.json` and `mpn.json`, and add a deviation entry. Regenerate with `just pcb <side>` and `just pcb-production <side>`.
  - Verify: the Definition of Done with the board steps; `cpl_check` 201 of 201.
  - Network: yes, for LCSC lookups.
- [-] **T-10. Rev B.1 copper batch (D-3 = yes): PR-05, PR-06, PR-07, PR-14, PR-16.** Skipped: D-3 = no batch. These findings move to rev C (T-16). Update 2026-12-04: the rev C of Phase 6 does not take them either (D-8). They are T-27.
  - Do one finding per commit on one branch, then one regeneration of both halves.
  - Accept: left VBUS is ≥ 0.5 mm everywhere. No one-sided locked via is left on the RGB nets. Pin 22 has a cap within 3 mm. The EP's paste windows avoid its vias. Silk is ≥ 0.15 mm. The BOARD-14 counts are updated.
  - Verify: the Definition of Done with the board steps. The `pcb` workflow `rebuild` job reproduces both boards.
  - Size: L. Split it by finding if the routing does not converge. The maze router is sensitive, so check `checks.py` after each change.
- [x] **T-11. Apply D-4 (PR-10, PR-11).** D-4 became "keep the toggle" once PR-10 was withdrawn. Only the suspend and pre-enumeration note in `docs/firmware.md`.
  - Verify: `just docs-check`.

#### Checkpoint 2 (L1 desk-verified)

- [ ] Every PR-* row is either fixed (with its commit) or accepted (with the reason) in `STATUS.md`.
- [ ] `pcb` workflow green, `rebuild` and `production` jobs included, on the commit to order from.
- [ ] Changelog `[Unreleased]` lists the changes. If the copper changed, the board label reads `rev B.1`.

### Phase 3: order (owner, agent prepares)

- [ ] **T-12 [owner].** On the order day:
  - run `just pcb-stock left 5` and `right 5`, and rewrite G3 in `verification.md` (PR-01);
  - get the cost quote of the revision you order (rev C) and replace the rev A estimates;
  - at file confirmation, check JLC's placement preview: the bottom-side LEDs, diodes and sockets (the thumb parts are the tell, ORDER-2), the U7 rotation, J1's pin-in-paste remark, the stabiliser hole remark (ORDER-3) and the cutter size (PR-18).
  - rev C: check `ENC135` in the preview, and ask JLC the encoder questions of REVC-11: iron or wave, the 24.5 mm height and the packing, no washing.
  - The agent prepares a one-page checklist of these in `docs/ordering-jlcpcb.md` beforehand.
- [ ] **T-13 [owner].** 3D-print a test top (`case.md#before-machining`) and check:
  - the 2u stabiliser (PR-08);
  - the USB-C and TRRS plugs seat fully;
  - the display fits under the window, and the C6R1 keycap clears it;
  - the BOOT and RESET holes reach the buttons.
  - rev C, with an assembled board: the spacer and the top shell go straight down over the encoder, and the knob can be pushed in fully without touching the case or a keycap.
  - Then order the CNC case.

### Phase 4: first article (owner measures, agent records)

- [ ] **T-14 [owner].** Run `docs/bringup.md` on at least 2 kits. Fill in its results tables.
- [ ] **T-15.** Record the results in `docs/verification.md`. Every failure becomes a new PR-* finding with a task.

#### Checkpoint 3 (L3 first article)

- [ ] Every item of `verification.md#not-verified-until-a-board-is-built` has a measured result.

### Phase 5: release

- [ ] **T-16.** Fix the first-article findings. A copper change makes it a new board revision (rev C when this was written; rev D now that Phase 6 is rev C), with the full pipeline and a new deviation section.
- [ ] **T-17.** Docs pass: the README status, the badges, "Not built" removed, the microsite status, and photos of the built board.
- [ ] **T-18 [owner].** Tag `v1.0.0-rev<X>` as a full (not pre-) release with `release.yml`.

### Phase 6: rev C, rotary encoders at thumb key T3 (owner request, December 2026)

The owner asked for rotary encoders in place of the End and PgDn keys, in the production keyboard
too. This phase does not come from first-article findings (T-16): no board has been built. It runs
on the defaults D-5 to D-19. When it is done, Phases 3 to 5 (order, first article, release) apply to
the rev C boards.

This phase did not follow two rules of this file:

- All its tasks ran in one working tree on the branch `feat/revc-encoders`, not as one PR per task
  on `prod/<task-id>`. At the owner's request it went to `main` without a PR on 2026-12-04, as
  `1d5f285` and `3b7e127`.
- So "CI is green on the PR" of the Definition of Done holds on that commit instead: CI is green on
  `3b7e127` on `layout`, `firmware`, `case` and `pcb`. A tick below means that the task's own
  Verify commands passed locally on 2026-12-04.

- [x] **T-19. Layout contract for the encoder (D-10, D-11, D-12, D-15, D-19).**
  - Accept: `Key.encoder` marks thumb key T3 on both halves, and T3 stays in `layout.keys(side)`. `CHAIN` has 36 keys, without T3. `layout/pins.py` names GP24 / GP25 `ENC_A` / `ENC_B`. `layout/encoder.py` gives the footprint angle, the origin, the seven pad points and the part envelope. `diode()` returns the key centre for the encoder key. `layout.json` carries `"encoder": true` on T3.
  - Verify: `uv run pytest layout` (52 passed). `uv run python -m layout.export --check` (the files on disk equal the generator's output). `just layout-check` also compares with the committed tree; it passed on `3b7e127`.
  - Files: `layout/` (new: `encoder.py`, `tests/test_encoder.py`), `layout/build/layout.json`, `docs/images/layout.svg`. Size: M. Depends on: none.
- [x] **T-20. Case: the encoder in the open key well, the spacer opening, the knob limits (D-16, D-17).**
  - Accept: the top shell, the tray and both plate DXFs are byte-identical to rev B's (case revision A5). The spacer's T3 opening clears the encoder's terminals. `encoder_check()` fails `just model` under 0.5 mm to the top, the tray or the spacer, for a knob that lands on the collar, and for a knob within 0.9 mm of a keycap. `docs/case.md` gives the knob limits.
  - Verify: `just case-tests` (14 passed), `just model` ("all case checks passed"; top 0.750, bottom 1.900, spacer 0.525 mm), `just corners`, `just production-check` (15 files match).
  - Closed in T-23: `just fitcheck` read the rev C board STEPs on 2026-12-04 and printed 317 bodies, 0.0000 mm³ on both halves.
  - Files: `case/worxboard_case.py`, `case/check_fit.py`, `case/tests/test_encoder.py`, `case/production/` (two spacer STLs and the notes), `case/renders/`, `docs/case.md`. Size: M. Depends on: T-19.
- [x] **T-21. Firmware: the two knobs (D-6, D-11).**
  - Accept: both boards (`worxboard`, `worxboard2`) define `left_encoder` / `right_encoder` and one sensors list. Each half enables its own node. `a-gpios` / `b-gpios` are GP25 / GP24 with pull-ups, with 60 steps and 30 triggers per turn. The base layer alone binds the knobs. `Kconfig.defconfig` defaults `EC11_TRIGGER_GLOBAL_THREAD`. The chain length is 36. `fw-check` fails a core build that lacks any of these.
  - Verify: `just fw` (6 of 6 rows build; `fw-check` passes on both core rows), `just fw-keymap-check`, `just fw-check-tests` (24 passed). A build without the trigger default fails `fw-check`.
  - Files: `firmware/zmk/boards/worxbend/{worxboard,worxboard2}/`, `firmware/zmk/config/worxboard.keymap`, `firmware/zmk/scripts/{fw_check,check_keymap}.py`, `firmware/zmk/tests/`, `docs/firmware.md`. Size: M. Depends on: T-19.
- [x] **T-22. PCB core: schematic, footprint, placement and routing of both boards (D-5, D-9, D-13, D-14, D-15, D-19).**
  - Accept: `ENC135` (C470754) with the vendored footprint stands at T3 on both boards, at the pose of `layout/encoder.py`. D135 is on the key centre. R17 / R18 pull `ENC_A` / `ENC_B` up to 3V3. `SK135`, LED137, C137, TP6 and TP7 are gone. Both boards are routed with nothing unconnected. The silkscreen says rev C.
  - Verify: `just pcb-sch <side>` (ERC, and `netcmp.py` with its encoder check), `just pcb-place <side>`, `just pcb-finish <side>` and `just pcb-drc <side>` (DRC 0 / 0 / 0, and `checks.py` with its encoder check), for both sides. A second run writes the same boards byte for byte.
  - Result on 2026-12-04, both sides: ERC 0, `netcmp.py` 12 passed; DRC 0 / 0 / 0, `checks.py` 16 passed, `netcmp.py --board` 2 passed; `just pcb-drc` left the boards unchanged; a from-scratch rebuild in a scratch copy wrote the same boards. The three departures from the spec (R17 / R18 6.6–6.8 mm from U1's pins, copper under the encoder body, the left `ENC_A` over `ROW4`) are in deviation REVC-12, for T-26 and T-30.
  - Files: `pcb/scripts/{design,gen_footprints,gen_sch,place,route_critical,netcmp,checks}.py`, `pcb/lib/`, `pcb/left/`, `pcb/right/`, and the D-19 / D-9 follow-up in `layout/`. Size: L. Depends on: T-19.
- [x] **T-23. PCB fab: both order packages, the placement proofs and the renders (D-18).**
  - Accept: the JLC and PCBWay packages of both sides carry `ENC135` with its CPL row and the two remarks (the Alps soldering limits, the packing). `cpl_check` proves every fitted part against JLC's footprints, the encoder included. `jlc_check` passes, its plated-slot rule (`jlc_check.py facts`, stage P) included. The PCB renders, the CPL images and the board STEPs are regenerated, and `just fitcheck` reads the rev C STEPs.
  - Verify: `just pcb-fab <side>`, `just pcb-production <side>` and `just pcb-production-check <side>` for both sides; `just pcb-cpl-images`; `just fitcheck` (0 mm³).
  - Result on 2026-12-04, both sides: `cpl_check` 201 of 201 (board, panel and bare board), panel DRC 0 / 0 / 0, `jlc_check` 12 passed, `just pcb-production-check` with no difference, 20 placement drawings (the encoder's is new), `just fitcheck` 317 bodies and 0.0000 mm³. After the commit, `just pcb-render-check` passed on both halves, locally and in CI (0 pixels differ).
  - Files: `pcb/scripts/` (`package.py`, `pcbway.py`, `cpl_check.py`, `cpl_svg.py`, `jlc_check.py`, `jlc_footprints.*`, `jlc_rotations.csv`, `mpn.json`, `panel.json`, `stage_p.sh`), `pcb/production/`, `docs/images/pcb-*.png`, `docs/images/cpl-*.svg`. Size: M. Depends on: T-22.
- [x] **T-24. Integration tests for rev C.**
  - Accept: `tests/integration` passes on the rev C boards: 36 LEDs per half in the pin and chain tests, the encoder's pads against its datasheet pin table, and the firmware's knob pins against the PCB nets.
  - Verify: `uv run pytest layout/tests case/tests tests/integration -q`.
  - Result on 2026-12-04: `pytest tests/integration layout/tests case/tests firmware/zmk/tests` 294 passed, 0 failed, 0 skipped (204 integration tests, rev B 112).
  - Files: `tests/integration/`. Size: M. Depends on: T-21, T-22, T-23.
- [x] **T-25. Docs and site for rev C.**
  - Accept: `docs/deviations.md` has the REVC section and `CHANGELOG.md` its `[Unreleased]` lines. The builder docs (README, build guide, bring-up, shopping list, ordering guides, electrical, verification) describe rev C: 74 key positions, 72 switches and 2 encoders, 36 LEDs per half, no TP6 / TP7. The generated docs (`docs/pinout.md`, `docs/matrix.md`, the two tables of `docs/bom.md`) are regenerated from the rev C boards. The site's viewer and texts show the encoders.
  - Verify: `just docs-gen`, `just docs-check`, `just site`. A grep of the docs for the rev B strings (37 LEDs, 37 sockets, LED137, C137, SK137, TP6, TP7, 74 switches) prints only history.
  - Result on 2026-12-04: the hand-written docs carry the results of T-22 to T-24 and of both reviews (T-26), with deviation REVC-12. `just docs-gen` regenerated the generated docs from the rev C boards, again after the review fix that gave `docs/pinout.md` its Side column. On the final tree `just docs-check` is clean and `just site` exited 0.
  - Files: `docs/`, `README.md`, `CHANGELOG.md`, `GOALS.md`, `PLANS.md`, `STATUS.md`, `THIRD_PARTY.md`, `site/`. Size: L. Depends on: T-19 to T-24.
- [x] **T-26. Independent review of the rev C change set.**
  - Accept: a fresh-context review of the whole change (the circuit against the Alps and RP2040 datasheets, both boards, both order packages, the firmware builds, the case, the docs) finds no BLOCKER, or its findings are fixed or recorded as `PR-*` rows.
  - Verify: each finding of the review has an outcome in `STATUS.md`.
  - Result on 2026-12-04, the board and code review: eight fresh-context reviewers (netlist and footprint, placement and routing, generator code, case fit, firmware, tests, site, fab and order package) found no BLOCKER and no MAJOR. Of 29 findings, 23 are fixed, 1 is accepted (PR-22) and 5 are skipped with a reason. Deviation REVC-12 gives the outcome of each, and `STATUS.md` points there. No fix changed a board: both sha256 are unchanged. After the fixes, locally: `just pcb-sch-all` (ERC 0, 12 passed) and `just pcb-drc` (0 / 0 / 0, 16 passed) on both halves; stage P again, with `cpl_check` 201 of 201, `jlc_check` 12 passed and `just pcb-production-check` with no difference (only the order READMEs changed); 333 tests and 67 subtests passed; `just docs-check` passed. Then the docs review: two fresh-context reviewers (orders and records, builder guides) read the hand-written docs and filed 21 findings, 3 major, 11 minor and 7 nit. 19 are fixed in the docs. The other 2 were generator texts, fixed in `pcb/scripts/package.py` (the order README called all 52 bottom parts not at 0° or 180° thumb parts, though 31 of them are main-block LED caps) and `pcb/scripts/cpl_svg.py` (it now labels the encoder's pins A C B D E as checked by position only in the placement drawing, since JLC's record gives only the two lugs a lead shape).
  - Size: M. Depends on: T-22 to T-25.
- [ ] **T-27. The deferred copper batch: PR-05, PR-06, PR-07, PR-14, PR-16 (D-8).** Not part of rev C. Accept and Verify as T-10. It re-routes both boards, so it is a board revision of its own. Depends on: the owner's word.
- [ ] **T-28. Make the case drawings byte-deterministic (PR-20).**
  - Accept: `just order` run twice writes byte-identical PDF drawings.
  - Verify: `just order` twice, with `sha256sum` of the five PDFs after each run; `just production-check`.
  - Files: `case/case.just` or `case/drawings.py`, then `case/production/jlccnc/`. Size: S.
- [x] **T-29. Gate the `worxboard2` copy (PR-21).**
  - Accept: a recipe fails when the knob nodes, the EC11 trigger default or the LED chain length of `worxboard2` differ from `worxboard`'s.
  - Verify: `just fw-check-tests`. The gate fails on a scratch copy with one changed value.
  - Result on 2026-12-04, as a review fix: a test alone, `firmware/zmk/tests/test_worxboard2_mirror.py`, which `just fw-check-tests`, `just fw` and the firmware workflow already run. `just fw-check-tests` ran 25 tests, OK. Seven scratch copies with one changed value each (phases uncrossed, the EC11 choice removed, chain length 37, the trigger on its own thread, the sensors swapped, the right half enabling the left knob, 80 steps) fail it.
  - Files: `firmware/zmk/scripts/fw_check.py`, `firmware/firmware.just`, `firmware/zmk/tests/`. Size: S.
- [x] **T-30 [owner].** Review D-5 to D-19 and the departures in deviation REVC-12 (PR-22 among them), and revise what should differ. Then decide about the release (`v0.4.0-revC`, D-7). The commit and the push are done: rev C is on `main` (`3b7e127`), and CI is green on it.
  - Result on 2026-12-04: the owner confirmed D-5 to D-19 and the four departures of REVC-12, PR-22 among them, with no revision, and asked for the release, with a PCBWay PCBA package and its guide among the assets: version 0.4.0, tag `v0.4.0-revC`.

#### Checkpoint 4 (rev C desk-verified)

- [x] T-22 to T-26 are done and the Definition of Done holds on the commit (no PR, at the owner's request): CI green on `layout`, `firmware`, `pcb` and `case`, with the `rebuild` and `production` jobs, on `3b7e127` (2026-12-04).
- [x] The owner has confirmed or revised D-5 to D-19 and the departures in REVC-12, PR-22 among them (T-30): all confirmed on 2026-12-04.
- [x] The release: version 0.4.0 and the tag `v0.4.0-revC` only on the owner's word (D-7): given on 2026-12-04.
- [ ] Phase 3 then runs on the rev C boards (owner): the stock check covers C470754, and JLC answers the encoder questions of REVC-11 at file confirmation.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| A reverse-mount LED joint opens and darkens the rest of the chain | High: a dead row of LEDs, which the owner must rework | D-1. Ask JLC. Order 5+ boards. T-05's AOI step |
| The crystal does not start for the boot ROM, so a half cannot be flashed | High: the half is unusable | D-2 before ordering. 20 cold starts in bring-up |
| The maze router does not converge after a copper change | Medium: rev B.1 is delayed | One finding per commit. Fall back to ordering rev B unchanged, since none of the T-10 items blocks the order |
| JLC reads the bottom-side CPL rotation differently | High: every bottom part is rotated | Check the preview (ORDER-2). The thumb parts are the tell |
| A stock-out on the order day | Medium: delay | `pcb-stock` on the day. `design.py` documents the fallbacks |

## Skipped in Phase 0

- `checks.py` was not re-run by the reviewers: the reviewers' container lacked shapely. CI runs it green on `b3728c9`.
- Experimental firmware rows (role swap, RP2350) were not reviewed.
- The PJ-320D contact naming and the HanElectricity switch drawings have no datasheet in hand.
