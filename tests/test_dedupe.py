import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crm_dedupe import normalize_email, normalize_phone, dedupe  # noqa: E402
from crm_dedupe.cli import main  # noqa: E402

ROWS = [
    {"name": "Jane Doe", "email": "Jane.Doe+news@gmail.com", "phone": "", "company": "Acme"},
    {"name": "Doe Jane", "email": "janedoe@gmail.com", "phone": "+1 (555) 010-2000", "company": ""},
    {"name": "John Smith", "email": "john@acme.io", "phone": "555-010-2000", "company": "Acme"},
    {"name": "Jon Smith", "email": "", "phone": "", "company": "Acme"},
    {"name": "Alice Ray", "email": "alice@ray.dev", "phone": "", "company": "Ray"},
]


class DedupeTests(unittest.TestCase):
    def test_normalizers(self):
        self.assertEqual(normalize_email(" A.B+x@GoogleMail.com "), "ab@gmail.com")
        self.assertEqual(normalize_email("a.b+x@outlook.com"), "a.b+x@outlook.com")
        self.assertEqual(normalize_phone("01712-345678", "880"), "8801712345678")
        self.assertEqual(normalize_phone("0044 20 7946 0000"), "442079460000")
        self.assertEqual(normalize_phone("123"), "")

    def test_clusters_chain_through_email_phone_and_name(self):
        out, clusters = dedupe(ROWS, name_threshold=0.8)
        # rows 0,1 share gmail; 1,2 share phone; 2,3 fuzzy name in same company
        self.assertEqual(sorted(map(sorted, clusters)), [[0, 1, 2, 3]])
        self.assertEqual(len(out), 2)
        merged = out[0]
        self.assertTrue(merged["phone"] and merged["email"] and merged["company"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst, rep = (str(Path(d, n)) for n in ("in.csv", "out.csv", "rep.csv"))
            with open(src, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(ROWS[0]))
                w.writeheader()
                w.writerows(ROWS)
            self.assertEqual(main([src, "-o", dst, "--report", rep, "--threshold", "0.8"]), 0)
            with open(dst) as f:
                self.assertEqual(len(list(csv.DictReader(f))), 2)
            with open(rep) as f:
                self.assertEqual(len(list(csv.DictReader(f))), 4)


if __name__ == "__main__":
    unittest.main()
