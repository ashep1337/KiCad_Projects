"""One-time migration from the original Rev-A connector layout.

Run with /usr/bin/python3. Refuses an already migrated input. Refill/check/export
with KiCad afterwards. Pin numbers and schematic UUID paths are preserved.
"""
from pathlib import Path
import pcbnew

BASE = Path(__file__).resolve().parent
BOARD = BASE / "esp32_sound_machine.kicad_pcb"
PROJECT = BASE / "esp32_sound_machine.kicad_pro"
# SWIG SaveBoard can serialize default project settings; preserve the real rules.
project_bytes = PROJECT.read_bytes()
b = pcbnew.LoadBoard(str(BOARD))
fps = {f.GetReference(): f for f in b.GetFootprints()}
assert abs(fps["J1"].GetOrientationDegrees()) < .001, "Already migrated; refusing"
assert "Vertical" in fps["J4"].GetFPIDAsString()


def point(x, y):
    return pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6))


def replace(ref, library, name, angle, position, mpn):
    old = fps[ref]
    new = pcbnew.FootprintLoad(f"/usr/share/kicad/footprints/{library}.pretty", name)
    assert new
    new.SetFPIDAsString(f"{library}:{name}")
    new.SetUuid(old.m_Uuid)
    new.SetPath(old.GetPath())
    for field in old.GetFields():
        new.SetField(field.GetName(), field.GetText())
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetField("MPN", mpn)
    new.SetField("Footprint", f"{library}:{name}")
    new.SetOrientationDegrees(angle)
    new.SetPosition(point(*position))
    previous = {p.GetNumber(): p for p in old.Pads()}
    for pad in new.Pads():
        source = previous[pad.GetNumber()]
        pad.SetNet(source.GetNet())
        pad.SetPinFunction(source.GetPinFunction())
        pad.SetPinType(source.GetPinType())
        pad.SetUuid(source.m_Uuid)
    for field in new.GetFields():
        field.SetVisible(False)
    b.Remove(old)
    b.Add(new)
    fps[ref] = new


# Face the power entry north; move 0.8 mm north to retain rear-body clearance.
fps["J1"].SetOrientationDegrees(180)
fps["J1"].SetPosition(point(129.28, 55.0))

# The JST right-angle parts have exactly the original electrical pad centres.
replace("J5", "Connector_JST", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal",
        90, (134, 88.5), "S2B-XH-A(LF)(SN)")
replace("J6", "Connector_JST", "JST_XH_S3B-XH-A_1x03_P2.50mm_Horizontal",
        90, (134.5, 102), "S3B-XH-A(LF)(SN)")
# Right-angle pin header faces west. Reverses top-to-bottom order, not pin nets.
replace("J4", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Horizontal",
        180, (68.8, 66.12), "TSW-104-07-G-S-RA")
notes = {
    "J4": "Right-angle service header, facing left. Pins 1-4: GND, MCU TX, MCU RX, 3V3; top-to-bottom on PCB: 3V3, RX, TX, GND. Do not power board through this header.",
    "J5": "Right-angle connector facing right, housing overhangs PCB. Bridge speaker output. Neither terminal is GND. Verify existing speaker rated power.",
    "J6": "Right-angle connector facing right, housing overhangs PCB. Pin 1 +5V, pin 2 DIN, pin 3 GND. Top-to-bottom: GND, DIN, +5V. Confirm ring wire order.",
}
for ref, note in notes.items():
    fps[ref].SetField("Notes", note)

# Keep off-board housing details in the assembly drawing, not clipped silkscreen.
for ref in ("J1", "J5", "J6"):
    for item in fps[ref].GraphicalItems():
        if item.GetLayer() != pcbnew.F_SilkS:
            continue
        box = item.GetBoundingBox()
        if box.GetRight() > 139450000 or box.GetTop() < 50550000:
            item.SetLayer(pcbnew.F_Fab)
    # Project-local variants change artwork only, never electrical pad geometry.
    f = fps[ref]
    name = str(f.GetFPID().GetLibItemName()) + "_Edge"
    f.SetFPIDAsString("SoundMachine:" + name)
    f.SetField("Footprint", "SoundMachine:" + name)
    library_copy = pcbnew.Cast_to_FOOTPRINT(f.Duplicate(False))
    library_copy.SetOrientationDegrees(0)
    library_copy.SetPosition(point(0, 0))
    library_copy.SetReference("REF**")
    pcbnew.FootprintSave(str(BASE / "SoundMachine.pretty"), library_copy)
    assert (BASE / "SoundMachine.pretty" / (name + ".kicad_mod")).is_file()

# Replace only affected routing branches. Everything else is kept intact.
remove = {
    "61c5fb4d-fa8b-4909-bab0-b71355f1d7ac",  # old J4 TX escape
    "d9585ab7-7164-4263-b624-bc02b273d036",  # old J4 TX horizontal branch
    "71ae5909-44cb-4733-b63e-0a3b974d5482",  # old J4 RX escape
    "96de7e14-5a35-4fe8-a0f2-70b74c4da352",  # old J4 3V3 front branch
    "12631a1a-39e2-4856-a8f8-67b61f388937",  # old J4 3V3 back branch
}
for track in list(b.GetTracks()):
    if track.GetNetname() == "5V_IN" or track.m_Uuid.AsString() in remove:
        b.Remove(track)
    elif isinstance(track, pcbnew.PCB_VIA) and track.GetNetname() == "GND":
        p = track.GetPosition()
        if p == point(69.95, 57.95):
            track.SetPosition(point(70.8, 55.8))
        elif p == point(69.95, 63.95):
            track.SetPosition(point(70.8, 65.5))


def route(net, layer, width, points):
    for start, end in zip(points, points[1:]):
        if start == end:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetNet(b.FindNet(net))
        t.SetLayer(layer)
        t.SetWidth(round(width * 1e6))
        t.SetStart(point(*start))
        t.SetEnd(point(*end))
        b.Add(t)


route("5V_IN", pcbnew.F_Cu, 1.5,
      [(129.28, 55), (129.28, 57.5), (131.28, 59.5),
       (132, 59.5), (133.5, 61), (136, 63.955)])
route("UART_TX", pcbnew.B_Cu, .2,
      [(68.8, 63.58), (71, 63.58), (74, 60.58),
       (74, 59.155), (91.0165, 59.155)])
route("UART_RX", pcbnew.F_Cu, .2,
      [(67.4046, 57.1754), (67.4046, 59.6446), (68.8, 61.04)])
route("3V3", pcbnew.F_Cu, .5,
      [(68.8, 58.5), (70.5, 58.5), (72.5, 60.5),
       (72.5, 63.825), (74.795, 66.12)])
route("3V3", pcbnew.F_Cu, .5,
      [(64.4372, 69.5572), (64.9944, 69), (71.915, 69), (74.795, 66.12)])
via = pcbnew.PCB_VIA(b)
via.SetPosition(point(64.4372, 69.5572))
via.SetWidth(600000)
via.SetDrill(300000)
via.SetViaType(pcbnew.VIATYPE_THROUGH)
via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
via.SetNet(b.FindNet("3V3"))
via.SetFrontTentingMode(pcbnew.TENTING_MODE_TENTED)
via.SetBackTentingMode(pcbnew.TENTING_MODE_TENTED)
b.Add(via)

for text in b.GetDrawings():
    if not isinstance(text, pcbnew.PCB_TEXT):
        continue
    p = text.GetPosition()
    if text.GetText() == "+5V" and p.y < 65000000:
        text.SetPosition(point(129.28, 59.25))
    elif text.GetText() == "5V ONLY / 3A":
        text.SetPosition(point(113.8, 53.5))
    elif text.GetText() == "GND" and p.x > 120000000 and p.y < 65000000:
        text.SetPosition(point(124.2, 59.25))
    elif p.x < 62000000 and text.GetText() in ("GND", "TX", "RX", "3V3"):
        # Labels inside the connector body are not readable. Put them inboard.
        ys = {"3V3": 58.5, "RX": 61.04, "TX": 63.58, "GND": 66.12}
        text.SetPosition(point(72.2, ys[text.GetText()]))

b.BuildConnectivity()
pcbnew.SaveBoard(str(BOARD), b)
PROJECT.write_bytes(project_bytes)
print("Saved outward-facing J1/J2/J4/J5/J6; J3 USB remains west-facing.")
