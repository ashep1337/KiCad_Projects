# Revision A — prototype fabrication and assembly notes

## Status and checks

The PCB is fully routed, not an empty template. It has 70 electrical components,
four board-only mounting holes, 473 track segments and 176 through vias.
All components are on the front. SW1 is an off-board purchasing item, not a PCB
placement. PCB firmware is maintained separately in
`~/Github/Arduino-IDE-Projects/esp32_Mp3-PCB`; physical validation is not included.

KiCad 10.0.8 CLI checks on 2026-11-30:

- Schematic ERC: zero errors and warnings.
- PCB DRC: zero errors, warnings, unconnected pads and schematic-parity issues.
- Both the saved fills and a fresh DRC refill pass (`final_drc*.rpt`).
- Original via-net audit: zero reassigned nets among 22 surviving baseline vias.
  One original amplifier ground via was intentionally removed to avoid a solder
  land; subsequent autorouted/stitching vias are additions.
- `audit_board.py`: only outer-layer tracks; all vias tented front/back; no via
  drill intersects an SMD solder land; module keepout on all four copper layers;
  the manually routed USB trunk is intact and has no layer changes.
- `validate_outward_connectors.py`: outward cable directions, physical pin order,
  exported placements, all 74 library pad geometries, and project design rules.

### Outward cable access — updated 2026-11-30

- **J1:** wires exit the top edge; component-side order is **GND left, +5 V right**.
- **J2:** switch wires exit the right edge.
- **J3:** USB cable exits the left edge; J7 card access remains on the left.
- **J4:** right-angle **TSW-104-07-G-S-RA**, facing left. Top-to-bottom:
  **3V3, RX, TX, GND**. The header is inboard to avoid the USB/mounting courtyards;
  keep its leftward mating-cable path unobstructed.
- **J5/J6:** right-angle **S2B-XH-A / S3B-XH-A**, facing right; not vertical
  B2B/B3B parts. Housings project approximately **3.2/3.7 mm** beyond the board.
  Add mating-plug, latch-access, wire-bend and enclosure clearance.
- The J1/J5/J6 local `*_Edge` footprints move only off-board silk artwork to
  F.Fab. Copper, drills, courtyards and 3D model geometry remain standard.
- The refreshed STEP/top render omit F1/U3 bodies because those stock 3D models
  are unavailable locally. Their footprints and electrical checks are present.
- Check real connector dimensions and orientation before production. DRC cannot
  validate cable bend radius or screw/head/tool access.

These checks do **not** establish electrical performance, thermal margin, EMC,
mechanical fit, supplier stock or assembly-house acceptance.

## Bare-board order

Use `fabrication/esp32_sound_machine_revA_prototype_gerbers.zip`.
It contains the files in `fabrication/gerbers/`; do not upload the historical
`routing_baseline.kicad_pcb` or DSN/SES files for fabrication.

| Parameter | Specification / target |
|---|---|
| Outline | 90 × 70 mm, 3 mm corner radius |
| Mounting holes | Four 3.2 mm NPTH holes, 82 × 62 mm rectangular spacing |
| Material / thickness | FR-4, nominal finished thickness 1.6 mm |
| Finish | ENIG target |
| Layers, top to bottom | F.Cu / In1.Cu / In2.Cu / B.Cu |
| Copper target | 35 / 17.5 / 17.5 / 35 µm |
| Minimum track / copper spacing | 0.15 / 0.15 mm |
| Through vias | Normally 0.6 mm diameter / 0.3 mm drill |
| One microSD ground escape | 0.5 mm diameter / 0.3 mm drill; 0.1 mm annular ring |
| Via treatment | Front/back tented; no filled/capped via-in-pad process required |
| Copper to board edge | 0.5 mm minimum |
| Hole-to-copper / hole-to-hole | Normally 0.25 mm |
| USB locating-hole exception | J3's own stock land pattern permits 0.18 mm hole clearance |
| Silkscreen | 0.15 mm functional-label strokes, ≥0.8 mm text; 0.10 mm clearance setting |

The Gerber job's outline extent can read 90.1 × 70.1 mm because it includes the
0.1 mm Edge.Cuts stroke. Finished dimensions are defined by its centreline:
90 × 70 mm.

### Stackup and USB — fabricator confirmation required

The saved stackup target is:

| Layer | Thickness |
|---|---:|
| Front solder mask | 0.020 mm |
| F.Cu | 0.035 mm |
| Prepreg, target εr 4.5 | 0.200 mm |
| In1.Cu, GND reference | 0.0175 mm |
| Core, target εr 4.5 | 1.055 mm |
| In2.Cu, 5V_MAIN | 0.0175 mm |
| Prepreg, target εr 4.5 | 0.200 mm |
| B.Cu | 0.035 mm |
| Back solder mask | 0.020 mm |

The central USB pair is 14 mm long, 0.32 mm track width / 0.16 mm edge gap, on
F.Cu over In1.Cu. Approximately 90 Ω differential is a **target**, not a field-solver
result or measured guarantee. Confirm actual prepreg, dielectric constant,
finished copper and required geometry with the board house before ordering.
If geometry changes, reroute and repeat DRC and exports; do not silently change
layer spacing or scale the Gerbers.

The connector's duplicated data pads and ESD fanout have short non-coupled
branches. They are not globally length-tuned. Geometric J3-to-series-resistor
paths are recorded in `board_audit.json` (about 26.0–28.6 mm); the longest
orientation-dependent end-to-end mismatch, including the MCU-side fanout, is
about 2.5 mm. This is a USB **full-speed** ESP32-S3 interface, not USB high-speed.
Verify programming/enumeration with both cable orientations on the prototype.

The antenna keepout is intentional on **all** copper layers. Do not fill it,
route through it or add a metal standoff, battery, cable bundle or enclosure
metal nearby.

## Assembly

- `bom.csv` is the **purchasing BOM**, 38 groups / 71 parts, including off-board SW1.
  `sourcing.md` explains exact MPNs, reviewed listings and unverified live stock.
  It is not a fully populated JLC assembly-service BOM.
- `assembly/positions_all.csv` has 70 on-board electrical placements;
  `assembly/positions_smd.csv` has 59 SMT placements. The remaining eleven are
  through-hole connectors/buttons. Neither file includes SW1 or mounting holes.
- `assembly/jlcpcb/bom.csv` and `assembly/jlcpcb/cpl.csv` are the JLCPCB-format
  SMT upload pair, with matching sets of 59 parts. Six parts have recorded
  LCSC codes; 53 parts in 20 BOM groups still require manual matching/approved
  sourcing. See `assembly/jlcpcb/parts_to_match.csv` and its README. Formatting
  does not verify JLC library rotations, package offsets or live stock.
- Position files use KiCad's absolute origin, millimetres, and Cartesian Y-up
  coordinates (negative Y for this board). Rotation is **KiCad footprint
  rotation**, not a verified JLC machine rotation. Inspect IC pin 1, polarized
  capacitors, diode/MOSFET pinout and every connector in the assembler's preview.
- `assembly/esp32_sound_machine-assembly_top.pdf` shows reference designators and
  package outlines without crowded value fields.
- `assembly/stencil/esp32_sound_machine-F_Paste.gtp` is the top paste layer.
  Have the assembler review QFN/module exposed-pad paste apertures and stencil
  thickness. U3 pad 17 must be soldered to ground.
- All vias are tented. There are no via drills in SMD solder lands; one small
  ground via beside J7 uses a 0.5/0.3 mm annulus. No blind/buried or microvias
  are used.
- Preserve the registered `SoundMachine.pretty` module footprint. Its removal
  of twelve original exposed-pad through holes avoids a filled/capped
  via-in-pad assembly requirement.
- The STEP model is for enclosure review, not certification of manufacturer
  body dimensions. Check real connector mating space, overhang, button actuator
  access and supplier drawings before committing an enclosure.
- Supply JST mating housings/crimps/cables and switch wiring separately. Wire
  the latching switch across J2. The speaker's two outputs are **not ground**.

## Initial prototype bring-up

1. Inspect soldering, polarity and QFN/module joints; check for power shorts.
   Use the updated J1/J4 physical pin orders above, not the earlier preview.
   Leave the LED ring and speaker disconnected initially.
2. Power from a current-limited regulated 5 V supply, through J1 and the latching
   switch at J2. Verify protected input, switched 5 V, 3.3 V and idle current
   before increasing the current limit. Never apply 9 V or 12 V.
3. Check boot/reset, flash the intended N16R8 firmware and confirm PSRAM.
   External power must be on for USB programming; USB does not power this board.
   The current firmware does not yet implement VBUS-aware attachment control.
4. Check USB in both cable orientations, card detection, microSD reads and all
   four control buttons. Firmware must gate USB attachment using VBUS presence.
5. Start the amplifier muted; establish valid I²S, then enable at low volume.
   Confirm speaker rating, temperature, clipping, pop/click behaviour and audio
   noise while reading SD and using Wi-Fi.
6. Connect the verified 16-pixel ring, check wire order and test increasing LED
   brightness. Measure inrush, full-white/full-volume supply current, voltage
   drop, buck/connector/MOSFET temperature and brownout behaviour.
7. Test power cycling, SD removal, supply transients, enclosure RF performance
   and the intended external cable lengths. Perform EMC review/testing before
   calling this a production design.

## Rechecking and regenerating

Run `/usr/bin/python3 validate_design.py` for schematic/BOM checks and
`/usr/bin/python3 audit_board.py` for physical audit checks. KiCad DRC with
schematic parity remains authoritative; repeat it after every board/schematic
change. Refill **and save** zones before exporting.

During this session the long-lived SWIG backend sometimes wrote cached project
settings over on-disk netclasses/routing minima. The delivered `.kicad_pro` has
the intended classes and rules restored and was checked afterward. After any
future MCP save, verify that USB, Power3V3, Power5V and Speaker classes and the
0.15 mm fabrication minimum still exist. Do not use a relaxed DRC configuration
to conceal a real clearance violation.
