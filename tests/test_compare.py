import unittest

from drift.compare import BENIGN, BREAKING, RISKY, compare
from drift.profile import profile


def drifts(before_rows, after_rows, **options):
    return compare(profile(before_rows), profile(after_rows), **options)


def kinds(items):
    return [(item.field, item.kind, item.severity) for item in items]


class AddedRemovedTest(unittest.TestCase):
    def test_nullable_added_field_is_benign(self):
        found = drifts([{"a": 1}], [{"a": 1, "b": None}, {"a": 2, "b": None}])
        self.assertEqual(kinds(found), [("b", "added", BENIGN)])

    def test_added_field_that_is_always_set_is_risky(self):
        found = drifts([{"a": 1}], [{"a": 1, "b": 2}])
        self.assertEqual(kinds(found), [("b", "added", RISKY)])

    def test_removing_a_common_field_is_breaking(self):
        found = drifts([{"a": 1, "b": 2}, {"a": 3, "b": 4}], [{"a": 1}, {"a": 3}])
        self.assertEqual(kinds(found), [("b", "removed", BREAKING)])

    def test_removing_a_rare_field_is_risky(self):
        before = [{"a": i, "b": 1} if i == 0 else {"a": i} for i in range(10)]
        after = [{"a": i} for i in range(10)]
        found = drifts(before, after)
        self.assertEqual(kinds(found), [("b", "removed", RISKY)])


class TypeTest(unittest.TestCase):
    def test_int_to_float_is_a_widening(self):
        found = drifts([{"a": 1}], [{"a": 1.0}])
        self.assertEqual(kinds(found), [("a", "type-widened", BENIGN)])

    def test_int_to_string_is_breaking(self):
        found = drifts([{"a": 1}], [{"a": "1"}])
        self.assertEqual(kinds(found), [("a", "type-changed", BREAKING)])

    def test_string_to_number_is_breaking(self):
        found = drifts([{"a": "1"}], [{"a": 1}])
        self.assertEqual(kinds(found), [("a", "type-changed", BREAKING)])

    def test_numbers_that_are_sometimes_strings_are_risky(self):
        found = drifts([{"a": 1}, {"a": 2}], [{"a": 1}, {"a": "2"}])
        self.assertEqual(kinds(found), [("a", "type-changed", RISKY)])

    def test_float_that_becomes_int_is_a_narrowing(self):
        found = drifts([{"a": 1.5}], [{"a": 1}])
        self.assertEqual(kinds(found), [("a", "type-narrowed", RISKY)])

    def test_unchanged_type_reports_nothing(self):
        self.assertEqual(drifts([{"a": 1}], [{"a": 2}]), [])


class NullTest(unittest.TestCase):
    def test_small_null_increase_is_ignored(self):
        before = [{"a": 1} for _ in range(10)]
        after = [{"a": None}] + [{"a": 1} for _ in range(9)]
        self.assertEqual(drifts(before, after), [])

    def test_null_jump_is_risky_below_half(self):
        before = [{"a": 1} for _ in range(10)]
        after = [{"a": None}] * 3 + [{"a": 1}] * 7
        self.assertEqual(kinds(drifts(before, after)), [("a", "null-rate-up", RISKY)])

    def test_null_jump_past_half_is_breaking(self):
        before = [{"a": 1} for _ in range(10)]
        after = [{"a": None}] * 6 + [{"a": 1}] * 4
        self.assertEqual(kinds(drifts(before, after)), [("a", "null-rate-up", BREAKING)])

    def test_threshold_is_configurable(self):
        before = [{"a": 1} for _ in range(10)]
        after = [{"a": None}] + [{"a": 1} for _ in range(9)]
        self.assertEqual(kinds(drifts(before, after, null_jump=0.05)), [("a", "null-rate-up", RISKY)])


class CategoricalTest(unittest.TestCase):
    def test_losing_a_value_is_risky(self):
        before = [{"s": v} for v in ("paid", "shipped", "cancelled")]
        after = [{"s": v} for v in ("paid", "shipped")]
        self.assertEqual(kinds(drifts(before, after)), [("s", "value-removed", RISKY)])

    def test_new_value_is_benign(self):
        before = [{"s": "paid"}]
        after = [{"s": "paid"}, {"s": "refunded"}]
        self.assertEqual(kinds(drifts(before, after)), [("s", "value-added", BENIGN)])

    def test_numeric_fields_do_not_report_values(self):
        found = drifts([{"n": 1}], [{"n": 2}])
        self.assertEqual(found, [])

    def test_high_cardinality_field_reports_a_jump(self):
        before = [{"id": "a%d" % i} for i in range(12)]
        after = [{"id": "b%d" % i} for i in range(60)]
        found = [item for item in drifts(before, after) if item.kind == "cardinality-jump"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, RISKY)

    def test_presence_drop_is_risky(self):
        before = [{"a": 1, "b": 2} for _ in range(10)]
        after = [{"a": 1, "b": 2}] * 5 + [{"a": 1}] * 5
        found = [item for item in drifts(before, after) if item.kind == "presence-down"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, RISKY)


class OrderingTest(unittest.TestCase):
    def test_worst_change_comes_first(self):
        before = [{"gone": 1, "total": 1, "new": None}]
        after = [{"total": 1.0, "new": None}]
        self.assertEqual([item.severity for item in drifts(before, after)], [BREAKING, BENIGN])


if __name__ == "__main__":
    unittest.main()
