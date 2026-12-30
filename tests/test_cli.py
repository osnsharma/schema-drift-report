import json
import os
import tempfile
import unittest

from drift.cli import main


class CliTest(unittest.TestCase):
    def write(self, directory, name, rows):
        path = os.path.join(directory, name)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(rows, handle)
        return path

    def test_breaking_drift_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = self.write(tmp, "b.json", [{"a": 1}])
            after = self.write(tmp, "a.json", [{"a": "1"}])
            self.assertEqual(main(["report", "--before", before, "--after", after]), 1)

    def test_clean_snapshot_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = self.write(tmp, "b.json", [{"a": 1}])
            after = self.write(tmp, "a.json", [{"a": 2}])
            self.assertEqual(main(["report", "--before", before, "--after", after]), 0)

    def test_non_list_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = self.write(tmp, "b.json", {"a": 1})
            after = self.write(tmp, "a.json", [{"a": 1}])
            with self.assertRaises(SystemExit):
                main(["report", "--before", before, "--after", after])


if __name__ == "__main__":
    unittest.main()
