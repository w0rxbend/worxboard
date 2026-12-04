# Third-party material

worxboard is licensed under the GPL-3.0 (code: [`LICENSE`](LICENSE)) and the CERN-OHL-S-2.0
(hardware: [`LICENSE-HARDWARE`](LICENSE-HARDWARE)). The material below comes from other projects,
under their own licences. Nothing here is copied wholesale unless it says so.

| Project | Licence | Used for | Where |
|---|---|---|---|
| [bishboria/ErgoDox](https://github.com/bishboria/ErgoDox), original ErgoDox PCB (Fredrik Atmer and contributors) | GPL-3.0 | Switch centres, thumb cluster, mounting-hole pattern and Edge.Cuts vertices (numbers only) | `layout/keys.py`, `layout/thumbs.py`, `layout/holes.py`, `layout/outline.py` |
| [w0rxbend/ergodox](https://github.com/w0rxbend/ergodox) v0.6.1, ErgoDox EZ CNC case | GPL-3.0 | Base of the build123d case, drawings, overlay, CI and microsite | `case/`, `site/` |
| [QMK `ergodox_ez` default keymap](https://github.com/qmk/qmk_firmware) | GPL-2.0-or-later | Key legends (layer 0) and layer layout | `layout/keys.py`, `firmware/zmk/config/worxboard.keymap` |
| [ZMK Firmware](https://github.com/zmkfirmware/zmk) | MIT | Firmware framework, board/shield conventions and `build-user-config.yml` CI | `firmware/`, `zephyr/`, `build.yaml` |
| [foostan/crkbd](https://github.com/foostan/crkbd) (Corne v4) | MIT | Electrical reference (RP2040 support circuit and BOM parts), repo structure | `pcb/`, `docs/` |
| [ceoloide/ergogen-footprints](https://github.com/ceoloide/ergogen-footprints) `switch_mx` | MIT | Cross-check of the Kailh MX hot-swap footprint geometry | `pcb/scripts/gen_footprints.py` |
| [KiCad libraries](https://gitlab.com/kicad/libraries) | CC-BY-SA-4.0 with the KiCad library exception | Stock symbols, footprints and 3D models. Since rev C one more stock footprint is committed as a modified copy: `Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm`, with 1.1 mm signal drills, 3.0 × 1.5 mm lug slots, a cross-shaped courtyard and no 3D model. `pcb/scripts/gen_footprints.py` writes it from the stock file of the pinned KiCad image, as it writes the SK6812MINI-E footprint | referenced by `pcb/`; the copies are in `pcb/lib/worxboard.pretty/` |
| [Alps Alpine EC11E](https://tech.alpsalpine.com/e/products/detail/EC11E15244B2/) product data and STEP models (EC11E15244B2, EC11E15244G1) | Alps Alpine's; **no Alps file is committed**, and the encoder footprint carries no 3D model | Dimensions of the encoder: its envelope and terminal positions (numbers only) | `layout/encoder.py`, `case/worxboard_case.py` |
| [KiKit](https://github.com/yaqwsx/KiKit) | MIT | JLCPCB fabrication outputs, run as a tool | `pcb/` |
| [build123d](https://github.com/gumyr/build123d) | Apache-2.0 | CAD kernel for the case | `case/` |
| [Shapely](https://github.com/shapely/shapely) | BSD-3-Clause | 2D geometry in `layout/` and `case/` | `layout/`, `case/` |
| [ezdxf](https://github.com/mozman/ezdxf) | MIT | DXF export of plates and fit-check drawings | `case/` |
| [three.js](https://github.com/mrdoob/three.js) r170 | MIT | The microsite's 3D viewer and the studio renders, loaded from the jsDelivr CDN at run time | `site/web/`, `site/studio/` |
| Images generated with xAI's Grok Imagine | Made for this project under xAI's terms of service | Studio backdrops, a walnut desk, two aluminium textures, coloured light through frosted plastic and machined chips, from the prompts in `site/studio/grok/prompts.json`. None shows the keyboard: every keyboard on the site is rendered from the design files | `site/studio/grok/`, `site/web/assets/`, and behind the pictures in `site/web/renders/` |
| [Playwright for Python](https://github.com/microsoft/playwright-python) | Apache-2.0 | Drives headless Chromium for the studio renders, run as a tool | `site/studio/render.py` |
| [NumPy](https://github.com/numpy/numpy), [Pillow](https://github.com/python-pillow/Pillow) | BSD-3-Clause, MIT-CMU | Composites the render passes and writes the AVIF, WebP and JPEG files | `site/studio/render.py` |

Trademarks (ErgoDox EZ, nice!view, Cherry MX, Kailh, Alps Alpine) belong to their owners. worxboard is not
affiliated with any of them.
