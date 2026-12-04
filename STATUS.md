# Status

The resume point for the production-readiness workflow ([`GOALS.md`](GOALS.md),
[`PLANS.md`](PLANS.md)). Update it at the end of every task: the current state, then one log line.

## Current state

- **Phase:** 6, rev C (owner request, December 2026): rotary encoders at thumb key T3. Done locally on 2026-12-04: layout, case and firmware (T-19 to T-21), both boards re-routed (T-22), both order packages (T-23), the integration tests (T-24), the docs and site (T-25), the review of the change set and of the hand-written docs, with their fixes (T-26), and the `worxboard2` gate (T-29). Rev C is on `main` since 2026-12-04 (`3b7e127`), and CI is green on it. On 2026-12-04 the owner confirmed its defaults (T-30) and asked for the release: rev C is the pre-release `v0.4.0-revC`. Phase 3, the order, is next. Phases 1 and 2 are done.
- **Level:** rev C is below L1: CI is green on its commit `3b7e127`, and the owner confirmed its defaults and accepted PR-22 (T-30), but PR-01 and PR-02 stay open until T-12, as for rev B, and PR-20 until T-28. Rev B (`v0.3.0-revB`) is below L1 too: CI is green on its release commit `c41549c`, but PR-01 and PR-02 stay open until T-12.
- **Next task:** T-12 on the order day (owner), from `v0.4.0-revC`: `just pcb-stock left 5` / `right 5`, the quote, and the placement preview ([ordering-pcbway.md](docs/ordering-pcbway.md) or [ordering-jlcpcb.md](docs/ordering-jlcpcb.md)). Agent task still open: T-28 (PR-20).
- **Board revision:** rev C, the pre-release `v0.4.0-revC` (the boards of `3b7e127`): routed, CI green, not built. Board sha256: left `f4bfd476bcc5e599…`, right `1a1b95df2c5f3bc6…` (deviation REVC-12). The release before it is rev B, the pre-release `v0.3.0-revB` (re-routed for the crystal swap, REVB-10; not built). `v0.2.0-revB` is the routing before the swap.
- **Last verified commit:** `6da193f`, the release commit of `v0.4.0-revC`: CI green on `layout`, `firmware`, `case` and `pcb` (runs 47428185666, 47428185782, 47428185703, 47428185758), and the tag's release run 47434747638 published the pre-release. The boards are those of `3b7e127` (rev C): CI green on `layout`, `firmware`, `case` and `pcb` (runs 47348268429, 47348268570, 47348268503, 47348268479). Both boards rebuilt from scratch byte for byte, both order packages equal `pcb/production`, and the renders differ by 0 pixels. Rev B's is `c41549c`, the release commit of `v0.3.0-revB`.

## Open findings

| ID | Sev | Outcome |
|---|---|---|
| PR-01 | BLOCKER | open: order-day stock check (T-12) |
| PR-02 | MAJOR | open until file confirmation: T-08 put the question in the JLC remark; JLC's answer closes it (T-12) |
| PR-03 | MAJOR | fixed: T-01 (`prod/T-01`) |
| PR-04 | VERIFY | fixed in design: T-09 (`prod/T-09`) swapped Y1 to C20625731 with 15 pF caps. Bring-up step 2.7 confirms it |
| PR-05, -06, -07, -14, -16 | MINOR / COSMETIC | still deferred: D-3 = no batch, because D-1 keeps the copper. The rev C of Phase 6 does not take them either (D-8, one change per re-route). They are T-27 |
| PR-09 | VERIFY | fixed: T-02 (`prod/T-02`). How much light reaches the cap through the slot is a T-14 bring-up check |
| PR-18 | VERIFY | open: the JLC remark asks for the cutter (T-08); JLCCNC's switch-hole corners stay for T-12 |
| PR-08, -19 | VERIFY | open: T-13, T-14 |
| PR-10 | — | withdrawn: the central relays the toggle as an absolute on/off |
| PR-11 | MINOR | documented: T-11, `firmware.md` Known issues |
| PR-12 | MINOR | fixed: T-01 (`prod/T-01`) |
| PR-15 | MINOR | fixed: T-03 (`prod/T-03`) |
| PR-13, PR-17 | MINOR / COSMETIC | accepted: documented hot-plug rule; intended pin-in-paste mismatch |
| PR-R1 | — | rejected: the datasheet keeps the current WS2812 waveform; T-04 put the window in the DTS comment and in `fw-check` |
| PR-20 | MINOR | open: the case drawing PDFs are not byte-deterministic (T-28). `production-check` passes on the rendered drawings |
| PR-21 | MINOR | fixed: `firmware/zmk/tests/test_worxboard2_mirror.py` (T-29, a review fix of 2026-12-04, in `3b7e127`) |
| PR-22 | MINOR | accepted for rev C by the owner on 2026-12-04 (T-30): on the left board C5 to U2 pin 4 is 24.4 mm of GND copper (rev B 15.1 mm, gate 30 mm). The fix re-routes both halves (deviation REVC-12) |

## Crystal candidates (T-07, for D-2)

Read on 2026-11-27 from LCSC's product API (parameters) and JLC's component API (library, stock),
the same endpoints `tests/integration/stock.py` uses. The filter is 12 MHz, SMD3225-4P, CL ≤ 12 pF
and ESR ≤ 50 Ω. Load caps ≈ 2 × (CL − about 3 pF stray).

| LCSC | Part | CL | ESR | JLC | JLC stock | Caps | Verdict |
|---|---|---|---|---|---|---|---|
| [C20625731](https://jlcpcb.com/partdetail/AbraconLlc-ABM8_272T3/C20625731) | Abracon ABM8-272-T3 | 10 pF | 50 Ω | extended | 6 264 | ~15 pF | **meets both limits.** The crystal of Raspberry Pi's RP2040 reference design |
| [C5182759](https://jlcpcb.com/partdetail/C5182759) | Yajingxin TX322512M4FBCE2T | 12 pF | 60 Ω | extended | 2 458 | ~18 pF | ESR 10 Ω over: second choice |
| [C845582](https://jlcpcb.com/partdetail/C845582) | NDK NX3225GA-12.000MHz-EXS00A | 12 pF | not listed | extended | 4 810 | ~18 pF | read the datasheet's ESR first |
| [C2875246](https://jlcpcb.com/partdetail/C2875246) | JSCJ CJ13-120001210B20 | 12 pF | not listed | extended | 7 045 | ~18 pF | read the datasheet's ESR first |
| [C50430](https://jlcpcb.com/partdetail/C50430) | YXC X322512MMB4SI | 10 pF | 80 Ω | extended | 8 353 | ~15 pF | ESR as high as the current part |
| C49304726 (current) | YXC XL2EL89CRI-111YLC-12M | 18 pF | 80 Ω | extended | **1 753** | 27 pF | stock down from 13 833 on 2026-11-04 |
| C9002 (documented fallback) | YXC X322512MSB4SI | 20 pF | 80 Ω | basic | 494 953 | ~33 pF | the worst margin of the list |

Rejected for stock under 50 or high ESR: C596905, C276421, C1986854 (ESR 120 Ω), C5765982 (13 in stock),
C1986039, C2650486, C5835798, C6525564 (0 in stock), C518157 (no ESR listed, 707 in stock).

If D-2 is (b), T-09 uses C20625731 with C6/C7 at 15 pF. Check the cap value against the RP2040
hardware design guide's minimal design, and add JLC's footprint record of the part to `jlc_footprints.json`.

## Owner decisions (2026-11-27, T-06)

- D-1 = (a). Keep the LED pads. Ask JLC about the joint at file confirmation, and order spares.
- D-2 = (b). Swap the crystal to C20625731 (ABM8-272-T3) before ordering.
- D-3 = no batch. The copper fixes wait for rev C, since D-1 keeps the copper.
- D-4 = keep `RGB_TOG` (revised 2026-11-28, after PR-10 was withdrawn). Suspend stays as it is, with a doc note.

## Rev C defaults (confirmed by the owner on 2026-12-04)

The owner asked for rotary encoders in place of the End and PgDn keys. D-5 to D-19 in
[`PLANS.md`](PLANS.md#rev-c-defaults-d-5-to-d-19-chosen-by-the-agent-confirmed-by-the-owner) are the
agent's defaults for that request. **The owner confirmed all of them on 2026-12-04, with no
revision**, and accepted the four departures of the routed boards in REVC-12, PR-22 among them (T-30).

## Waiting on owner

1. **The fab, JLC or PCBWay, at file confirmation** (T-12, REVC-11): does it solder the encoder
   with an iron or on a wave; can it handle and pack a part 24.5 mm high; it must not wash the
   boards.
2. **The knobs.** Buy two that meet the limits in
   [`docs/shopping-list.md`](docs/shopping-list.md#encoder-knobs): 6 mm D shaft, at most 18 mm wide,
   bottom at least 13.5 mm above the PCB.
3. **Bring-up, on the first boards** (T-14, [`docs/bringup.md`](docs/bringup.md)): the direction of
   both knobs, one action per detent, and the click.

## Log

- 2026-11-26. Phase 0 done at `b3728c9`: four independent reviews (electrical, layout, firmware,
  mechanical and order packages) and datasheet checks of the SK6812MINI-E, SY6280AAC and
  SN74LV1T34. No BLOCKER in the board. 19 findings and one rejected proposal recorded in PLANS.md.
  GOALS.md, PLANS.md and STATUS.md added.
- 2026-11-27. T-01 done on `prod/T-01`: rev B values for F1 and R11/R12 across the README and docs,
  rev A records labelled, rev B placement proofs in the README, PR-12 note in `electrical.md`.
  `layout.json` changed only in two GPIO notes, which the PCB seed (`place.layout_seed`) does not read.
- 2026-11-27. T-02 done on `prod/T-02`: the HanElectricity drawings of all four LCSC switches show
  a transparent top cover and a south slot (9.40 × 2.70 mm) over the LED. Cited in `shopping-list.md`.
- 2026-11-27. T-03 done on `prod/T-03`: `tests/integration/test_datasheet_pins.py` holds U3–U7 and the
  37 LEDs per half to their datasheet pin tables (pages cited), checks the LED data direction and
  the chain head at R16, and proves itself on two mutated copies. The table lives in the test, not
  a JSON file: it has one reader. 14 tests, all pass.
- 2026-11-27. T-04 done on `prod/T-04`: `fw_check.py` computes T0H/T1H/T0L/T1L from `bit-waveform` and
  `frequency` and fails outside the SK6812MINI-E window; both board DTS comments cite it. Passes on
  the Phase 0 left and right builds; 5 new test cases.
- 2026-11-27. T-05 done on `prod/T-05`: `docs/bringup.md`, six stages (inspection, first power with 20
  cold starts, firmware and split, LEDs and VLED with the current at the cap, displays and long runs,
  fit), a results table per half, and a coverage table that maps every item of verification.md's
  "Not verified" list, PR-04 and PR-19 to its steps. Linked from verification.md.
- 2026-11-27. T-07 done on `prod/T-07`: 17 crystals checked. Only C20625731 (ABM8-272-T3) meets
  CL ≤ 12 pF and ESR ≤ 50 Ω. Phase 1 is complete; Checkpoint 1 asks D-1 to D-4.
- 2026-11-27. Checkpoint 1: the owner answered D-1 (a), D-2 (b), D-3 no batch, D-4 explicit on/off.
- 2026-11-28. PR-10 withdrawn: ZMK's central relays the toggle as an absolute on/off
  (`behavior_rgb_underglow.c:146`). The owner revised D-4 to keep the toggle. T-11 done on `prod/T-11`:
  the pre-enumeration and suspend current note in `firmware.md` (PR-11).
- 2026-11-28. T-08 done on `prod/T-08`: the JLC remark (panel and bare board) asks to confirm the
  reverse-mount LED joint and to route the cutouts with a cutter of 1.0 mm or less. Both packages were
  regenerated; only the READMEs and order zips changed, and the left rebuild is byte-identical.
  The PCBWay remark (200 characters) is unchanged.
- 2026-11-28. T-09 done on `prod/T-09`: Y1 is C20625731 (ABM8-272-T3), C6/C7 are 15 pF C1548, as in
  the RP2040 hardware design guide §2.3 (REVB-10). The new schematic reseeds placement, so both
  boards were rebuilt from scratch and **re-routed**: DRC 0/0/0, `checks.py` 15/15, netcmp, CPL
  201/201, `jlc_check` 12/12, fit check 0 mm³. The first rebuild crashed in `checks.py` `GndRaster`:
  the router laid a GND track on In2, a layer the raster did not model. The raster now leaves In2
  out, which can only undercount GND copper. The deferred copper findings still hold on the new
  copper: left VBUS has 37 segments at 0.25 mm (PR-05), and there are 36/47 dangling locked vias (PR-06).
- 2026-11-28. PRs #3–#11 merged into `main`, all CI green, the from-scratch `rebuild` included
  (run 46086387269). Released as `v0.3.0-revB` (owner's choice: the revision letter stays B,
  since no rev B board was ever ordered).
- 2026-12-04. Rev C started at the owner's request: rotary encoders in place of the End and PgDn
  keys, thumb key T3 of both halves. It runs in one working tree on `feat/revc-encoders` (from
  `c41549c`), not as one PR per task. Nothing is committed and no CI has run. D-5 to D-19 are the
  agent's defaults; the owner has not confirmed them. A design review before routing changed three
  of them: the lug slots (D-14), the pull-ups (D-9) and the T3 diode position (D-19, new). Done
  locally: T-19 layout (`pytest layout` 52 passed, `layout.export --check` clean), T-20 case
  (`case-tests` 14 passed, `just model`, `corners`, `production-check`; the fit check has only read
  the rev B board STEPs so far), T-21 firmware (6 of 6 rows build, `fw-check` on both core rows, 24
  gate tests). Open: T-22 (both boards are being re-routed), T-23 order packages, T-24 integration
  tests, T-25 docs and site (the hand-written docs are written; the generated docs and every number
  that depends on the boards wait), T-26 review. New findings PR-20 and PR-21. The deferred
  findings PR-05, -06, -07, -14 and -16 are not in rev C (D-8, T-27).
- 2026-12-04. T-22, T-23 and T-24 done locally. Both boards re-routed in full with the rev B seeds
  (right 1107 s, left 1743 s): ERC 0, `netcmp.py` 12 passed, DRC 0 / 0 / 0, `checks.py` 16 passed,
  and a from-scratch rebuild in a scratch copy wrote the same boards. 56 parts on the top and 145 on the bottom per
  half (rev B 53 / 148). Order packages: `cpl_check` 201 of 201, `jlc_check` 12 passed, the
  plated-slot rule of `jlc_check.py facts` passed in stage P, `just pcb-production-check` with no
  difference, 20 placement drawings. `just fitcheck` on the rev C STEPs: 317 bodies, 0.0000 mm³.
  Tests: 294 passed (204 integration, 52 layout, 14 case, 24 firmware). Deviation REVC-12 records
  the results and three departures for the owner. The docs carry the results; the viewer images
  show rev C. Nothing is committed, no CI has run, and the review (T-26) is next.
- 2026-12-04. T-26, all but the hand-written docs, done locally: eight fresh-context reviewers
  found no BLOCKER and no MAJOR. Of 29 findings, 23 are fixed, 1 is accepted (PR-22, the left
  flash GND path) and 5 are skipped with a reason; deviation REVC-12 gives each outcome. The fixes
  closed PR-21 (T-29) and changed no board: both sha256 unchanged, `just pcb-sch-all` ERC 0 and
  12 passed, `just pcb-drc` 0 / 0 / 0 and 16 passed per half. Stage P again: `cpl_check` 201 of
  201, `jlc_check` 12 passed, `just pcb-production-check` with no difference; only the order
  READMEs changed (Board cleaning rows, the `cpl_check` note for the encoder pins). Tests: 333 and
  67 subtests passed (242 integration, 52 layout, 14 case, 25 firmware). `just model` passes with
  the knob limits gated. `just docs-check` passes. Nothing is committed and no CI has run.
- 2026-12-04. T-26 and T-25 done locally. Two fresh-context reviewers read the hand-written docs
  (orders and records, builder guides): 21 findings, 3 major, 11 minor and 7 nit, each with an
  outcome: 19 fixed in the docs, and 2 generator texts fixed: `package.py` called 31 main-block LED
  caps thumb parts in the order README, and `cpl_svg.py` now labels the encoder's pins A C B D E as
  checked by position only in its drawing. The README now keeps PR-02 open for rev B,
  as this file does, gives the case model's 348 g per half, and asks for firmware from the commit
  the boards were ordered from, as bring-up step 3.1 does. `just docs-check` is clean and
  `just site` exited 0. Nothing is committed and no CI has run.
- 2026-12-04. At the owner's request, rev C went to `main` without a PR: `1d5f285` (the JLC
  footprint fetcher sends `mpn.py`'s generic User-Agent) and `3b7e127` (rev C). Before the push,
  locally: `just layout-check`; the firmware workflow's checks; `just corners`, `just renders` (all
  11 case renders byte-identical), `just order` and `just production-check`; `just pcb-fab` and
  `just pcb-render-check` on both halves (0 pixels differ). CI on `3b7e127` is green: `layout` (52
  layout tests; 158 integration tests passed, 84 skipped by design without fab and firmware
  outputs), `firmware` (six builds), `case`, and `pcb` with both from-scratch rebuilds, both order
  packages, the DRC and render jobs, the CPL drawings and the fit check.
- 2026-12-04. At the owner's request, the microsite was redesigned and went to `main` without a
  PR: `e15230a` (three texts still said that no CI had run on rev C), `ee4481c` (the redesign:
  studio renders of the model over Grok Imagine backdrops), `e76a393` and `7b11ca7` (two older
  page bugs: the page scrolled sideways on phones, and a focused swatch showed no ring). No layout,
  PCB, case or firmware input changed. Before the push, locally: a second full `just site-renders`
  wrote all 55 pictures byte for byte the same, 245 integration tests passed with none skipped,
  and `just docs-check` was clean. CI on `7b11ca7` is green: `layout` (52 layout tests; 161
  integration tests passed, 84 skipped by design), `firmware`, `case`, and `pcb` with both
  from-scratch rebuilds (runs 47409362487, 47409362389, 47409362592, 47409362465).
- 2026-12-04. T-30 done: the owner confirmed D-5 to D-19 and the four departures of REVC-12, PR-22
  among them, with no revision, and asked for the release with a PCBWay PCBA package and its
  guide. Before the release, every local gate ran again on `2bcf49a` and passed, 34 of 34, with a
  clean tree (245 integration tests passed, none skipped). `release.py` adds the asset
  `worxboard-<version>-pcbway-pcba.zip` (both halves' PCBWay uploads and `GUIDE.md`, the PCBWay
  guide with its links pointing into the zip); `docs/ordering-pcbway.md` gets "Get the files".
  Released as the pre-release `v0.4.0-revC`.
- 2026-12-05. CI on the release commit `6da193f` is green: `layout`, `firmware`, `case`, and
  `pcb` with both from-scratch rebuilds (runs 47428185666, 47428185782, 47428185703,
  47428185758). The tag `v0.4.0-revC` ran all five workflows green; its release run 47434747638
  passed 248 integration tests with none skipped and published the pre-release with 15 assets.
  The downloaded assets match `SHA256SUMS.txt`, and every file of
  `worxboard-v0.4.0-revC-pcbway-pcba.zip` but `GUIDE.md` equals the committed one byte for byte.
