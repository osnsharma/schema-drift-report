import unittest

from drift.report import build_report


class VerdictTest(unittest.TestCase):
    def test_clean_report_says_so(self):
        report = build_report([{"a": 1}], [{"a": 2}])
        self.assertEqual(report.verdict, "no breaking change, 0 benign")
        self.assertIn("no drift", report.describe())

    def test_breaking_verdict_counts_every_severity(self):
        report = build_report([{"a": 1}], [{"a": "1"}])
        self.assertEqual(report.verdict, "1 breaking change(s), 0 risky, 0 benign")

    def test_risky_verdict_leads_with_no_breaking(self):
        report = build_report([{"s": "a"}, {"s": "b"}], [{"s": "a"}])
        self.assertEqual(report.verdict, "no breaking change, 1 risky, 0 benign")

    def test_of_filters_by_severity(self):
        report = build_report([{"a": 1, "b": 2}], [{"a": 1.0}])
        self.assertEqual(len(report.of("breaking")), 1)
        self.assertEqual(len(report.of("benign")), 1)

    def test_describe_lists_row_counts_and_header(self):
        text = build_report([{"a": 1}], [{"a": "1"}]).describe()
        self.assertIn("1 rows before, 1 rows after", text)
        self.assertIn("severity", text)
        self.assertIn("verdict:", text)


if __name__ == "__main__":
    unittest.main()
