"""Read-only physical checks complementing KiCad DRC. Run with /usr/bin/python3."""
import collections
import heapq
import hashlib
import json
import math
from pathlib import Path
import pcbnew

BASE = Path(__file__).resolve().parent
board = pcbnew.LoadBoard(str(BASE / "esp32_sound_machine.kicad_pcb"))
footprints = list(board.GetFootprints())
tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
copper = {layer for layer in board.GetEnabledLayers().Seq() if pcbnew.IsCopperLayer(layer)}
assert len(copper) == 4
assert all(board.GetLayerName(t.GetLayer()) in ("F.Cu", "B.Cu") for t in tracks)
assert min(t.GetWidth() for t in tracks) >= 150000
assert min(v.GetDrill() for v in vias) >= 300000
assert all(v.IsTented(pcbnew.F_Mask) and v.IsTented(pcbnew.B_Mask) for v in vias)

u1 = next(f for f in footprints if f.GetReference() == "U1")
assert all(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in u1.Pads())
assert any(
    set(z.GetLayerSet().Seq()) >= copper and z.GetDoNotAllowTracks()
    and z.GetDoNotAllowVias() for z in u1.Zones()
)
in_pad = []
for via in vias:
    point = via.GetPosition()
    radius = via.GetDrill() / 2
    sample = [point] + [
        pcbnew.VECTOR2I(
            round(point.x + radius * math.cos(i * math.pi / 8)),
            round(point.y + radius * math.sin(i * math.pi / 8)),
        ) for i in range(16)
    ]
    for footprint in footprints:
        for pad in footprint.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and any(pad.HitTest(p) for p in sample):
                in_pad.append(f"{footprint.GetReference()}.{pad.GetNumber()}")
assert not in_pad, f"Via drill overlaps SMD solder land: {in_pad}"

planes = {
    board.GetLayerName(z.GetLayer()): z.GetNetname()
    for z in board.Zones() if not z.GetIsRuleArea()
}
assert planes == {"F.Cu": "GND", "B.Cu": "GND", "In1.Cu": "GND", "In2.Cu": "5V_MAIN"}


def xy(point):
    return (round(point.x / 1e6, 6), round(point.y / 1e6, 6))


def usb_path(net, pin):
    """Centreline shortest path; includes pad-centre links, not package delay."""
    graph = collections.defaultdict(list)

    def link(a, b):
        length = math.dist(a, b)
        graph[a].append((b, length))
        graph[b].append((a, length))

    for track in tracks:
        if track.GetNetname() == net:
            link(xy(track.GetStart()), xy(track.GetEnd()))
    endpoints = list(graph)
    pads = {}
    for footprint in footprints:
        for pad in footprint.Pads():
            if pad.GetNetname() != net:
                continue
            centre = xy(pad.GetPosition())
            pads[(footprint.GetReference(), pad.GetNumber())] = centre
            for endpoint in endpoints:
                point = pcbnew.VECTOR2I(round(endpoint[0]*1e6), round(endpoint[1]*1e6))
                if pad.HitTest(point):
                    link(centre, endpoint)
    source = pads[("J3", pin)]
    target = pads[("R14" if net == "USB_DP" else "R15", "1")]
    queue = [(0, source)]
    distance = {source: 0}
    while queue:
        length, node = heapq.heappop(queue)
        if node == target:
            return round(length, 4)
        if length > distance[node]:
            continue
        for neighbour, edge in graph[node]:
            candidate = length + edge
            if candidate < distance.get(neighbour, float("inf")):
                distance[neighbour] = candidate
                heapq.heappush(queue, (candidate, neighbour))
    raise AssertionError(f"No graph path for {net}/{pin}")


for net, y in (("USB_DP", 73.24), ("USB_DM", 72.76)):
    assert not any(v.GetNetname() == net for v in vias)
    assert any(
        t.GetNetname() == net and abs(t.GetWidth()/1e6-.32) < .00001
        and abs(t.GetStart().x/1e6-66) < .00001
        and abs(t.GetEnd().x/1e6-80) < .00001
        and abs(t.GetStart().y/1e6-y) < .00001
        and abs(t.GetEnd().y/1e6-y) < .00001 for t in tracks
    ), f"USB coupled trunk changed: {net}"

drc = json.loads((BASE / "esp32_sound_machine_drc_violations.json").read_text())
assert drc["total_violations"] == 0
baseline = pcbnew.LoadBoard(str(BASE / "routing_baseline.kicad_pcb"))
before = {
    t.m_Uuid.AsString(): t.GetNetname()
    for t in baseline.GetTracks() if isinstance(t, pcbnew.PCB_VIA)
}
after = {v.m_Uuid.AsString(): v.GetNetname() for v in vias}
changed = [uuid for uuid in before.keys() & after.keys() if before[uuid] != after[uuid]]
assert not changed, f"Baseline via net reassignment: {changed}"
report = {
    "board_sha256": hashlib.sha256((BASE / "esp32_sound_machine.kicad_pcb").read_bytes()).hexdigest(),
    "footprints": len(footprints),
    "tracks": len(tracks),
    "vias": len(vias),
    "copper_layers": [board.GetLayerName(layer) for layer in sorted(copper)],
    "tracks_by_layer": dict(collections.Counter(board.GetLayerName(t.GetLayer()) for t in tracks)),
    "planes": planes,
    "all_vias_tented_both_sides": True,
    "via_drills_in_smd_solder_lands": in_pad,
    "u1_antenna_keepout_on_all_copper": True,
    "baseline_via_net_audit": {
        "compared": len(before.keys() & after.keys()),
        "net_reassignments": changed,
        "removed": len(before.keys() - after.keys()),
        "added": len(after.keys() - before.keys()),
    },
    "usb_trunk": {"length_mm": 14, "width_mm": .32, "gap_mm": .16, "vias": 0},
    "usb_connector_to_series_resistor_mm": {
        pin: usb_path(net, pin) for net, pins in
        (("USB_DP", ("A6", "B6")), ("USB_DM", ("A7", "B7"))) for pin in pins
    },
    "drc_errors_warnings_unconnected_and_parity_issues": 0,
    "limits": [
        "USB path estimates are geometric centreline lengths including pad-centre links.",
        "Connector duplicate-pin branches are not a single matched transmission line.",
        "90-ohm impedance is a target, not a field-solved or fabricated measurement.",
        "No hardware, thermal, EMC or live-stock validation has been performed.",
    ],
}
(BASE / "board_audit.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
