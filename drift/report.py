"""The table and the verdict."""

from dataclasses import dataclass

from .compare import BENIGN, BREAKING, RISKY, compare


@dataclass(frozen=True)
class Report:
    drifts: tuple
    before_rows: int
    after_rows: int

    def of(self, severity):
        return [drift for drift in self.drifts if drift.severity == severity]

    @property
    def verdict(self):
        breaking = len(self.of(BREAKING))
        risky = len(self.of(RISKY))
        if breaking:
            return "%d breaking change(s), %d risky, %d benign" % (breaking, risky, len(self.of(BENIGN)))
        if risky:
            return "no breaking change, %d risky, %d benign" % (risky, len(self.of(BENIGN)))
        return "no breaking change, %d benign" % len(self.of(BENIGN))

    def describe(self):
        lines = ["%d rows before, %d rows after" % (self.before_rows, self.after_rows)]
        if not self.drifts:
            lines.append("no drift")
            return "\n".join(lines)
        lines.append("")
        lines.append("%-8s %-14s %-18s %s" % ("severity", "field", "kind", "detail"))
        for drift in self.drifts:
            lines.append(drift.describe())
        lines.append("")
        lines.append("verdict: %s" % self.verdict)
        return "\n".join(lines)


def build_report(before_records, after_records, **options):
    from .profile import profile

    before = profile(before_records)
    after = profile(after_records)
    return Report(tuple(compare(before, after, **options)), len(before_records), len(after_records))
