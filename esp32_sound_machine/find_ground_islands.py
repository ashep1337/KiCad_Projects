"""Read-only search for ground-stitch positions in disconnected top pours."""
import math
import pcbnew

b = pcbnew.LoadBoard("esp32_sound_machine.kicad_pcb")
scale = 1_000_000
tracks = list(b.GetTracks())
pads = [p for f in b.GetFootprints() for p in f.Pads()]
ground_through = [
    t.GetPosition() for t in tracks
    if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND"
]


def distance_segment(x, y, t):
    a, z = t.GetStart(), t.GetEnd()
    ax, ay, zx, zy = a.x / scale, a.y / scale, z.x / scale, z.y / scale
    dx, dy = zx - ax, zy - ay
    v = max(0, min(1, ((x-ax)*dx + (y-ay)*dy) / (dx*dx+dy*dy))) if dx*dx+dy*dy else 0
    return math.hypot(x-ax-v*dx, y-ay-v*dy)


def valid(x, y, radius):
    for t in tracks:
        if isinstance(t, pcbnew.PCB_VIA):
            pos = t.GetPosition()
            if math.hypot(x-pos.x/scale, y-pos.y/scale) < radius+t.GetWidth(pcbnew.F_Cu)/scale/2+0.2:
                return False
        elif t.GetNetname() != "GND":
            if distance_segment(x, y, t) < radius+t.GetWidth()/scale/2+0.16:
                return False
    for p in pads:
        bb = p.GetBoundingBox()
        margin = 0.25 if p.GetNetname() == "GND" else radius+0.16
        if bb.GetLeft()/scale-margin < x < bb.GetRight()/scale+margin and bb.GetTop()/scale-margin < y < bb.GetBottom()/scale+margin:
            return False
    return True


for zone in b.Zones():
    if zone.GetNetname() != "GND" or zone.GetLayer() != pcbnew.F_Cu:
        continue
    polys = zone.GetFilledPolysList(pcbnew.F_Cu)
    for i in range(polys.OutlineCount()):
        if any(polys.Contains(p, i) for p in ground_through):
            continue
        outline = polys.Outline(i)
        xy = [outline.CPoint(j) for j in range(outline.PointCount())]
        x0, x1 = min(p.x for p in xy)/scale, max(p.x for p in xy)/scale
        y0, y1 = min(p.y for p in xy)/scale, max(p.y for p in xy)/scale
        found = []
        for diameter in (0.6, 0.5):
            radius = diameter/2
            for ix in range(math.ceil(x0*10), math.floor(x1*10)+1):
                for iy in range(math.ceil(y0*10), math.floor(y1*10)+1):
                    x, y = ix/10, iy/10
                    if all(polys.Contains(pcbnew.VECTOR2I(round((x+radius*math.cos(a))*scale), round((y+radius*math.sin(a))*scale)), i)
                           for a in [j*math.pi/8 for j in range(16)]) and valid(x, y, radius):
                        found.append((x, y, diameter))
            if found:
                break
        print("island", i, "bbox", [round(v, 3) for v in (x0,y0,x1,y1)], "candidates", found[:5])
