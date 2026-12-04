# JLCPCB SMT upload files

**Refreshed 2026-11-30 after outward-connector changes. Re-upload the new Gerber
ZIP and BOM/CPL pair, rather than mixing them with the earlier order.** J1/J4/J5/J6
are through-hole and are still excluded from this SMT-only upload. Their revised
orientations/MPNs are in the full BOM and assembly drawing.

Upload these two CSVs alongside the unchanged Gerber ZIP:

- **`bom.csv`** in the BOM slot: 26 groups, 59 SMT components.
- **`cpl.csv`** in the CPL / Pick & Place slot: the same 59 designators.

CSV is the required format; a `.cpl` filename extension is not necessary.
The files exclude the eleven through-hole components, off-board SW1 and the
four mounting holes. **F1 remains included**; asking about bridging it did not
change the design or mark it DNP.

## Part selection is still required

Six components retain their previously recorded exact LCSC codes:
F1, L1, Q1, U1, U2 and U4. Current stock/service availability is not verified.
The other **53 components in 20 groups** have blank `JLCPCB Part #` cells.
They are deliberately **not omitted** and no replacement manufacturer or LCSC
code has been guessed.

Use **`parts_to_match.csv`** to find their exact manufacturer/MPN while selecting
parts in JLCPCB's BOM review. The purchasing BOM in the project root also keeps
supplier information and ratings. Do not approve ordering until every intended
SMT component is matched or explicitly assigned to later manual assembly.
An unmatched part may not be populated by JLCPCB. Equivalent passives still
need their package, tolerance, voltage, dielectric and power ratings checked;
ICs/connectors must match the actual footprint/pinout.

## Coordinates and orientation

The CPL uses JLCPCB's `Designator,Mid X,Mid Y,Rotation,Layer` headers,
millimetres and `top` layer labels. It preserves the KiCad CSV's absolute
origin and Cartesian Y-up coordinates. Thus negative Y values are intentional;
no extra Y inversion or board-origin translation has been applied relative
to the Gerbers. Angles are normalized into 0–359.999999 degrees.

This is a **format conversion**, not a verified JLC component-library
translation: KiCad footprint anchors/rotations are preserved, with no guessed
rotation or package-centroid offsets. Check the JLCPCB assembly preview against
the board/assembly drawing, particularly U1–U5, Q1, polarized capacitors,
USB J3 and microSD J7. Correct pin-1/polarity/position in their preview if
required and have JLCPCB engineering review any ambiguous package.

Format reference:
[JLCPCB's KiCad 10 export guide](https://jlcpcb.com/help/article/How-to-generate-the-BOM-and-Centroid-file-from-KiCAD)
(reviewed 2026-11-22).

Regenerate from the project directory with:

```sh
python3 export_jlcpcb.py
python3 -m unittest test_export_jlcpcb.py
```

No PCB, schematic, original purchasing BOM or original KiCad placements are
modified by this exporter.
