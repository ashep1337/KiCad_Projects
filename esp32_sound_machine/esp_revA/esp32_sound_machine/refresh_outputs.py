"""Recheck and regenerate the outward-connector Rev-A release outputs."""
from pathlib import Path
from collections import Counter
import json
import subprocess

BASE = Path(__file__).resolve().parent
PCB = str(BASE / "esp32_sound_machine.kicad_pcb")
SCH = str(BASE / "esp32_sound_machine.kicad_sch")


def cli(*args):
    subprocess.run(["kicad-cli", *map(str, args)], check=True, cwd=BASE)


cli("sch", "erc", "--exit-code-violations", "--format", "json",
    "-o", BASE / "final_erc.json", SCH)
cli("pcb", "drc", "--refill-zones", "--save-board", "--schematic-parity",
    "--exit-code-violations", "--format", "json",
    "-o", BASE / "final_drc_native.json", PCB)
cli("pcb", "drc", "--schematic-parity", "--exit-code-violations",
    "-o", BASE / "final_drc.rpt", PCB)
cli("pcb", "drc", "--refill-zones", "--schematic-parity", "--exit-code-violations",
    "-o", BASE / "final_drc_refilled.rpt", PCB)
raw = json.loads((BASE / "final_drc_native.json").read_text())
findings = sum((raw[k] for k in ("violations", "unconnected_items", "schematic_parity")), [])
assert not findings
summary = {
    "board": PCB, "timestamp": raw["date"],
    "total_violations": len(findings),
    "violation_counts": dict(Counter(v["type"] for v in findings)),
    "severity_counts": {"error": 0, "warning": 0, "info": 0},
    "category_counts": {k: len(raw[k]) for k in ("violations", "unconnected_items", "schematic_parity")},
    "violations": findings, "native_report": "final_drc_native.json",
}
(BASE / "esp32_sound_machine_drc_violations.json").write_text(json.dumps(summary, indent=2) + "\n")
cli("sch", "export", "netlist", "--format", "kicadxml", "-o", BASE / "esp32_sound_machine.net", SCH)
cli("sch", "export", "pdf", "-o", BASE / "esp32_sound_machine.pdf", SCH)
for filename, extra in (("positions_all.csv", []), ("positions_smd.csv", ["--smd-only"])):
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", *extra,
        "-o", BASE / "assembly" / filename, PCB)
cli("pcb", "export", "gerbers", "--layers",
    "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts",
    "--subtract-soldermask", "-o", str(BASE / "fabrication/gerbers") + "/", PCB)
cli("pcb", "export", "drill", "--excellon-separate-th", "--generate-map",
    "--map-format", "pdf", "-o", str(BASE / "fabrication/gerbers") + "/", PCB)
cli("pcb", "export", "gerbers", "--layers", "F.Paste",
    "-o", str(BASE / "assembly/stencil") + "/", PCB)
cli("pcb", "export", "pdf", "--mode-single", "--layers", "F.Fab,F.SilkS,Edge.Cuts",
    "--black-and-white", "--sketch-pads-on-fab-layers", "--exclude-value",
    "-o", BASE / "assembly/esp32_sound_machine-assembly_top.pdf", PCB)
cli("pcb", "export", "pdf", "--mode-multipage", "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu",
    "--common-layers", "Edge.Cuts", "-o", BASE / "review/esp32_sound_machine-copper_layers.pdf", PCB)
for name, layers in (("top_silkscreen", "F.SilkS,Edge.Cuts"), ("top_copper", "F.Cu,Edge.Cuts")):
    cli("pcb", "export", "svg", "--mode-single", "--page-size-mode", "2",
        "--layers", layers, "-o", BASE / f"review/{name}.svg", PCB)
    subprocess.run(["rsvg-convert", "-w", "1800", "-o",
                    str(BASE / f"review/{name}.png"),
                    str(BASE / f"review/{name}.svg")], check=True)
subprocess.run(["rsvg-convert", "-w", "1800", "-b", "white", "-o",
                str(BASE / "esp32_sound_machine_2d_view.png"),
                str(BASE / "review/top_silkscreen.svg")], check=True)
cli("pcb", "export", "step", "--force",
    "-o", BASE / "review/esp32_sound_machine.step", PCB)
cli("pcb", "render", "--side", "top", "--quality", "basic", "--width", "1800",
    "--height", "1400", "--background", "opaque",
    "-o", BASE / "review/outward_connectors_top.png", PCB)
print("Checked and refreshed fabrication/assembly/review exports; run audits and package_outputs.py next.")
