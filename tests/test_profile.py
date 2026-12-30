import unittest

from drift.profile import DISTINCT_LIMIT, SAMPLE_LIMIT, field_types, kind, profile


class KindTest(unittest.TestCase):
    def test_bool_is_not_int(self):
        self.assertEqual(kind(True), "bool")
        self.assertEqual(kind(0), "int")

    def test_containers_and_strings(self):
        self.assertEqual(kind([1]), "list")
        self.assertEqual(kind({"a": 1}), "object")
        self.assertEqual(kind("1"), "string")
        self.assertEqual(kind(None), "null")

    def test_float_is_not_int(self):
        self.assertEqual(kind(1.0), "float")


class ProfileTest(unittest.TestCase):
    def test_counts_and_null_rate(self):
        fields = profile([{"a": 1}, {"a": None}, {"a": 3}, {}])
        self.assertEqual(fields["a"].counts, {"int": 2, "null": 1})
        self.assertAlmostEqual(fields["a"].null_rate, 0.25)
        self.assertAlmostEqual(fields["a"].presence_rate, 0.75)

    def test_missing_field_is_not_a_null(self):
        fields = profile([{"a": None}, {}])
        self.assertEqual(fields["a"].counts.get("null"), 1)
        self.assertAlmostEqual(fields["a"].null_rate, 0.5)
        self.assertAlmostEqual(fields["a"].presence_rate, 0.5)

    def test_numeric_range_ignores_nulls(self):
        fields = profile([{"a": 5}, {"a": None}, {"a": -2}, {"a": 9}])
        self.assertEqual((fields["a"].minimum, fields["a"].maximum), (-2, 9))

    def test_samples_are_capped_and_skip_nulls(self):
        fields = profile([{"a": i if i % 2 else None} for i in range(10)])
        self.assertEqual(len(fields["a"].samples), SAMPLE_LIMIT)
        self.assertNotIn(None, fields["a"].samples)

    def test_distinct_set_stops_growing(self):
        fields = profile([{"a": i} for i in range(DISTINCT_LIMIT + 50)])
        self.assertTrue(fields["a"].distinct_capped)
        self.assertEqual(fields["a"].distinct_count, DISTINCT_LIMIT + 1)

    def test_field_types_folds_int_and_float(self):
        fields = profile([{"a": 1}, {"a": 2.5}, {"a": None}])
        self.assertEqual(field_types(fields["a"]), {"number"})

    def test_field_types_keeps_string_separate(self):
        fields = profile([{"a": 1}, {"a": "2"}])
        self.assertEqual(field_types(fields["a"]), {"number", "string"})

    def test_empty_snapshot_has_no_fields(self):
        self.assertEqual(profile([]), {})

    def test_describe_mentions_nulls(self):
        text = profile([{"a": None}])["a"].describe()
        self.assertIn("nulls 100%", text)


if __name__ == "__main__":
    unittest.main()
