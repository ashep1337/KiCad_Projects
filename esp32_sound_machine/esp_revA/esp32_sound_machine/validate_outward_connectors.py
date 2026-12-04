"""Verify outward cable directions, pad order, library parity and project rules."""
from pathlib import Path
import csv
import json
import pcbnew

BASE = Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(BASE / "esp32_sound_machine.kicad_pcb"))
fps = {f.GetReference(): f for f in b.GetFootprints()}
angles = {"J1": 180, "J2": 90, "J3": 270, "J4": 180,
          "J5": 90, "J6": 90, "J7": 270}
for ref, angle in angles.items():
    assert abs((fps[ref].GetOrientationDegrees() - angle + 180) % 360 - 180) < .001, ref


def order(ref, coordinate):
    pads = sorted((p for p in fps[ref].Pads() if p.GetNumber().isdigit()),
                  key=lambda p: getattr(p.GetPosition(), coordinate))
    return [p.GetNetname() for p in pads]


assert order("J1", "x") == ["GND", "5V_IN"]
assert order("J4", "y") == ["3V3", "UART_RX", "UART_TX", "GND"]
assert order("J5", "y") == ["SPK_N", "SPK_P"]
assert order("J6", "y") == ["GND", "LED_DIN", "5V_MAIN"]
assert "Horizontal" in fps["J4"].GetFPIDAsString()
assert "S2B-XH" in fps["J5"].GetFPIDAsString()
assert "S3B-XH" in fps["J6"].GetFPIDAsString()
for filename in ("positions_all.csv", "positions_smd.csv"):
    with (BASE / "assembly" / filename).open() as f:
        for row in csv.DictReader(f):
            fp = fps[row["Ref"]]
            assert abs(fp.GetPosition().x / 1e6 - float(row["PosX"])) < .00001
            assert abs(-fp.GetPosition().y / 1e6 - float(row["PosY"])) < .00001
            assert abs((fp.GetOrientationDegrees() - float(row["Rot"]) + 180) % 360 - 180) < .00001

settings = json.loads((BASE / "esp32_sound_machine.kicad_pro").read_text())
rules = settings["board"]["design_settings"]["rules"]
assert rules["min_track_width"] == .15 and rules["min_clearance"] == .15
assert rules["min_silk_clearance"] == .1
assert {c["name"] for c in settings["net_settings"]["classes"]} == {
    "Default", "Power3V3", "Power5V", "Speaker", "USB"}

# Verify each electrical footprint's local pad coordinates against its library.
for fp in fps.values():
    nick, name = fp.GetFPIDAsString().split(":", 1)
    directory = BASE if nick == "SoundMachine" else Path("/usr/share/kicad/footprints")
    lib = pcbnew.FootprintLoad(str(directory / (nick + ".pretty")), name)
    assert lib
    fp.SetOrientationDegrees(0)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))  # Throwaway in-memory board; never saved.

    def geometry(f):
        return sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y,
                       p.GetSize().x, p.GetSize().y, p.GetDrillSize().x,
                       p.GetDrillSize().y) for p in f.Pads())
    assert geometry(fp) == geometry(lib), fp.GetReference()

print("PASS outward connector directions, physical pad order, placement exports, "
      "74 library pad geometries and restored project rules")
