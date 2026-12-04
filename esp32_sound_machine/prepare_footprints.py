"""Derive the stock ESP32 land pattern without exposed-pad through holes.

Run with Python 3. Signal lands, paste
windows, antenna keepout, courtyard and 3D model are preserved. Ground
stitching is placed beside, not inside, the exposed solder land on the PCB.
"""
from pathlib import Path
import re

base = Path(__file__).resolve().parent
library = base / "SoundMachine.pretty"
library.mkdir(exist_ok=True)
text = Path(
    "/usr/share/kicad/footprints/RF_Module.pretty/ESP32-S3-WROOM-1.kicad_mod"
).read_text()


def block_end(start):
    depth, quoted, escaped = 0, False, False
    for i in range(start, len(text)):
        c = text[i]
        if escaped:
            escaped = False
        elif c == "\\" and quoted:
            escaped = True
        elif c == '"':
            quoted = not quoted
        elif not quoted:
            depth += (c == "(") - (c == ")")
            if depth == 0:
                return i + 1
    raise ValueError("Unbalanced source footprint")


spans = [(m.start(), block_end(m.start()))
         for m in re.finditer(r'\(pad "41" thru_hole\b', text)]
assert spans
for start, end in reversed(spans):
    text = text[:start] + text[end:]
text = text.replace('(footprint "ESP32-S3-WROOM-1"',
                    '(footprint "ESP32-S3-WROOM-1_NoViaInPad"', 1)
assert set(re.findall(r'\(pad "(\d+)"', text)) == {
    str(n) for n in range(1, 42)
}
destination = library / "ESP32-S3-WROOM-1_NoViaInPad.kicad_mod"
destination.write_text(text)
print(f"Created {destination}; removed {len(spans)} exposed-pad through holes")
