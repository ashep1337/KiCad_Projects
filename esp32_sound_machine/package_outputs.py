"""Package checked prototype outputs; run after exporting through KiCad MCP."""
import csv
import hashlib
import json
from pathlib import Path
import zipfile
from export_jlcpcb import convert

BASE = Path(__file__).resolve().parent
board = BASE / "esp32_sound_machine.kicad_pcb"
audit = json.loads((BASE / "board_audit.json").read_text())
assert audit["board_sha256"] == hashlib.sha256(board.read_bytes()).hexdigest()
assert json.loads((BASE / "esp32_sound_machine_drc_violations.json").read_text())["total_violations"] == 0
assert convert(BASE)["placements"] == 59
for name, count in (("positions_all.csv", 70), ("positions_smd.csv", 59)):
    with (BASE / "assembly" / name).open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == count
    assert not any(row["Ref"] == "SW1" or row["Ref"].startswith("MH") for row in rows)

fab = BASE / "fabrication"
gerbers = sorted((fab / "gerbers").iterdir())
assert sum(p.suffix in (".gtl", ".gbl", ".g1", ".g2") for p in gerbers) == 4
assert len([p for p in gerbers if p.suffix == ".drl"]) == 2
fab_zip = fab / "esp32_sound_machine_revA_prototype_gerbers.zip"
with zipfile.ZipFile(fab_zip, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in gerbers:
        archive.write(path, path.name)
    archive.write(BASE / "manufacturing.md", "manufacturing_notes.md")

names = [
    "README.md", "manufacturing.md", "sourcing.md", "bom.csv", "validation.txt",
    "audit_board.py", "board_audit.json", "validate_design.py", "prepare_footprints.py",
    "package_outputs.py", "export_jlcpcb.py", "test_export_jlcpcb.py",
    "prepare_outward_connectors.py", "validate_outward_connectors.py", "refresh_outputs.py",
    "routing_baseline.kicad_pcb",
    "esp32_sound_machine.kicad_pro", "esp32_sound_machine.kicad_pcb",
    "esp32_sound_machine.kicad_dru", "esp32_sound_machine.kicad_sch",
    "power.kicad_sch", "mcu_usb.kicad_sch", "audio_sd.kicad_sch",
    "controls_led.kicad_sch", "esp32_sound_machine.pdf", "esp32_sound_machine.net",
    "SoundMachine.kicad_sym", "sym-lib-table", "fp-lib-table",
    "final_drc.rpt", "final_drc_refilled.rpt", "esp32_sound_machine_drc_violations.json",
    "final_drc_native.json", "final_erc.json",
]
files = [BASE / name for name in names]
for folder in ("SoundMachine.pretty", "assembly", "fabrication", "review"):
    files.extend(path for path in (BASE / folder).rglob("*") if path.is_file())
manifest = {
    "status": "2026-11-30 outward-connector prototype; fabricator impedance review, assembly rotations and hardware testing required",
    "sha256": {
        str(path.relative_to(BASE)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(set(files))
    },
}
manifest_path = BASE / "release_manifest.json"
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
files.append(manifest_path)
output = BASE / "esp32_sound_machine_revA_design.zip"
with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(set(files)):
        archive.write(path, "esp32_sound_machine/" + str(path.relative_to(BASE)))
print(f"Gerbers: {fab_zip}")
print(f"Design package: {output}")
print(f"Manifest: {manifest_path}")
