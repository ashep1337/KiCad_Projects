"""Check the JLCPCB formatting without changing the CAD or source exports."""
import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from export_jlcpcb import BASE, BOM_FIELDS, CPL_FIELDS, convert, load_csv


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        (self.base / "assembly").mkdir()
        for name in ("bom.csv", "assembly/positions_smd.csv"):
            (self.base / name).write_bytes((BASE / name).read_bytes())

    def test_export_matches_sources(self):
        result = convert(self.base)
        self.assertEqual(result, {
            "placements": 59, "bom_groups": 26, "parts_with_recorded_lcsc": 6,
            "parts_needing_selection": 53, "groups_needing_selection": 20,
        })
        output = self.base / "assembly/jlcpcb"
        cpl = load_csv(output / "cpl.csv")
        bom = load_csv(output / "bom.csv")
        self.assertEqual(list(cpl[0]), CPL_FIELDS)
        self.assertEqual(list(bom[0]), BOM_FIELDS)
        by_ref = {row["Designator"]: row for row in cpl}
        for source in load_csv(self.base / "assembly/positions_smd.csv"):
            row = by_ref[source["Ref"]]
            self.assertEqual(row["Mid X"], source["PosX"])
            self.assertEqual(row["Mid Y"], source["PosY"])
            self.assertEqual(row["Layer"], "top")
            self.assertTrue(0 <= float(row["Rotation"]) < 360)
        self.assertEqual(by_ref["J3"]["Rotation"], "270.000000")
        self.assertEqual(by_ref["U5"]["Rotation"], "180.000000")
        self.assertEqual(
            set(by_ref), {ref for row in bom for ref in row["Designator"].split(",")}
        )
        self.assertNotIn("SW1", by_ref)
        self.assertNotIn("J1", by_ref)
        for row in bom:
            source = next(
                source for source in load_csv(self.base / "bom.csv")
                if row["Designator"].split(",")[0] in source["References"].split(",")
            )
            self.assertEqual(row["JLCPCB Part #"], source["LCSC"])

    def test_duplicate_placements_rejected(self):
        path = self.base / "assembly/positions_smd.csv"
        text = path.read_text()
        path.write_text(text + text.splitlines()[1] + "\n")
        with self.assertRaisesRegex(ValueError, "Duplicate SMT placement"):
            convert(self.base)

    def test_unknown_reference_rejected(self):
        path = self.base / "assembly/positions_smd.csv"
        path.write_text(path.read_text().replace('"C1",', '"C999",', 1))
        with self.assertRaisesRegex(ValueError, "Placement absent from BOM"):
            convert(self.base)

    def test_sources_unchanged_and_repeatable(self):
        paths = [self.base / "bom.csv", self.base / "assembly/positions_smd.csv"]
        before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        convert(self.base)
        outputs = sorted((self.base / "assembly/jlcpcb").glob("*.csv"))
        first = [path.read_bytes() for path in outputs]
        convert(self.base)
        self.assertEqual(first, [path.read_bytes() for path in outputs])
        self.assertEqual(before, [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths])


if __name__ == "__main__":
    unittest.main()
