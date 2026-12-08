from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest


RENDER = run_path(str(Path(__file__).resolve().parents[1] / "analysis/m6/render.py"))


class ResearchRenderingTests(unittest.TestCase):
    def test_missing_median_stays_missing_and_is_not_transformed(self):
        rows = [dict(stage=stage, query=query, value=None if (stage, query) == ("s0", 17) else 2)
                for stage in RENDER["STAGES"] for query in range(1, 23)]
        grid = RENDER["values_grid"](rows, "value", lambda value: value / 2)
        self.assertIsNone(grid[0][16])
        self.assertEqual(grid[1][16], 1)
        with self.assertRaisesRegex(ValueError, "66 unique"):
            RENDER["values_grid"](rows[:-1] + [rows[0]], "value", lambda value: value)

    def test_redundancy_joins_by_scale_and_design(self):
        a = dict(scale="0.01", stage="s1")
        b = dict(scale="1", stage="s1")
        report = {"redundancy": [a, b],
                  "redundant_payload": [dict(b, redundant_payload_bytes=200), dict(a, redundant_payload_bytes=2)]}
        rows = RENDER["redundancy_rows"](report)
        self.assertEqual([r["redundant_payload_bytes"] for r in rows], [2, 200])

    def test_rejects_unaccepted_input_before_loading_it(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "final-evidence.json"
            path.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unaccepted evidence fingerprint"):
                RENDER["evidence"](root)
