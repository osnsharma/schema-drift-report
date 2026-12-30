"""What a field looks like in one snapshot: types, nulls, values, spread."""

from dataclasses import dataclass, field as dc_field

SAMPLE_LIMIT = 3
DISTINCT_LIMIT = 200


def kind(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


@dataclass
class FieldProfile:
    name: str
    counts: dict = dc_field(default_factory=dict)
    samples: list = dc_field(default_factory=list)
    distinct: set = dc_field(default_factory=set)
    distinct_capped: bool = False
    minimum: object = None
    maximum: object = None
    present: int = 0
    total: int = 0

    @property
    def null_rate(self):
        return self.counts.get("null", 0) / self.total if self.total else 0.0

    @property
    def presence_rate(self):
        return self.present / self.total if self.total else 0.0

    @property
    def distinct_count(self):
        return len(self.distinct)

    def describe(self):
        types = ", ".join("%s x%d" % (name, count) for name, count in sorted(self.counts.items()))
        return "%-14s %-40s nulls %.0f%%" % (self.name, types, 100 * self.null_rate)


def profile(records):
    """One FieldProfile per key seen anywhere in the snapshot."""
    total = len(records)
    fields = {}
    for record in records:
        for name, value in record.items():
            field = fields.setdefault(name, FieldProfile(name, total=total))
            field.present += 1
            shape = kind(value)
            field.counts[shape] = field.counts.get(shape, 0) + 1
            if value is not None:
                if len(field.samples) < SAMPLE_LIMIT:
                    field.samples.append(value)
                if not field.distinct_capped:
                    field.distinct.add(repr(value))
                    if len(field.distinct) > DISTINCT_LIMIT:
                        field.distinct_capped = True
                if shape in ("int", "float"):
                    field.minimum = value if field.minimum is None else min(field.minimum, value)
                    field.maximum = value if field.maximum is None else max(field.maximum, value)
    return fields


def field_types(field):
    """The set of non-null types, with int and float folded into number."""
    types = set()
    for name in field.counts:
        if name == "null":
            continue
        types.add("number" if name in ("int", "float") else name)
    return types
