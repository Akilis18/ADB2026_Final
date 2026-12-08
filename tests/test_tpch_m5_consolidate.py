from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import tpch_m5_consolidate as closure


class ClosureTests(unittest.TestCase):
    def test_changed_input_is_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "source.json"
            expected = {"source.json": sha256(b"original").hexdigest()}
            artifact.write_bytes(b"original")
            closure.verify(root, expected)
            artifact.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Fingerprint mismatch: source.json"):
                closure.verify(root, expected)

    def test_fastest_counts_ignore_missing_successful_medians(self):
        rows = [
            dict(scale=scale, stage=stage, query=query,
                 median_fetch_ns=None if (scale, stage, query) == ("1", "s0", 17) else index)
            for scale in closure.SCALES
            for query in range(1, 23)
            for index, stage in enumerate(closure.STAGES)
        ]
        counts = closure.fastest(rows)
        self.assertEqual(dict(counts["0.01"]), {"s0": 22, "s1": 0, "s2": 0})
        self.assertEqual(dict(counts["1"]), {"s0": 21, "s1": 1, "s2": 0})
