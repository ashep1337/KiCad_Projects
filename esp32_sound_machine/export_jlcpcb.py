"""Format existing KiCad SMT placements and purchasing BOM for JLCPCB."""
import csv
from decimal import Decimal
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
CPL_FIELDS = ["Designator", "Mid X", "Mid Y", "Rotation", "Layer"]
BOM_FIELDS = ["Comment", "Designator", "Footprint", "JLCPCB Part #"]
REVIEW_FIELDS = ["Designator", "Quantity", "Value", "Footprint", "Manufacturer", "MPN", "Reason"]


def load_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def number(text):
    value = Decimal(text)
    if not value.is_finite():
        raise ValueError(f"Non-finite placement number: {text}")
    return value


def convert(base=BASE):
    placements = load_csv(base / "assembly" / "positions_smd.csv")
    purchasing = load_csv(base / "bom.csv")
    source_refs = {}
    for row in purchasing:
        refs = [ref.strip() for ref in row["References"].split(",")]
        if len(refs) != int(row["Quantity"]):
            raise ValueError(f"BOM quantity mismatch: {row['References']}")
        for ref in refs:
            if ref in source_refs:
                raise ValueError(f"Duplicate BOM reference: {ref}")
            source_refs[ref] = row

    cpl = []
    smt_refs = set()
    for row in placements:
        ref = row["Ref"]
        if ref in smt_refs:
            raise ValueError(f"Duplicate SMT placement: {ref}")
        if ref not in source_refs:
            raise ValueError(f"Placement absent from BOM: {ref}")
        source = source_refs[ref]
        if source["Assembly"].upper().startswith("OFFBOARD"):
            raise ValueError(f"Off-board part in SMT placements: {ref}")
        if source["Footprint"].split(":", 1)[-1] != row["Package"]:
            raise ValueError(f"Placement/BOM footprint mismatch: {ref}")
        if row["Side"].lower() not in ("top", "bottom"):
            raise ValueError(f"Unsupported board side: {row['Side']}")
        smt_refs.add(ref)
        rotation = (number(row["Rot"]) % 360 + 360) % 360
        cpl.append({
            "Designator": ref,
            # Preserve KiCad's Cartesian coordinates and absolute origin.
            # No second Y flip, centring shift or guessed part-library offset.
            "Mid X": f"{number(row['PosX']):.6f}",
            "Mid Y": f"{number(row['PosY']):.6f}",
            "Rotation": f"{rotation:.6f}",
            "Layer": row["Side"].lower(),
        })

    bom = []
    review = []
    matched = 0
    for source in purchasing:
        refs = [ref.strip() for ref in source["References"].split(",") if ref.strip() in smt_refs]
        if not refs:
            continue
        code = source["LCSC"].strip()
        if code and not re.fullmatch(r"C[0-9]+", code):
            raise ValueError(f"Invalid LCSC code for {refs}: {code}")
        footprint = source["Footprint"].split(":", 1)[-1]
        bom.append({
            "Comment": source["Value"],
            "Designator": ",".join(refs),
            "Footprint": footprint,
            "JLCPCB Part #": code,
        })
        if code:
            matched += len(refs)
        else:
            review.append({
                "Designator": ",".join(refs),
                "Quantity": len(refs),
                "Value": source["Value"],
                "Footprint": footprint,
                "Manufacturer": source["Manufacturer"],
                "MPN": source["MPN"],
                "Reason": "No verified LCSC code recorded; select exact MPN or approve a substitution",
            })

    bom_refs = {ref for row in bom for ref in row["Designator"].split(",")}
    if bom_refs != smt_refs:
        raise ValueError("SMT BOM and CPL reference sets differ")
    output = base / "assembly" / "jlcpcb"
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "cpl.csv", CPL_FIELDS, cpl)
    write_csv(output / "bom.csv", BOM_FIELDS, bom)
    write_csv(output / "parts_to_match.csv", REVIEW_FIELDS, review)
    return {
        "placements": len(cpl), "bom_groups": len(bom),
        "parts_with_recorded_lcsc": matched,
        "parts_needing_selection": len(cpl) - matched,
        "groups_needing_selection": len(review),
    }


if __name__ == "__main__":
    print(convert())
