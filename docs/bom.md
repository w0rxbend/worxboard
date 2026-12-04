# Bill of materials

Rev C: spec §7 with the rev B and rev C changes ([deviations.md](deviations.md)). JLCPCB buys and
fits every part in the first table, on both sides, the display socket J3 and the rotary encoder
ENC135 included: you solder nothing on the PCB. For an order, the files in
[`pcb/production/<side>/`](../pcb/production/) (`bom.csv`, `cpl.csv`) are the authority: see
[ordering-jlcpcb.md](ordering-jlcpcb.md). The tables below are generated from the same source
(`pcb/scripts/design.py`) and checked against both committed boards by `just docs-gen`. What you
buy yourself (switches, keycaps, displays, cables, screws) is in [shopping-list.md](shopping-list.md).

**Status key**

| Flag | Meaning |
|---|---|
| **[C]** | Verified from the Corne v4.1 JLC BOM ([foostan/crkbd](https://github.com/foostan/crkbd)) |
| **[J]** | Verified against JLC's own part record (library type, stock, assembly process) and its footprint (`pcb/scripts/cpl_check.py`) |
| G1, G2 | The part is what the display gate G1 or the TRRS jack gate G2 checks |

The spec's **[G3]** flags are gone: every one of those lines passed gate G3
([verification.md](verification.md#g3-parts-stock-and-track-width)).

## Per half, assembled by JLCPCB

Both halves have the same parts and references. The only difference between the two PCBs is the
TRRS TX/RX crossover in the netlist (R11/R12). Matrix parts are numbered per key: socket `SK<n>`
and diode `D<n>`, n = 101…137 in [matrix.md](matrix.md#sockets-and-diodes) order. Since rev C thumb
key T3 (n = 135) has the encoder `ENC135` in place of the socket SK135; its diode D135 stays.

<!-- BEGIN GENERATED: bom_assembled (site/gen_docs.py from pcb/scripts/design.py; run `just docs-gen`) -->
| Designators | Qty | Part | LCSC | Footprint | Side | Status | Extended |
|---|---|---|---|---|---|---|---|
| U1 | 1 | RP2040 microcontroller | [C2040](https://jlcpcb.com/partdetail/C2040) | `QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm` | top | [C] | yes |
| U2 | 1 | W25Q128JVSIQ, 16 MB QSPI flash | [C97521](https://jlcpcb.com/partdetail/C97521) | `SOIC-8_5.3x5.3mm_P1.27mm` | top | [J] |  |
| C5, C8–C17, C22, C101–C136 | 48 | 100 nF 0402 | [C1525](https://jlcpcb.com/partdetail/C1525) | `C_0402_1005Metric` | top 12, **bottom** 36 | [C] |  |
| Y1 | 1 | 12 MHz crystal, CL 10 pF, ESR 50 Ω, 3225 (Abracon ABM8-272-T3; REVB-10: was YXC C49304726) | [C20625731](https://jlcpcb.com/partdetail/C20625731) | `Crystal_SMD_3225-4Pin_3.2x2.5mm` | top | [J] | yes |
| R7, R9 | 2 | 1 kΩ 0402 | [C11702](https://jlcpcb.com/partdetail/C11702) | `R_0402_1005Metric` | top | [C] |  |
| C6, C7 | 2 | 15 pF 0402 C0G (crystal load; REVB-10: was 27 pF) | [C1548](https://jlcpcb.com/partdetail/C1548) | `C_0402_1005Metric` | top | [J] |  |
| R5, R6, R8, R10, R13, R15, R17, R18 | 8 | 10 kΩ 0402 | [C25744](https://jlcpcb.com/partdetail/C25744) | `R_0402_1005Metric` | top | [C] |  |
| SW1 | 1 | TS-1088R-02026 tact switch (BOOT) | [C455280](https://jlcpcb.com/partdetail/C455280) | `SW_SPST_TS-1088-xR020` | top | [C] | yes |
| SW2 | 1 | TS-1088R-02026 tact switch (RESET) | [C455280](https://jlcpcb.com/partdetail/C455280) | `SW_SPST_TS-1088-xR020` | top | [C] | yes |
| C4, C18, C19 | 3 | 1 µF 0402 | [C52923](https://jlcpcb.com/partdetail/C52923) | `C_0402_1005Metric` | top | [C] |  |
| J1 | 1 | HRO TYPE-C-31-M-12, USB-C 16P | [C165948](https://jlcpcb.com/partdetail/C165948) | `USB_C_Receptacle_HRO_TYPE-C-31-M-12` | top | [J] | yes |
| R1, R2 | 2 | 5.1 kΩ 0402 | [C25905](https://jlcpcb.com/partdetail/C25905) | `R_0402_1005Metric` | top | [C] |  |
| R3, R4 | 2 | 27 Ω 0402 | [C2909343](https://jlcpcb.com/partdetail/C2909343) | `R_0402_1005Metric` | top | [C] | yes |
| U4, U5 | 2 | USBLC6-2SC6 ESD array (USB, TRRS) | [C7519](https://jlcpcb.com/partdetail/C7519) | `SOT-23-6` | top | [J] | yes |
| D1 | 1 | B5819W, 1 A Schottky | [C8598](https://jlcpcb.com/partdetail/C8598) | `D_SOD-123` | top | [J] |  |
| C1–C3, C20, C21 | 5 | 10 µF 0603, 10 V X5R (rev B: was 0402 6.3 V) | [C19702](https://jlcpcb.com/partdetail/C19702) | `C_0603_1608Metric` | top | [J] |  |
| U3 | 1 | AP2112K-3.3TRG1, 600 mA LDO | [C51118](https://jlcpcb.com/partdetail/C51118) | `SOT-23-5` | top | [J] | yes |
| F1 | 1 | nSMD050-24V PTC, 500 mA hold, 24 V (REVB-9: was nSMD025-24V) | [C70076](https://jlcpcb.com/partdetail/C70076) | `Fuse_1206_3216Metric` | top | [J] | yes |
| J2 | 1 | PJ-320D-4A TRRS jack, SMD | [C95562](https://jlcpcb.com/partdetail/C95562) | `Jack_3.5mm_PJ320D_Horizontal` | top | [J], G2 | yes |
| R11, R12, R16 | 3 | 470 Ω 0402 (LED data and UART series) | [C25117](https://jlcpcb.com/partdetail/C25117) | `R_0402_1005Metric` | top | [J] |  |
| J3 | 1 | 1×5 2.54 mm female socket, 5.0 mm, **THT** (display, G1) | [C27985230](https://jlcpcb.com/partdetail/C27985230) | `PinSocket_1x05_P2.54mm_Vertical_H5.0mm` | top | [J], G1 | yes |
| U6 | 1 | SY6280AAC VLED load switch, 0.45 A limit (rev B) | [C55136](https://jlcpcb.com/partdetail/C55136) | `SOT-23-5` | top | [J] | yes |
| R14 | 1 | 15 kΩ 0402 (U6 current limit) | [C25756](https://jlcpcb.com/partdetail/C25756) | `R_0402_1005Metric` | top | [J] |  |
| U7 | 1 | SN74LV1T34DBVR 3.3 V -> VLED data buffer (rev B) | [C100024](https://jlcpcb.com/partdetail/C100024) | `SOT-23-5` | top | [J] | yes |
| LED101–LED136 | 36 | SK6812MINI-E RGB LED, reverse mount through a PCB cutout (rev B) | [C5149201](https://jlcpcb.com/partdetail/C5149201) | `LED_SK6812MINI-E_ReverseMount` | **bottom** | [J] | yes |
| SK101–SK134, SK136, SK137 | 36 | MX hot-swap socket CPG151101S11-16 (HanElectricity) | [C41430893](https://jlcpcb.com/partdetail/C41430893) | `SW_MX_Hotswap_Kailh` | **bottom** | [J] | yes |
| D101–D137 | 37 | 1N4148W switching diode | [C81598](https://jlcpcb.com/partdetail/C81598) | `D_SOD-123` | **bottom** | [J] |  |
| ENC135 | 1 | Alps Alpine EC11E15244B2 rotary encoder with push switch, 20 mm D shaft, **THT** (rev C; second source EC11E15244G1, C370970) | [C470754](https://jlcpcb.com/partdetail/C470754) | `RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm` | top | [J] | yes |

28 BOM lines, 201 parts per half, 145 of them on the bottom side.
<!-- END GENERATED: bom_assembled -->

- **Stock.** Check it on the day you order: `just pcb-stock left 5` (both halves draw on the same
  stock). On 2026-11-04 at 05:17 UTC every rev A line passed for 5 assembled boards per half. The
  thinnest were C95562 (5 513), C27985230 (6 294), C51118 (12 075) and C49304726 (13 833). The lines
  rev B adds or changes (C5149201, C55136, C100024, C19702, C70076, C25117) have not been
  stock-checked yet, and neither has rev C's encoder C470754 (JLC had 3 839 on 2026-12-04).
  Alternates are in
  [ordering-jlcpcb.md](ordering-jlcpcb.md#if-a-part-is-out-of-stock).
- **Replaced parts.** The discontinued Kailh socket C2803348, the flash C113767 and the low-stock
  crystal C91749 were replaced by C41430893, C97521 and C49304726 (deviation ELEC-1). `stock.py` and
  `netcmp.py` fail if one of the retired numbers comes back.
- **J3** and, since rev C, the encoder **ENC135** are the two through-hole parts. J3 is a 5.0 mm
  socket that JLC hand-solders (ELEC-3). A stock nice!view plugs into it on its own header. ENC135
  is an Alps EC11E15244B2 with five pins and two mounting lugs (C470754; second source C370970,
  deviation REVC-2).
- **F1** is the nSMD050-24V, 500 mA hold (C70076, deviation REVB-9). Rev A used WS2's choice for the
  spec's "PTC 1206, 250 mA hold", C70069 (deviation WS2a-4).
- **Placement.** `cpl.csv` carries a JLC correction for U1, U2, U3–U7, J1, J2, J3, the
  sockets and, since rev C, the encoder (`pcb/scripts/jlc_rotations.csv`, U7 per part, REVB-1). `cpl_check.py` proved every placement
  against JLC's own footprint of the part: 201 of 201 per half (PKG-2). The table is in
  [ordering-jlcpcb.md](ordering-jlcpcb.md#how-the-package-is-made-and-checked). JLC's preview draws its
  own footprint of each part. Check it as
  [ordering-jlcpcb.md](ordering-jlcpcb.md#placement-preview-checklist) describes, because JLC does not
  document its bottom-side convention.

## Not in the JLC BOM or placement file

These footprints are copper or holes only. They are marked "exclude from BOM / position files" on
the boards, and stage D fails if one of them reaches `bom.csv` or `cpl.csv` (`netcmp.py --board`,
deviation ELEC-6).

<!-- BEGIN GENERATED: bom_excluded (site/gen_docs.py from the committed boards; run `just docs-gen`) -->
| Designators | Qty | What | Why |
|---|---|---|---|
| JP1 | 1 | solder jumper VSYS → F1 → VLINK, bridged | copper only; cut it for split-powered mode |
| TP1–TP3, TP8–TP11 | 7 | Ø1.0 mm test pads: TP1 `DISP_DC`, TP2 `DISP_RST`, TP3 `DISP_BL`, TP8 `SWCLK`, TP9 `SWDIO`, TP10 `GND`, TP11 `TRRS_DET` | copper only |
| H1–H8 | 8 | M2.5 mounting holes, NPTH Ø2.7 | drilled |
| STAB_T4, STAB_T5 | 2 | 2u stabiliser holes (board-only footprint, no symbol) | drilled |
<!-- END GENERATED: bom_excluded -->

## JLC fees

In Standard PCBA, the only kind that places both sides, JLC charges the same $1.53 loading fee for
every unique part, **basic or extended** (price page, updated 2026-10-22). The "Extended" column
above therefore does not change the price of this board. JLC's $3.07 extended-part fee applies to
Economic PCBA only. The left and right boards are two designs, so each pays its own setup, stencil
and loading fees. The full estimate is in [ordering-jlcpcb.md](ordering-jlcpcb.md#cost-estimate).

## Gates

The gates of spec §7 blocked **ordering**. G1 and G2 pass. G3 passed for rev A; for rev B its stock
check stays open until the order day. The evidence is in [verification.md](verification.md); this
table is its summary. For rev C the gates ran again on the rev C boards and order packages,
locally on 2026-12-04 and then in CI on commit `3b7e127` ([rev C results](verification.md#rev-c-results)):
G1's J3 check passed in stages C and D, `just model` passed, and the fit check reported 0 mm³ on
both halves. Rev C's stock check, too, stays open until the order day.

| Gate | What is checked | Result |
|---|---|---|
| **G1** | nice!view size and pin order, which end pin 1 is, the module and viewing area against the pocket and window, and the stack height | **PASS**: J3 pin 1 (MOSI) at the module's pin 1 on both halves, a gate in stages C and D; the header row at y 39.925; the glass ≤ 9.75 mm above the PCB under a pocket ceiling at 10.0 mm; fit check 0 mm³ |
| **G2** | PJ-320D height, the pad map against the drawing, and the body against the case | **PASS**: 5.0 mm tall, pad map as drawn, the 14.1 × 6.1 mm body relieved in the case with ≥ 0.38 mm at its corners, a gate in `just model`; fit check 0 mm³ |
| **G3** | Every LCSC number and its stock, the PTC choice, JLC's layer rules, and the placement file | **Rev C: stock open** until the order day (C470754: 3 839 on 2026-12-04); 201 of 201 placements proven against JLC's footprints and `jlc_check` 12 passed per half, locally ([rev C results](verification.md#rev-c-results)). **Rev B: stock open** until the order day; 201 of 201 placements proven against JLC's footprints ([rev B results](verification.md#rev-b-results)). Rev A: **PASS**, 21 of 21 lines in stock on 2026-11-04, 0.127 mm track rule against JLC's 2-layer 0.10, 119 of 119 placements |

What only a built board can confirm is listed under
[not verified on hardware](verification.md#not-verified-until-a-board-is-built). On the order day,
re-run the stock check (`just pcb-stock left 5`).
