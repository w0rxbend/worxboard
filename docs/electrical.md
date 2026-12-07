# Electrical design

Rev C: spec §2–§9, the rev B changes in [deviations REVB](deviations.md#revb-rev-b-per-key-rgb-display-setback-and-review-fixes-layout-pcb-firmware-case-docs) and the rev C encoder in
[deviations REVC](deviations.md#revc-rev-c-a-rotary-encoder-with-push-switch-at-thumb-key-t3-layout-pcb-firmware-case-docs), as built in the rev C boards (`pcb/left/`, `pcb/right/`; routed on 2026-12-04, REVC-12). Pin-level
tables are generated: [pinout.md](pinout.md) (GPIOs, TRRS, J3, part positions) and
[matrix.md](matrix.md) (key matrix, sockets and diodes). Parts are in [bom.md](bom.md).

## Architecture

```
                LEFT half (ZMK central)                         RIGHT half (ZMK peripheral)
 host ──USB-C──► VBUS ─D1─► VSYS ─U3─► 3V3 ─► RP2040 ─┐   ┌─ RP2040 ◄─ 3V3 ◄─U3─ VSYS ◄─D1─ VBUS ◄──USB-C (power/flash)
                          │                 │ UART0  │   │ UART0 │                 │
                          JP1─F1─► VLINK ═══╪════════╪═══╪═══════╪═════ VLINK ◄─F1─JP1
                                   TRRS  Ring2 ══════════ Ring2  TRRS
                                         Tip  (TX)  ════  Tip  (RX)
                                         Ring1(RX)  ════  Ring1(TX)
                                         Sleeve GND ════  Sleeve GND
   37-position 6×7 diode matrix (col2row): 36 MX sockets and the push switch of the encoder at thumb key T3
   encoder phases on GP24 / GP25 · nice!view LCD on PIO1-SPI · 36 SK6812MINI-E per-key RGB on PIO0
   (GP22 → U7 buffer → LED101…LED136, VLED from VSYS through U6, enabled by GP23) · BOOT + RESET · SWD pads
   (same on both halves)
```

- **One RP2040 per half**, on the PCB (QFN-56), with the Corne v4.1 support circuit: W25Q128 QSPI
  flash, 12 MHz crystal, AP2112K 3.3 V LDO. JLCPCB fits every part, on both sides
  ([ordering-jlcpcb.md](ordering-jlcpcb.md)).
- **Wired split**: ZMK `zmk,wired-split` on hardware UART0 (GP0 TX, GP1 RX), full duplex at
  115 200 baud. The TX/RX crossover is in the PCB netlist, so the firmware pinctrl is the same on
  both halves.
- **Host on the left.** The left half is the central. The right USB-C gives power and UF2 flashing.
- **Two PCBs from one script**: `worxboard-left` and `worxboard-right`, 4-layer, 1.6 mm, ENIG. They
  have the same parts and references and share one matrix netlist; only R11/R12 (the TRRS data
  lines) differ.

## Reference designators

The same on both halves (deviations WS2a-1, WS2a-2):

| Function | References |
|---|---|
| RP2040, flash, crystal | U1, U2, Y1 (load caps C6/C7, XOUT series R7) |
| USB-C, ESD, CC and series resistors | J1, U4, R1/R2 (5.1 kΩ CC1/CC2), R3/R4 (27 Ω D+/D−) |
| Power: Schottky, LDO, bulk caps | D1, U3, C1 (VSYS, at D1 and U3), C2 (VSYS, at U4's reference pin), C3/C4 (3V3); C1–C3 are 10 µF 0603 10 V (rev B) |
| Cable power: jumper, polyfuse | JP1, F1 |
| VBUS sense divider | R5, R6 |
| Decoupling | C5 (flash), C8–C15 (3V3 pins), C16/C17 (DVDD), C18/C19 (VREG_VIN/VOUT) |
| BOOT and RESET | SW1 (BOOT) with R9 1 kΩ and R8 10k QSPI_SS pull-up; SW2 (RESET) with R10 10k RUN pull-up |
| TRRS jack, ESD, series resistors, RX pull-up | J2, U5, R11/R12 (470 Ω), R13 (10k) |
| Display socket | J3 (1×5 2.54 mm, 5.0 mm THT socket C27985230, fitted by JLC) |
| Per-key RGB (rev B) | U6 SY6280AAC VLED switch (R14 15k ISET, R15 10k EN pull-down, C21 10 µF in, C20 10 µF out), U7 SN74LV1T34 data buffer (C22 100 nF, R16 470 Ω out), LED101–LED136 SK6812MINI-E with C101–C136 100 nF (36 of each since rev C; rev B had 37) |
| Rotary encoder (rev C) | ENC135 Alps EC11E15244B2 with push switch (C470754, through-hole, fitted by JLC) at thumb key T3; R17/R18 10k pull-ups on `ENC_A`/`ENC_B` |
| Test pads | TP1–TP3 display DC/RST/BL, TP8 SWCLK, TP9 SWDIO, TP10 GND, TP11 TRRS_DET (rev A's TP4/TP5 on GP22/GP23 became the RGB lines; rev B's TP6/TP7 on GP24/GP25 became the encoder phases) |
| Key matrix | SK101–SK137 sockets without SK135 (36), D101–D137 diodes (37), and the push switch of ENC135 where SK135 was ([matrix.md](matrix.md#sockets-and-diodes)) |
| Mounting holes, stabiliser holes | H1–H8, STAB_T4/STAB_T5 |

## Power path

The same on each half:

```
USB-C VBUS ──┬── R5 10k ─┬─ GP26 (VBUS_SENSE) ── R6 10k ── GND
             └── D1 B5819W (1 A Schottky, SOD-123) ──► VSYS (~4.6 V)
VSYS ── C1 10 µF ── GND                        (at D1 and U3's input)
VSYS ── U4 USBLC6-2SC6 VBUS pin (USB ESD clamp reference) ── C2 10 µF ── GND   (C2 at the pin)
VSYS ── U3 AP2112K-3.3 (EN tied to VIN) ──► 3V3 (RP2040, flash, display)   C3 10 µF + C4 1 µF out
VSYS ── JP1 SolderJumper_2_Bridged ── F1 PTC 1206, 500 mA hold ──► VLINK ── TRRS Ring2
VLINK ── U5 USBLC6-2SC6 VBUS pin (TRRS ESD; IO1 = TRRS_A, IO2 = TRRS_B)
VSYS ── C21 10 µF ── U6 SY6280AAC (EN = GP23, R15 10k to GND; ISET R14 15k: 0.45 A) ──► VLED   C20 10 µF
VLED ── U7 SN74LV1T34 VCC (C22 100 nF), every LED VDD (each with its own 100 nF, C101–C136)
```

- **Two hosts at once are safe.** Each VBUS reaches VSYS only through its own D1. The cable joins
  the two VSYS nets *after* both diodes, so no host is ever back-fed; the higher VBUS supplies both
  halves.
- **One cable is enough.** The far half's current crosses **two** F1 in series (the near F1, the
  cable, the far F1). VSYS on the host half is about 4.6 V at a 5.0 V port (D1 drops about 0.4 V). At
  the full load of a half, about 177–191 mA with rev C's 36 LEDs (full white at the 8 % cap), the two fuses drop an
  estimated 0.06–0.29 V and the cable and contacts about 0.1 V more, so the far half sees about
  4.2–4.4 V, and about 4.0–4.2 V at a 4.75 V port: above the LEDs' 3.7 V minimum. With the LEDs off
  (about 30 mA) it is close to 4.5 V. The AP2112K dropout is about 250 mV, which leaves margin;
  1117-type regulators (about 1 V dropout) would not. The fuse resistance behind these numbers is an
  estimate (deviation REVB-9): measure VSYS on the cable-fed half at full white on the first boards.
- **JP1** (bridged by default) joins VSYS to the cable. It sits on the top side in the back strip,
  next to F1 and the USB-C, under the case top. Cut it on **both** halves for split-powered mode,
  where each half needs its own USB-C ([build guide](buildguide_en.md#3-choose-the-power-mode-jp1)).
  In split-power mode, plug in both halves. If only one half has power, its TX high pushes about
  3 mA through R11 and R12 (2 × 470 Ω) into the unpowered RP2040's RX clamp diode, and that half's
  3V3 rises partway. This is an estimate, not a measurement. The pin's clamp takes it, but the
  unpowered half can start in an undefined state until its own USB-C is plugged in.
- **F1** (C70076, nSMD050-24V: 500 mA hold, 24 V; deviations WS2a-4, REVB-9) limits the current into
  VLINK. It protects against shorts while a plug is inserted, and its hold current equals the 500 mA
  contact rating in LCSC's listing of the PJ-320D-4A. Rev A and the first rev B drafts used the 250 mA
  nSMD025-24V (C70069): the rev B LED load of the far half was 78 % of its hold current and could drop
  up to about 1 V over the two fuses.
- **VBUS_SENSE** (GP26 / ADC0) sees VBUS through a 10k/10k divider, about 2.5 V. Rev A firmware does
  not use it; it is there for future host detection.
- **VBUS is a clean presence signal.** U4's clamp reference (its "VBUS" pin) is on **VSYS**, not
  on the connector's VBUS (deviation ELEC-2). VBUS reaches only J1, D1's anode and R5. With the
  reference on VBUS, the RP2040's 1.5 kΩ D+ pull-up forward-biased U4's I/O1-to-VBUS diode whenever a
  half ran from VLINK with its USB device enabled. J1's VBUS was then back-driven to about 2.5 V. Now,
  with no host, VBUS sits at D1's reverse leakage across R5 + R6, about 0.1 V. VSYS meets all four
  needs of a clamp reference:
  - it is at or above every I/O level whenever the I/Os can be driven;
  - it stays under the 5.25 V stand-off;
  - it carries 2 × 10 µF;
  - D1 blocks any path from it back to J1.

  `netcmp.py` fails if U4's reference leaves VSYS. C2 sits at U4's pin, 4.07 mm of copper away
  (BOARD-5, `checks.py`). The trade-off: U4's TVS no longer clamps the VBUS line itself. A positive
  surge goes through D1 into VSYS, where U4 and the bulk caps clamp it, and a negative one is
  blocked by D1.

### Review notes kept (rev B, deviations REVB-3)

- **C1–C3 are 10 µF 0603 10 V X5R** (CL10A106KP8NNNC, JLC basic C19702). Rev A's 0402 6.3 V part kept
  only about 2–3 µF at the ~5 V of VSYS (DC bias, an estimate): still above the AP2112K's 1 µF
  minimum, but with little margin. The 0603 10 V part keeps more.
- **Plug-in capacitance is above USB's nominal 10 µF.** Each half has 30 µF directly on VSYS: C1, C2
  and C21, U6's input cap, which is on VSYS and not behind the switch. The cable joins both halves'
  VSYS, so the host sees about 60 µF nominal (roughly 12–15 µF per half after DC bias; the far half's
  share charges through both polyfuses), plus what U3 charges behind it on each half. Almost every
  host tolerates this, and many split keyboards do the same. The LEDs' own 36 × 100 nF and C20 sit
  behind U6, which is off until the firmware enables it, and U6 limits that inrush to 0.45 A
  (deviation REVB-9 corrects the earlier 20 / 40 µF figures).
- **The firmware uses 4 MB of the 16 MB flash.** `worxboard.dtsi` declares 4 MB with the settings
  partition at 3.5 MB (an RP2040 board with 4 MB or more can run the same image); the other 12 MB go
  unused. That is safe.
- **RP2350 erratum E9.** The experimental RP2350A firmware target reads the matrix rows with internal
  pull-downs, which early RP2350 steppings get wrong (E9). A future RP2350 board must use the A4
  stepping, which fixes it; keep that requirement.

### Power and voltage review (rev C, 2026-12-07)

A summary of the rev C power design from this page and the findings in
[PLANS.md](../PLANS.md#findings). No figure here is new: each one is an estimate from this page or
a `checks.py` result on the routed boards, and none is a measurement yet.

**Verdict: no blocker in power or voltage.** Each half takes USB-C VBUS through D1 to VSYS (about
4.6 V) and the AP2112K to 3V3; its 250 mV dropout leaves margin where a 1117-type part would not.
Two hosts at once cannot back-feed each other, F1 limits the cable's power line to 500 mA hold, both
USB and TRRS have ESD clamps, U6 limits VLED to 0.45 A, and the 8 % brightness cap keeps a half at
about 177–191 mA at full white (about 355–385 mA from one port for both halves). Every RP2040 supply
pin is within 11.29 mm (left) / 11.41 mm (right) of copper of a cap, against the 12 mm gate.

**Margins to keep in mind:**

| Item | Figure | What to do |
|---|---|---|
| Cable-fed right half at full white ([power path](#power-path)) | about 4.2–4.4 V at a 5.0 V port, 4.0–4.2 V at 4.75 V; the LEDs need 3.7 V | Use a 5 V port. On a weak hub (4.4 V) it falls to about 3.6–3.8 V: use split-power mode (JP1 cut on both halves) |
| Left VBUS necked to 0.25 mm near J1 (PR-05, deferred to T-27) | worst case about 0.95 A against about 0.88 A for a 10 °C rise; normal load about 0.4 A | Nothing in normal use; fix with the deferred copper batch |
| Current before enumeration and plug-in capacitance (PR-11, [review notes](#review-notes-kept-rev-b-deviations-revb-3)) | about 105–135 mA against USB's 100 mA; about 60 µF against USB's nominal 10 µF | Documented; no host is known to enforce either |
| TRRS hot-plug and one-sided split power (PR-13, PR-12, [TRRS link](#trrs-link)) | a plug tip wipes the powered Ring2 spring; an unpowered half is fed about 3 mA through its RX clamp | Plug the TRRS cable in before USB. In split-power mode, power both halves |
| Flash GND path, left board (PR-22, accepted by the owner) | C5 to U2 pin 4 is 24.4 mm of GND copper, gate 30 mm (rev B 15.1 mm) | None for rev C; two locked GND vias in a later revision |

**Measure on the first boards** ([bringup.md](bringup.md), PR-19): VSYS and 3V3 at first power
(steps 2.2 and 2.3: 4.5–4.8 V and 3.23–3.37 V), VLED against VSYS (4.1), the current with the LEDs
off and at full white for both halves (4.8 and 4.9: about 60 mA and under 400 mA), and VSYS on the
cable-fed right half at full white (4.10: at least 4.0 V). F1's resistance behind the cable-fed
figures is a datasheet estimate (REVB-9); if 4.10 reads low, keep the 8 % cap or use split power.

## TRRS link

| Contact | Left PCB | Right PCB | Why |
|---|---|---|---|
| Tip | `TRRS_A` = UART_TX (GP0 via R11 470 Ω) | `TRRS_A` = UART_RX (GP1 via R11 470 Ω) | The tip wipes every spring while the plug slides in, so only data lines are on it; their 470 Ω protects the MCU pin |
| Ring1 | `TRRS_B` = UART_RX (via R12) | `TRRS_B` = UART_TX (via R12) | Crossed in the netlist; the firmware is identical |
| Ring2 | VLINK | VLINK | Next to the sleeve, so it can only touch the sleeve spring; that short is limited by F1 |
| Sleeve | GND | GND | |

- The 470 Ω series resistors (R11, R12) sit at the jack on both data lines, on the MCU side of U5; U5
  clamps the jack side. They limit the current into the MCU pin, not a hot-plug surge: a plug tip that
  wipes the powered Ring2 spring charges the far half through U5's steering diodes and both F1. So
  plug the TRRS cable into both jacks **before** USB.
- R13 pulls UART_RX up to 3V3 (10 kΩ) on the MCU side, so it idles high with no cable.
- **Levels:** a low is the far TX through 2 × 470 Ω against R13: 3.3 V × 940 / 10 940 = 0.28 V at the
  receiver, plus the ground shift of the LED return current in the sleeve (about 0.06–0.12 V), against
  the RP2040's 0.8 V maximum input-low level. With the 1 kΩ of rev A it was 0.55 V (deviation REVB-9).
  A high is 3.3 V.
- The jack is a PJ-320D-4A SMD part (C95562) on the top side, assembled by JLC. Its mouth is at the
  inner board edge in a local bump, centred at y 103.0, between the inner-column keys. Its body,
  14.1 × 6.1 × 5.0 mm, is relieved in the case by 0.75 mm all round, with 1.0 mm headroom (gate G2;
  CASE-9).
- Use a **straight** 4-pole cable. **Do not hot-plug it**: the silkscreen next to the jack says
  `DO NOT HOT-PLUG TRRS` and `HOST → LEFT` on both halves.

## USB-C

- HRO TYPE-C-31-M-12 (C165948) on both halves, centred at x 186.0 in the right frame (x 74.0 in the
  left frame), with its mouth flush with the back edge.
- CC1 and CC2 each have 5.1 kΩ to GND (R1, R2): the board is a USB sink and gets 5 V from any USB-C
  host.
- A6/B6 and A7/B7 are tied together, so either plug orientation works. 27 Ω series resistors (R3,
  R4) on D+ and D−. SBU is not connected; the shield goes to GND.
- U4 (USBLC6-2SC6) is within 5 mm of the receptacle.
- Full-speed USB (12 Mbps) does not need controlled impedance. The pair runs on the top side with
  0.25 mm tracks, over a B.Cu track keepout so the ground pour under it stays solid. As built
  (`checks.py`, U1 pin to J1 pin): left D+ 24.73 mm / D− 23.92 mm (skew 0.81 mm), right
  23.75 / 23.50 mm (skew 0.25 mm), inside the 25 mm and 1 mm limits. On the left half the keepout
  stops at U4, so B.Cu tracks may cross under the pair there for about 1 mm (deviation WS2b-7;
  harmless at full speed).

## MCU support circuit

Cloned from the Corne v4.1 production BOM, with these values:

- **Flash** U2 W25Q128JVSIQ, C5 100 nF decoupling, R8 10k pull-up on QSPI_SS.
- **Crystal** Y1 12 MHz 3225, Abracon ABM8-272-T3 (C20625731): CL 10 pF, ±30 ppm, ESR 50 Ω maximum,
  the RP2040 hardware design guide's and the Pico's crystal (REVB-10). It has 2 × 15 pF load
  capacitors (C6, C7) and R7, 1 kΩ in series on XOUT, as in the guide. The firmware still waits 64×
  longer than the Pico SDK default for it to start, which covers the fallback crystals (WS1-9). Its
  courtyard is within 3 mm of the XIN/XOUT pads (measured by `checks.py`, 2.93 mm on both halves).
  R7 sits beside the crystal, so XOUT runs about 5 mm without a via, and a B.Cu keepout over Y1
  keeps tracks and vias out from under it: both GND pours are solid there (deviation REVIEW-FIX-8).
- **Decoupling**: 100 nF for the six IOVDD pins, USB_VDD and ADC_AVDD (C8–C15) and both DVDD pins
  (C16, C17); 1 µF on VREG_VIN (C18) and VREG_VOUT (C19); DVDD is tied to VREG_VOUT (net `1V1`).
  Several supply pins are joined inside the QFN pad ring, so the caps sit at the five places where
  the supplies leave it, each joined to that exit and to its own GND via by locked copper
  (deviation REVIEW-FIX-2):

  | Exit | Caps | Pins served |
  |---|---|---|
  | North, pins 48/49 | C14, C15, C13, C10 | USB_VDD 48, IOVDD 49 |
  | East, pin 42 | C18 (1 µF), C11, C12 | IOVDD 42, ADC_AVDD 43, VREG_VIN 44; IOVDD 33 and 22 on the inner join |
  | West, pin 1 | C8, C9 | IOVDD 1; IOVDD 10 on the inner join |
  | Pin-50 fan end | C16, C19 (1 µF) | DVDD 50; VREG_VOUT 45 on the inner join |
  | Pin-23 fan end | C17 | DVDD 23 |

  `checks.py` measures the copper path from every supply pin to its nearest cap and from every cap
  to its nearest pin, and fails above 12 mm and 7 mm. As built: every pin is within 11.29 mm (left)
  and 11.41 mm (right) of a cap, the worst being IOVDD 22, and every cap within 5.93 / 5.82 mm of a
  pin.
- **Ground return** (BOARD-14, ORDER-4). U1's only GND pin is its exposed pad (EP). Locked 0.5 mm
  B.Cu spurs run from the pad's vias to every cap's GND via, or into a GND fill that meets them.
  TESTEN (pin 19, tied to GND) runs out on a locked 0.2 mm track to a via in the Y1 keepout's GND
  fill, which reaches the back edge. Where routing leaves U1's GND copper on a thin neck,
  `gnd_ties.py` adds locked GND ties until the gates below pass; on the rev C boards it adds none
  on either half ("U1 GND passes, no ties"). `checks.py` measures the shortest GND copper path on
  the outer layers and In1, 1.6 mm per via hop, and gates (as built on the rev C boards):
  - each cap's GND pad to the EP, at most 20 mm: 8.6–11.7 mm on both halves;
  - the EP to the In1 GND plane, at most 8 mm: 1.6 mm on both halves;
  - at least 2 separate links from the EP to the planes, each over copper about 0.4 mm wide or
    wider and at most 50 mm long: 6 on each half (24.7–25.3 mm on the left, 24.3–24.4 mm on the
    right);
  - U4 pin 2 to a J1 GND pad and C5 to U2 pin 4, at most 30 mm each: 7.9 and 24.4 mm on the left,
    8.9 and 19.1 mm on the right. The left flash path was 15.1 mm in rev B (the right one 19.1 mm
    in both revisions): the rev C re-route dropped the GND via beside U2 pin 4 and the locked GND
    tie at C5. U2 pin 4 now reaches the planes through an F.Cu pour strip to the via of C8 and C9,
    4.85 mm away. The owner accepted this for rev C on 2026-12-04; the fix, for a later revision, is
    two locked GND vias and a re-route of both halves
    ([REVC-12](deviations.md#revc-12-result-the-rev-c-boards-and-order-packages-local-runs-of-2026-12-04)).

  `checks.py` also prints, without a gate, how much of U1's GND reaches the largest B.Cu GND piece
  over B.Cu alone: on the left none of the 9 EP vias and none of the 12 cap GND vias (piece of
  11 128 mm²), on the right all of them (12 323 mm²).
- **Buttons**: SW1 (BOOT) pulls QSPI_SS to GND through R9 1 kΩ; SW2 (RESET) pulls RUN to GND (R10
  10k pull-up). Both are TS-1088R tact switches at (176, 50) and (180, 50) in the right frame,
  reachable through Ø3 pin holes in the case top.
- **SWD**: three test pads, TP8 SWCLK, TP9 SWDIO and TP10 GND, for a debug probe. They are on the
  top side in the back strip ([pinout.md](pinout.md#part-positions)), under the case top.

## Display

- Sharp LS011B7DH03 memory LCD, 160 × 68, on a nice!view-compatible module: 3-wire SPI, 3.3 V,
  under 10 µA. It replaces the top key of the inner column on both halves.
- Plugged into J3, a 1×5 female socket 5.0 mm tall (C27985230), fitted by JLC as a through-hole
  part (the other one is the rev C encoder). The pin order is MOSI, SCK, VCC, GND, CS: pin *n* is the module's pin *n*.
  Pin 1 is at high x in each half's frame, so the module lies LCD up with its header at the back
  on both halves (gate G1, BOARD-1). `netcmp.py --board` fails stages C and D if J3 is turned
  (ELEC-8). A stock nice!view plugs in on its own header, and its glass ends at most 9.75 mm above
  the PCB (CASE-1). The firmware lays both screens out portrait (WS1-7).
- Driven by **PIO1** as an SPI master (`raspberrypi,pico-spi-pio`): clock GP2, data GP3, chip
  select GP5, **active high**. The RP2040's PL022 hardware SPI cannot send LSB-first, which the
  memory LCD needs. The ZMK driver is `sharp,ls0xx` at 1 MHz with serial VCOM inversion.
- GP4, GP6 and GP7 go to test pads TP1–TP3 (DC, RST, BL) for a future TFT.
- Rev B moves the module, J3 and the case window 1.0 mm back (`layout/display.py` `SETBACK`): its far
  end is now about 0.2–0.3 mm short of the open C6R1 key well (0.4 mm for a bare 36.0 mm module, less its V-cut) instead of 0.6–0.8 mm into it, so the C6R1 keycap
  cannot reach it at bottom-out (pre-order review, deviations REVB-2).

## Per-key RGB (rev B)

One SK6812MINI-E under every switch, in one chain per half (deviations REVB-1). Since rev C that is
36 per half: the encoder at thumb key T3 has no LED (REVC-1). Rev B had 37.

- **Where:** the switches face south, so the MX LED window is 5.08 mm below the switch centre
  (`layout/leds.py`). The LED is a reverse-mount part on B.Cu: its body sits in a 3.4 × 3.0 mm
  cutout (dog-bone corners to 3.63 × 3.23) and its lens looks up into the switch. The footprint is
  KiCad's stock one with the pads moved 0.1 mm out, 0.35 mm from the cutout (`gen_footprints.py`);
  the `.kicad_dru` lets copper come within 0.3 mm of the LED cutouts, the outline keeps 0.5 mm. The
  matrix diode moved from 5.0 to 8.5 mm below the switch centre, under the LED.
- **Chain:** GP22 → U7 SN74LV1T34 (VCC on VLED; VIH 2.0 V at 5 V, so 3.3 V logic switches it cleanly,
  where the LED's own threshold of 0.65 × VDD ≈ 3.0 V would not) → R16 470 Ω → LED101 DIN → … →
  LED136 DOUT (open). The order is a serpentine: row 0 inward, row 1 outward, row 2 inward, C6R2,
  row 3 outward, row 4 inward, then the thumbs T5, T4, T2, T0, T1 (`layout/leds.py` `CHAIN`; rev B
  had T3 after T4), the same key ids on both halves. Each LED is turned so DIN → DOUT runs towards the next one.
- **Supply:** VLED is VSYS (about 4.6 V on USB, about 4.2–4.4 V over the cable at full load, see
  [power path](#power-path); the LEDs run from 3.7 V)
  through U6 SY6280AAC: active-high EN on GP23 with R15 pulling it low, so the LEDs stay dark (and
  draw nothing: 0.6 mA each when dark, 1 mA typical in the datasheet) until the firmware enables them (ZMK `ext-power`). R14 15k
  sets the current limit to 6800 / 15k = 0.45 A (±25 %), the part's 0.4 A minimum: it is a short
  and inrush guard, not the budget. U6 also keeps the 36 × 100 nF + 10 µF of VLED off VBUS when a
  cable is plugged in.
- **Budget:** one LED draws 12 mA per colour, 36 mA at full white. The binding limit is a right half
  fed over the cable, through two F1 (500 mA hold each), and the left USB port's 500 mA for both halves. The
  firmware caps brightness at 8 % (`CONFIG_ZMK_RGB_UNDERGLOW_BRT_MAX=8`): full white is about 104 mA
  per half with rev C's 36 LEDs (125 mA at the datasheet's 14.5 mA per colour) plus 22 mA for the dark LEDs and ~30 mA for the
  RP2040, flash and display, at most ~177 mA (~191 mA with 1 mA per dark LED): under 40 % of F1's 500 mA
  hold (a PTC's hold falls when warm; both F1s carry it), and ~355–385 mA from the left port for both
  halves. The USB descriptor declares 500 mA, bus powered. On a weak bus-powered hub (4.4 V) the
  cable-fed right half sees roughly 3.6–3.8 V at its LEDs, at their 3.7 V minimum: use a 5 V port or
  split-power mode. Raise it only with both halves on their own USB-C
  and JP1 cut on both (split-power mode); see [firmware.md](firmware.md).
- **Checks:** `netcmp.py` (the chain, U6/U7 wiring, VLED's members) and `checks.py` (each LED in its
  switch window with its cutout, turned along the chain, its 100 nF within 8 mm of VLED copper).

## Key matrix

- 6 rows × 7 columns, `col2row`: columns are driven, rows are read with internal pull-downs.
- One 1N4148W diode per key on the bottom side, 8.5 mm below the switch centre (under the LED,
  rev B): anode on the switch net (`MX_<key>`), cathode on the row. The T3 diode D135 is the
  exception since rev C: it sits on the key centre, between the encoder's two lugs (REVC-6).
- 37 key positions per half: 36 hot-swap sockets and, at thumb key T3, the push switch of the
  [encoder](#rotary-encoder-rev-c). The unused slots are (R0, C6) for the display and (R2, C6),
  (R4, C5), (R4, C6), (R5, C0).
- Both PCBs share one matrix netlist. The right `.dts` reverses `col-gpios` (GP20…GP14) and sets
  `col-offset = <7>`, which mirrors the right half into global columns 7–13. Full tables:
  [matrix.md](matrix.md).

## Rotary encoder (rev C)

One Alps EC11E15244B2 with push switch per half, `ENC135`, on the top side with its shaft on the
centre of thumb key T3 ([deviations REVC-1 to REVC-8](deviations.md#revc-rev-c-a-rotary-encoder-with-push-switch-at-thumb-key-t3-layout-pcb-firmware-case-docs)).
It takes the place of that key's switch, socket, LED and LED capacitor. JLC fits it as a
through-hole part.

| Terminal | Net | Connects to |
|---|---|---|
| A | `ENC_A` | GP24 (U1 pin 36), R17 10 kΩ to 3V3 |
| B | `ENC_B` | GP25 (U1 pin 37), R18 10 kΩ to 3V3 |
| C | GND | |
| S1 | `MX_T3` | D135's anode; D135's cathode is on ROW5 |
| S2 | `COL3` | |
| MP, both mounting lugs | GND | the frame |

- **The click is a matrix key.** The push switch sits between COL3 and D135, where the MX switch
  was, so a press reads as key T3 (ROW5 / COL3). Both halves still share one matrix netlist.
- **Rotation:** two phases, 30 detents and 15 pulses per turn. Terminal C is on GND, so a closed
  phase contact pulls its GPIO low. The firmware names GP25 as `a-gpios` and GP24 as `b-gpios`:
  ZMK's driver counts "B leads A" as clockwise, and on the Alps part A leads
  ([firmware.md](firmware.md#knobs)).
- **Pull-ups:** R17 and R18 are 10 kΩ 0402 (C25744, the part of R8, R10 and R13), near U1: 6.8 and
  6.6 mm pad to pad from pins 36 and 37, past the escape lanes of U1's fan-out (REVC-12). The
  firmware keeps the RP2040's own 50–80 kΩ pull-ups on, so each phase has 8.3–8.9 kΩ to 3V3. The
  internal pull-up alone is too weak. Alps allows 1.5 V of sliding noise in its test circuit (5 V
  through 5 kΩ); at that limit an open contact would read 0.42–0.62 V, which is a low. With R17 and
  R18 it reads 1.87–1.93 V and a closed contact reads 0.64–0.68 V, under the pad's 0.8 V input-low
  limit (REVC-7, with the datasheet pages).
- **No series resistor and no capacitor** on the phases, and ZMK's driver does not debounce.
- **Contact currents:** a closed phase contact carries 0.37–0.40 mA, and the push switch 36–58 µA.
  Both are under the minimum currents that Alps rates the contacts for (1 mA and 500 µA). Whether
  the contacts stay clean at these currents is a question for bring-up and for long use (REVC-7,
  REVC-11).
- **Grounding:** the frame and both lugs are on GND. Whether the metal shaft touches the frame
  electrically is not in the Alps data. Alps isolates the terminals from the shaft and from the
  frame (100 MΩ minimum at 250 V DC). The phase and switch nets have no clamp. Whether a
  discharge into the knob lands on GND depends on that contact; nothing has tested it (REVC-11).
- **Probe points:** the phase nets have no test pad. Probe them on the bottom side, at the
  encoder's own pins ([bringup.md](bringup.md#equipment)).
- **GP25 is the LED pin of the Raspberry Pi Pico.** An image built for the Pico board drives it high
  while the encoder can hold it at GND. Flash only worxboard firmware
  ([firmware.md](firmware.md#flash)).
- **Checks:** `netcmp.py` (each phase net holds its U1 pin, its terminal and one 10 kΩ pull-up to
  3V3; C and the lugs are on GND; the T3 diode check takes S2 and S1 as the column and switch-node
  pins) and `checks.py` "encoder" (the footprint on F.Cu with its seven pads on their
  `layout/encoder.py` points, and D135 on the key centre).

## Spare pins

| GPIO | Use |
|---|---|
| GP21 | TP11 `TRRS_DET` (future `detect-gpios`) |
| GP22 | per-key RGB data (rev B, U7) |
| GP23 | VLED enable (rev B, U6 EN) |
| GP24, GP25 | encoder phases `ENC_A`, `ENC_B` (rev C, R17 / R18). Rev B had them spare, on TP6 and TP7 |
| GP27–GP29 | not connected |

## PCB rules

| Item | Value |
|---|---|
| Stack-up | 4 layers, 1.6 mm FR4, ENIG: F.Cu signal + GND pour, In1.Cu solid GND plane, In2.Cu VLED plane (it also carries a few short signal tracks where the outer layers are full, REVB-8), B.Cu signal + GND pour; 1 oz outer, 0.5 oz inner copper (JLC's default `JLC04161H-7628`; deviation REVB-8) |
| Default netclass | 0.25 mm track, 0.2 mm clearance |
| Power netclass (VBUS, VSYS, VLINK, VLED, 3V3, GND) | 0.5 mm track, 0.2 mm clearance |
| USB netclass | 0.25 mm track, 0.2 mm gap |
| RP2040 fan-out, U1 signal nets, matrix rows/columns | 0.15–0.18 mm (deviation WS2b-3) |
| Board minimum | 0.127 mm track and clearance (inside JLC's limits, gate G3) |
| Vias | 0.3 mm drill, 0.6 mm pad |
| Board-edge clearance | 0.5 mm |
| Ground | the In1 plane and pours on both outer layers; every GND pad of the LED cells and the top-side VLED parts has its own via to the plane; stitching vias on a 5 mm grid around U1/Y1/J1 and a 10 mm grid elsewhere, placed after routing where they land in filled GND on both outer layers (deviation WS2b-4) |
| Mounting holes | Ø6.5 rule area (no tracks, vias or pour) on every layer |

The stitching vias are the fix for the EMI issue reported on the Corne v4
([foostan/crkbd#265](https://github.com/foostan/crkbd/issues/265)).

## Placement zones

Top-side parts must sit in one of two zones, because the rest of the top side is under the plate
spacer (0.5 mm gap):

- **Z_BACK**: the strip along the back edge (y < 57 mm) between the key cells. It holds the USB-C,
  the RP2040 cluster, the buttons, JP1/F1, the test pads and the J3 header end.
- **Z_TRRS**: the inner-edge bump (x < 62.2, y 88–125.7 in the right frame). It holds the jack, U5
  and the TRRS resistors.

One top-side part stands outside both zones since rev C: the encoder `ENC135`, at thumb key T3. It
stands where a switch stood, in that key's opening of the plate and of the spacer
([case.md](case.md#rotary-encoder-rev-c)). `place.py` exempts only the encoder footprint from the
zone check. Its pull-ups R17 and R18 are in Z_BACK, 6.6–6.8 mm pad to pad from U1 pins 36 and 37
(REVC-12).

Two placements differ from the spec anchors: the left RP2040 is turned 180° and moved to
(93.4, 42.0), so its USB pins face J1 (deviation WS2b-1), and the flash U2 sits next to its QSPI
escapes, (154.6, 35.0) right and (96.0, 53.7) left (deviation WS2b-2). The case fit check runs
against the board STEP, so it covers the real positions.

The sockets and diodes are on the bottom side, in the 4 mm cavity of the bottom tray. The encoder's
terminals end there too: 2.1 mm below the board, 1.9 mm above the tray floor.

## How the boards are made

Every stage is a script, run headless in pinned containers (spec §9; `just pcb <side>`):

| Stage | Recipe | What it does |
|---|---|---|
| 1–6 | `just pcb-sch <side>` | footprints, `design.py` → schematic (kicad-sch-api), ERC (0 errors), netlist, `netcmp.py` against the design and `layout/pins.py` |
| 7–8 | `just pcb-place <side>` | placement from `layout.json`, the planes, locked critical routes (QFN joins, USB pair, matrix, the 36 LED cells) |
| 10–12 | `just pcb-finish <side>` | the repo's maze router with rip-up (`route.py`, `complete_routes.py`; WS2b-6), stitching, pours, DRC gate, `checks.py` |
| 11–12 | `just pcb-drc <side>` | the DRC gate and checks on the committed board only |
| 13–14 | `just pcb-fab <side>` | KiKit JLC files, the board part and J3 checks (`netcmp.py --board`), `cpl_check.py`, renders, Edge DXF, STEP (in `kicad/kicad:10.0.7-full`) |
| P | `just pcb-production <side>` | the JLC order package in `pcb/production/<side>/`: panel, Gerbers, BOM, CPL, README ([ordering-jlcpcb.md](ordering-jlcpcb.md)) |

No external autorouter runs (deviation REVB-8): Freerouting left the pipeline with the move to four
layers. The gate is `kicad-cli pcb drc --schematic-parity --severity-error`: a board passes with
0 violations, 0 unconnected items and 0 parity issues; the recorded results are in
[verification.md](verification.md). The board-writing stages seed KiCad's ids from their inputs, so a
from-scratch rebuild reproduces the committed boards byte for byte; the `pcb` workflow's `rebuild`
job checks that (deviation WS2c-4).
