"""The rules that separate a harmless change from a broken pipeline.

An int that becomes a float is the same number with a different storage type and
almost every consumer is fine. A string that becomes an int is a parser change.
A field that quietly goes from never-null to half-null breaks a consumer that
dereferences it. Those three are not the same event and a report that lists them
identically is not useful.
"""

from dataclasses import dataclass

from .profile import field_types

BREAKING = "breaking"
RISKY = "risky"
BENIGN = "benign"

SEVERITY_ORDER = {BREAKING: 0, RISKY: 1, BENIGN: 2}

WIDENINGS = {frozenset({"number", "number"})}


@dataclass(frozen=True)
class Drift:
    field: str
    kind: str
    severity: str
    detail: str

    def describe(self):
        return "%-8s %-14s %-18s %s" % (self.severity, self.field, self.kind, self.detail)


def _type_change(before_types, after_types):
    if before_types == after_types:
        return None
    if before_types == {"number"} and after_types == {"number"}:
        return None
    if before_types == {"number"} and after_types == {"number", "string"}:
        return RISKY, "numbers are sometimes strings now"
    if "number" in before_types and "number" in after_types:
        return RISKY, "type changed from %s to %s" % (sorted(before_types), sorted(after_types))
    return BREAKING, "type changed from %s to %s" % (
        ", ".join(sorted(before_types)) or "nothing",
        ", ".join(sorted(after_types)) or "nothing",
    )


def compare(before, after, null_jump=0.2, distinct_jump=3.0, distinct_floor=10):
    """Drifts between two profiles, worst first."""
    drifts = []
    for name in sorted(set(before) | set(after)):
        left = before.get(name)
        right = after.get(name)
        if left is None:
            severity = BENIGN if right.null_rate > 0 else RISKY
            drifts.append(Drift(name, "added", severity, "new field, null in %.0f%% of rows" % (100 * right.null_rate)))
            continue
        if right is None:
            severity = BREAKING if left.presence_rate >= 0.5 else RISKY
            drifts.append(Drift(name, "removed", severity, "was present in %.0f%% of rows" % (100 * left.presence_rate)))
            continue

        left_types, right_types = field_types(left), field_types(right)
        if left_types == {"number"} and right_types == {"number"} and "float" in right.counts and "float" not in left.counts:
            drifts.append(Drift(name, "type-widened", BENIGN, "int became float, same numbers"))
        elif left_types == {"number"} and right_types == {"number"} and "float" in left.counts and "float" not in right.counts:
            drifts.append(Drift(name, "type-narrowed", RISKY, "float became int, values may be truncated"))
        else:
            change = _type_change(left_types, right_types)
            if change is not None:
                severity, detail = change
                drifts.append(Drift(name, "type-changed", severity, detail))

        jump = right.null_rate - left.null_rate
        if jump >= null_jump:
            severity = BREAKING if right.null_rate >= 0.5 else RISKY
            drifts.append(
                Drift(name, "null-rate-up", severity, "nulls went from %.0f%% to %.0f%%" % (100 * left.null_rate, 100 * right.null_rate))
            )

        categorical = left_types <= {"string", "bool"} and right_types <= {"string", "bool"}
        if (
            categorical
            and not left.distinct_capped
            and not right.distinct_capped
            and left.distinct_count <= 20
        ):
            lost = left.distinct - right.distinct
            gained = right.distinct - left.distinct
            if lost:
                drifts.append(Drift(name, "value-removed", RISKY, "no longer seen: %s" % ", ".join(sorted(lost)[:5])))
            if gained:
                drifts.append(Drift(name, "value-added", BENIGN, "new value: %s" % ", ".join(sorted(gained)[:5])))

        if (
            not left.distinct_capped
            and not right.distinct_capped
            and left.distinct_count >= distinct_floor
            and right.distinct_count >= distinct_jump * max(1, left.distinct_count)
        ):
            drifts.append(
                Drift(name, "cardinality-jump", RISKY, "distinct values %d -> %d" % (left.distinct_count, right.distinct_count))
            )

        if right.presence_rate < left.presence_rate - 0.2:
            drifts.append(
                Drift(name, "presence-down", RISKY, "present in %.0f%% of rows, was %.0f%%" % (100 * right.presence_rate, 100 * left.presence_rate))
            )
    return sorted(drifts, key=lambda item: (SEVERITY_ORDER[item.severity], item.field, item.kind))
