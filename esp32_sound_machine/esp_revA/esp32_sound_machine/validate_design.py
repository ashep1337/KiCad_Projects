"""Check the KiCad-MCP-exported XML netlist and purchasing BOM."""

import csv
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
root = ET.parse(BASE / "esp32_sound_machine.net").getroot()
components = {c.attrib["ref"]: c for c in root.findall("./components/comp")}
pin_nets = {}
for net in root.findall("./nets/net"):
    for node in net.findall("node"):
        pin_nets[(node.attrib["ref"], node.attrib["pin"])] = net.attrib["name"]

checks = []


def expect(net, *pins):
    for ref, pin in pins:
        actual = pin_nets.get((ref, str(pin)))
        assert actual == net, f"{ref}.{pin}: expected {net}, got {actual}"
    checks.append(f"PASS {net}: {len(pins)} critical pins")


expect("5V_IN", ("J1", 1), ("F1", 1))
expect("5V_FUSED", ("F1", 2), ("Q1", 2))
expect("5V_REV", ("Q1", 3), ("J2", 1))
expect("5V_MAIN", ("J2", 2), ("U2", 2), ("U2", 3),
       ("U3", 7), ("U3", 8), ("U4", 5), ("J6", 1),
       ("C1", 1), ("C32", 1), ("C55", 1))
expect("REV_GATE", ("Q1", 1), ("R1", 1))
expect("BUCK_SW", ("U2", 5), ("L1", 1), ("C6", 2))
expect("BUCK_BST", ("U2", 6), ("C6", 1))
expect("3V3", ("L1", 2), ("U2", 1), ("U1", 2), ("J7", 4))
expect("GND", ("J1", 2), ("U2", 4), ("U1", 1), ("U1", 40),
       ("U1", 41), ("U3", 2), ("U3", 3), ("U3", 11), ("U3", 15),
       ("U3", 17), ("U4", 1), ("U4", 3), ("J6", 3), ("J7", 6),
       ("J7", 9), ("J7", "SH"), ("R1", 2))
expect("ESP_EN", ("U1", 3), ("R10", 2), ("C12", 1), ("SW6", 1))
expect("ESP_BOOT", ("U1", 27), ("R11", 2), ("SW7", 1))
expect("SD_CS", ("U1", 4), ("J7", 2), ("R34", 2))
expect("SD_MOSI", ("U1", 5), ("J7", 3), ("R35", 2))
expect("SD_SCK_IO", ("U1", 6), ("R40", 1))
expect("SD_SCK", ("R40", 2), ("J7", 5))
expect("SD_MISO", ("U1", 7), ("J7", 7), ("R36", 2))
expect("SD_DAT1", ("J7", 8), ("R37", 2))
expect("SD_DAT2", ("J7", 1), ("R38", 2))
expect("SD_DETECT", ("U1", 10), ("J7", 10), ("R39", 2))
expect("I2S_BCLK", ("U1", 12), ("R32", 1))
expect("I2S_LRCLK", ("U1", 17), ("R33", 1))
expect("I2S_DOUT", ("U1", 18), ("R31", 1))
expect("AMP_BCLK", ("R32", 2), ("U3", 16))
expect("AMP_LRCLK", ("R33", 2), ("U3", 14))
expect("AMP_DIN", ("R31", 2), ("U3", 1))
expect("AMP_ENABLE", ("U1", 19), ("U3", 4), ("R30", 1))
expect("SPK_P", ("U3", 9), ("J5", 1))
expect("SPK_N", ("U3", 10), ("J5", 2))
expect("LED_DATA_3V3", ("U1", 20), ("U4", 2), ("R54", 1))
expect("LED_BUF", ("U4", 4), ("R55", 1))
expect("LED_DIN", ("R55", 2), ("J6", 2))
for net, pin, i in [
    ("BTN_MODE", 21, 0), ("BTN_NEXT", 22, 1),
    ("BTN_VOLUME", 8, 2), ("BTN_LIGHT", 9, 3),
]:
    expect(net, ("U1", pin), (f"R{50+i}", 2),
           (f"C{50+i}", 1), (f"SW{2+i}", 1))
expect("USB_VBUS", ("J3", "A4"), ("J3", "A9"), ("J3", "B4"),
       ("J3", "B9"), ("U5", 5), ("R16", 1))
expect("USB_PRESENT", ("R16", 2), ("R17", 1), ("C14", 1), ("U1", 11))
expect("USB_DP", ("J3", "A6"), ("J3", "B6"), ("U5", 1),
       ("U5", 6), ("R14", 1))
expect("USB_DM", ("J3", "A7"), ("J3", "B7"), ("U5", 3),
       ("U5", 4), ("R15", 1))
expect("USB_DP_MCU", ("R14", 2), ("U1", 14))
expect("USB_DM_MCU", ("R15", 2), ("U1", 13))
expect("USB_CC1", ("J3", "A5"), ("R12", 1))
expect("USB_CC2", ("J3", "B5"), ("R13", 1))
checks.append("PASS USB VBUS, switched 5V and 3V3 are distinct nets")

# These are the default system libraries used by this project.
footprint_root = Path("/usr/share/kicad/footprints")
for ref, comp in components.items():
    footprint = comp.findtext("footprint", "")
    if not footprint:
        assert ref == "SW1", f"Missing footprint on PCB component {ref}"
        continue
    library, name = footprint.split(":", 1)
    library_root = BASE if library == "SoundMachine" else footprint_root
    path = library_root / f"{library}.pretty" / f"{name}.kicad_mod"
    assert path.is_file(), f"Missing footprint: {ref}: {path}"
    pads = set(re.findall(r'\(pad\s+"([^"]*)"', path.read_text()))
    used_pins = {pin for r, pin in pin_nets if r == ref}
    assert used_pins <= pads, f"{ref}: netlisted pins missing pads: {used_pins-pads}"
checks.append("PASS all assigned footprints exist and cover netlisted pin numbers")

with (BASE / "bom.csv").open(newline="") as file:
    rows = list(csv.DictReader(file))
assert all(row["Manufacturer"] and row["MPN"] for row in rows)
assert all(row["Footprint"] or row["References"] == "SW1" for row in rows)
assert any(row["References"] == "SW1" and "OFFBOARD" in row["Assembly"] for row in rows)
for row in rows:
    for ref in row["References"].split(","):
        comp = components[ref]
        fields = {f.attrib["name"]: f.text or "" for f in comp.findall("./fields/field")}
        assert row["Footprint"] == comp.findtext("footprint", ""), f"BOM footprint mismatch: {ref}"
        assert row["MPN"] == fields.get("MPN", ""), f"BOM MPN mismatch: {ref}"
        assert row["Manufacturer"] == fields.get("Manufacturer", ""), f"BOM manufacturer mismatch: {ref}"
checks.append("PASS BOM footprint, manufacturer and MPN match every schematic component")
checks.append(f"PASS BOM: {len(rows)} grouped lines; all have manufacturer and MPN")
checks.append(f"PASS purchasing quantity: {sum(int(r['Quantity']) for r in rows)} components, including off-board SW1")
erc = json.loads((BASE / "final_erc.json").read_text())
assert not any(sheet["violations"] for sheet in erc["sheets"]), "Schematic ERC findings remain"
checks.append(f"PASS KiCad CLI ERC: 0 errors, 0 warnings ({erc['date']})")
if (BASE / "esp32_sound_machine_drc_violations.json").exists():
    drc = json.loads((BASE / "esp32_sound_machine_drc_violations.json").read_text())
    assert drc["total_violations"] == 0, "PCB DRC/parity findings remain"
    checks.append(f"PASS KiCad CLI DRC: 0 errors, warnings, unconnected pads and schematic-parity issues ({drc['timestamp']})")
checks.append("LIMIT: connectivity checks do not validate PCB layout, stock or physical operation")
report = "\n".join(checks) + "\n"
(BASE / "validation.txt").write_text(report)
print(report)
