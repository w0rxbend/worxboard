# Shopping list

Everything one worxboard needs, both halves. Stock and prices are from **2026-11-04**; check them
again on the day you order.

> [!NOTE]
> The PCBs arrive with every part fitted, the display socket J3 and, since rev C, the rotary encoder
> at thumb key T3 included. The only soldering left is the display's own five header pins, on the
> display module, not on the PCB. Everything else plugs in or screws on.

## The four orders

| Order | Shop | What | Files and settings |
|---|---|---|---|
| PCBs, assembled | [JLCPCB](https://jlcpcb.com) | 2 designs (left, right): 5 PCBs and 2 assembled each, Standard PCBA, both sides | [`pcb/production/`](../pcb/production/), steps in [ordering-jlcpcb.md](ordering-jlcpcb.md) |
| Machined case | [JLCCNC](https://jlccnc.com) (or PCBWay CNC, [notes](../case/production/pcbway/ORDER_NOTES.md)) | 2 top shells, 2 bottom trays, 6 tent legs; aluminium 6061-T6, bead blast + anodize | [`case/production/jlccnc/`](../case/production/jlccnc/ORDER_NOTES.md) |
| Printed case parts | [JLC3DP](https://jlc3dp.com) | 1 tree of 8 leg foot caps (FDM TPU 95A); the 2 plate spacers (MJF PA12) are optional, not in the first order | [`case/production/jlc3dp/`](../case/production/jlc3dp/ORDER_NOTES.md) |
| Everything below | keyboard and hardware shops | switches, keycaps, encoder knobs, stabilisers, displays, cables, screws, feet, thumbscrews | this page |

The case package is case revision **A5**. Its [README](../case/production/README.md) says what it
expects from the parts it holds. Order the aluminium case only after one assembled PCB has been
checked: a 3D-printed test top is cheap ([case.md](case.md#before-machining)). The machined parts are
the same for PCB rev B and rev C. The printed plate spacers are not: a spacer printed for rev B does
not fit a rev C board ([case.md](case.md#rotary-encoder-rev-c)).

## Off-board parts for one keyboard

LCSC numbers are given where LCSC stocks a part that fits. Everything else comes from keyboard or
hardware shops.

### Switches, keycaps, stabilisers

| Item | Qty | Spec | Where |
|---|---|---|---|
| MX-style switches | **72** (+ a few spares) | 36 per half: since rev C thumb key T3 of each half is a rotary encoder and takes no switch. MX-compatible, plate-mount, **3-pin or 5-pin**: the PCB has the two Ø1.75 mm peg holes for 5-pin switches, and the Kailh-type hot-swap sockets take standard MX pins. For the per-key RGB (rev B) pick switches with an **LED window or a clear/translucent housing** ("SMD RGB", "north/south LED slot"): the LED sits under the window **at the south side** (towards you). Not Choc, Alps or other low-profile switches | any keyboard shop (Gateron, Kailh, Cherry, Akko and others). LCSC stocks HanElectricity's 3-pin MX copies: red C49234236 (2 757 in stock), brown C49234237 (3 414), blue C49234235 (9 850), black C49234238 (1 298), at about $0.11 each. Their outline drawings (HanElectricity CPG151101D05, D06, D13 and D01, the last page of each LCSC datasheet, read on 2026-11-27) show a transparent PC top cover and a 9.40 × 2.70 mm slot in the bottom housing on the side opposite the pins, the south side, over the LED |
| Keycaps, 1u | **56** | | keyboard shops |
| Keycaps, 1.5u | **12** | 8 for the outer column, mounted horizontally (C0R0–C0R3 on each half), and 4 for the inner column, mounted **vertically** (C6R1, C6R2) | |
| Keycaps, 2u | **4** | the two large thumb keys per half (T4, T5), mounted **vertically** | |
| Plate-mount stabilisers, 2u | **4** | Cherry-style, clip-in, for a 1.5 mm plate. The plate cut-outs are Cherry spec, and the PCB has the Ø3.05 / Ø4.0 mm clearance holes under them. Screw-in (PCB-mount) stabilisers do not fit | keyboard shops |

- **Keycap count by size**, from [`layout.json`](../layout/build/layout.json): per half 28 × 1u,
  4 × 1.5u horizontal, 2 × 1.5u vertical and 2 × 2u vertical, 36 keycaps on 37 key positions. Thumb
  key T3, a 1u position, carries the encoder's knob instead of a keycap. There is no key where the
  display sits, at the top of the inner column (C6R0). On an ErgoDox that key is 1u, so a standard
  76-key ErgoDox keycap set covers the keyboard and leaves **4 × 1u spare**.
- **Lighting (rev B):** every switch has an SK6812MINI-E under it, facing south; the encoder at T3
  has none. **Shine-through keycaps** show it best; with opaque caps the light is a glow round each
  cap. South-facing LEDs suit Cherry-profile caps (no interference with the switch housing), but a
  legend at the top of a shine-through cap gets less light than one near the bottom.
- **Profile:** a uniform profile (DSA, XDA, KAM or another row-less one) is the easy choice. The
  vertical 1.5u and 2u caps and the 25° thumb cluster otherwise need an ErgoDox-specific sculpted
  kit.
- **Next to the display:** rev B moved the display 1.0 mm back (REVB-2), so the back edge of the C6R1
  cap now ends about 1.25 mm in plan from the display module's far end (0.25 mm on rev A). Standard
  and slightly oversized caps fit.

### Encoder knobs

Since rev C each half has a rotary encoder with push switch at thumb key T3: an Alps EC11E15244B2
(or its second source EC11E15244G1), fitted by JLCPCB. The knob is yours to choose. It is not in the
BOM or in `hardware.csv`.

| Item | Qty | Spec | Where |
|---|---|---|---|
| Encoder knob | **2** | For a **6 mm D shaft** (a round shaft with one flat, 4.5 mm across the flat). **Outer diameter at most 18 mm.** Its **bottom at least 13.5 mm above the PCB top** when it is fitted, which is 4.5 mm above the case's top face. Push-on or with a set screw | keyboard shops and electronics distributors ("EC11 knob, 6 mm D shaft") |

The limits come from the case model ([case.md](case.md#rotary-encoder-rev-c), deviation REVC-9):

- **Shaft:** Ø6.0 mm with a flat that is 10 mm long and starts 14.5 mm above the PCB top. The shaft
  tip is 24.5 mm above the PCB top, 15.5 mm above the case's top face. A knob for a knurled shaft
  does not fit.
- **Diameter:** the T2 and T4 keycaps are 9.97 mm from the shaft axis. An 18 mm knob keeps the
  0.9 mm that two keycaps keep to each other.
- **Height:** the encoder's collar ends 11.5 mm above the PCB top, and a press moves the knob down
  by up to 2.0 mm. A knob that rests lower than 13.5 mm lands on the collar before the switch
  clicks.
- **Bore:** a knob that stops on the shaft tip may have a bore at most 11.0 mm deep. A bore that is
  D-shaped from its mouth stops at the end of the flat, 14.5 mm above the PCB top, and meets the
  height limit.
- The case model and the renders use a stand-in knob of Ø15 × 15 mm, with its bottom 13.7 mm above
  the PCB top.

### Displays

| Item | Qty | Spec | Where |
|---|---|---|---|
| nice!view | **2** | Sharp LS011B7DH03 memory LCD module, 36 × 14 × 2.9 mm, 5 pins in the order MOSI, SCK, VCC, GND, CS. An LS011B7DH03 breakout with the same pin order and size works too | [nicekeyboards.com](https://nicekeyboards.com/nice-view), [Typeractive](https://typeractive.xyz/products/nice-view) and other keyboard shops |

- **Header:** the nice!view ships with a 5-pin socket and a male header. J3 on the PCB is the
  socket, fitted by JLC (C27985230, 5.0 mm, the same height as the nice!view's own). You only need
  the **male header**. Solder it to the module, long pins down, and trim the pins **flush on the
  glass side**. Untrimmed, they stand about 2 mm up and hit the display pocket's ceiling. Keep the
  supplied socket as a spare (see [J3 out of stock](ordering-jlcpcb.md#if-a-part-is-out-of-stock)).
- **Stack:** the case allows the glass up to 9.75 mm above the PCB, the full tolerance of a 5.0 mm
  socket with the stock header (8.9 mm nominal; CASE-1). Do not raise the module on an extra spacer.
- A spare header: the "5-pin sockets" that nice!view shops sell are the same parts.

### Cables

| Item | Qty | Spec | Where |
|---|---|---|---|
| TRRS cable | **1** | 3.5 mm, **4-pole** (TRRS, not TRS), **straight** 1:1 wiring (the crossover is on the PCB). Any common plug fits: the case takes a plug body up to **Ø8 mm** ([case.md](case.md#trrs-cable)) | keyboard shops ("TRRS cable", often coiled); audio shops (headset extension cables are TRRS) |
| USB-C cable | **1**, optionally 2 | USB 2.0 data cable (not charge-only), C to whatever your host has. An ordinary plug fits: the case slot takes an overmould up to 13 × 8 mm right up to the receptacle (case revision A5, CASE-10). The second cable is only needed for split-powered mode (JP1 cut) or to flash the right half without moving the cable | any shop |

### Case hardware

From [`case/production/hardware.csv`](../case/production/hardware.csv) (case revision A5, CASE-3, CASE-10).
No threaded inserts are needed: JLCCNC taps every thread into the aluminium top, and the plate is
milled into it.

| Item | Qty | Spec | Where |
|---|---|---|---|
| M2.5 × 12 countersunk screws | **16** | M2.5 × 0.45, 12 mm including the head, 90° head ≤ Ø5.2 mm (DIN 7991 hex socket, or ISO 7046 cross recess), steel or A2. Eight per half, in T1–T8 | hardware shops. LCSC C5138785 (GB819 cross recess, A2) had only 13 in stock |
| Rubber feet | **8** | self-adhesive, Ø10 mm (at most Ø10.3), 2–3 mm tall. Four per half, in the Ø10.5 × 0.6 mm recesses | electronics distributors, hardware shops |
| Leg thumbscrews | **6** | M3 × 12 knurled-head thumbscrew **without a collar: DIN 653** (flat head underside, Ø ≥ 7 mm, so it bears on the leg's back face), or the stock ErgoDox EZ M3 spring thumbscrew, measured first. **Not DIN 464** or any shouldered thumbscrew: the collar drops into the leg's Ø6.5 × 4 mm counterbore and the screw reaches 4 mm further, into the bottom of the blind thread ([legs.md](legs.md#positions)) | hardware shops. ZSA sells EZ spare parts |
| Friction washers | **6** | Ø10 × Ø3.2 mm, 0.5–1.0 mm thick, fibre, rubber or cork: one between each leg hub and its boss | hardware shops |
| Leg foot caps | 6 (8 printed) | TPU 95A, from the JLC3DP tree. Snip them off at the base and push them onto the leg spigots | JLC3DP, above |

> [!WARNING]
> **Screw lengths matter.** An M2.5 × 14 reaches past the end of the blind thread in an edge boss
> and stops before its head seats; in T1 or T5, which are tapped through, it stands 0.4–0.6 mm out
> of the key-well floor. The leg threads are blind too. An M3 thumbscrew may reach at most 3.7 mm past the outer and thumb bosses and 5.7 mm past
> the inner one: an M3 × 12 on the 8 mm leg hub needs its washer ([`case/production/README.md`](../case/production/README.md)).

### Tools

- A soldering iron, only for the nice!view headers (and to re-bridge JP1 if you ever cut it).
- Flush cutters, a file or sandpaper for the panel tab nubs, a craft knife if you cut JP1.
- A 1.5 mm hex key or a Phillips driver for the M2.5 screws, depending on the screws you buy.
- A Ø2.5 mm pin (a paper clip) for the BOOT and RESET buttons through the case.
- A multimeter, calipers. Optionally a key tester, a switch puller and a keycap puller.

## Summary for one keyboard

| Item | Qty |
|---|---|
| Assembled PCB, left / right (JLCPCB) | 1 / 1 (2 / 2 ordered) |
| Top shell, bottom tray, left / right (JLCCNC) | 1 each |
| Tent legs (JLCCNC) | 6 |
| Plate spacers, left / right (JLC3DP), optional | 0 in the first order, then 1 / 1 |
| Leg foot cap tree (JLC3DP) | 1 (8 caps) |
| MX switches, 3- or 5-pin | 72 |
| Keycaps: 1u / 1.5u / 2u | 56 / 12 / 4 |
| Encoder knobs for a 6 mm D shaft, at most Ø18 mm | 2 |
| 2u plate-mount stabilisers | 4 |
| nice!view with its header | 2 |
| TRRS cable, 4-pole, straight | 1 |
| USB-C data cable | 1–2 |
| M2.5 × 12 countersunk screws | 16 |
| Rubber feet, Ø10 mm | 8 |
| M3 × 12 knurled thumbscrews without a collar (DIN 653) and friction washers | 6 + 6 |
