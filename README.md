# schema-drift-report

Compare two snapshots of the same dataset and say what changed about its shape, worst change first.

Schema drift is usually caught either not at all or by a diff so noisy that nobody reads it. The
noise comes from treating every change as equal. An `int` that starts arriving as a `float` is the
same number in different storage and almost every consumer is fine with it. A `string` that starts
arriving as a `number` is a parser change upstream and will break callers that format it. A column
that was never null and is now null half the time breaks anything that dereferences it. Those are
three different events, and a report that ranks them together is the reason people stop reading
reports.

## Run it

```
$ python3 -m drift report --before data/before.json --after data/after.json; echo "exit: $?"
40 rows before, 40 rows after

severity field          kind               detail
breaking currency       removed            was present in 100% of rows
breaking note           null-rate-up       nulls went from 0% to 50%
breaking qty            type-changed       type changed from number to string
risky    customer_id    value-removed      no longer seen: 'c00', 'c01', 'c02', 'c03'
risky    note           value-removed      no longer seen: 'leave at door'
risky    status         value-removed      no longer seen: 'cancelled'
benign   customer_id    value-added        new value: 'c0000', 'c0001', 'c0002', 'c0003', 'c0004'
benign   gift_wrap      added              new field, null in 80% of rows
benign   total          type-widened       int became float, same numbers

verdict: 3 breaking change(s), 3 risky, 3 benign
exit: 1
```

The exit code is 1 because this snapshot contains breaking changes, which is what a CI step would
gate on. The `total` field is the one worth noticing: it went from `int` to `float` and is reported
as benign, while `qty` went from `int` to `string` and is reported as breaking. Both are type
changes. Only one of them needs someone to act.

## How it decides

Every field is profiled on both sides: the types it holds, how often it is null, how often it is
present at all, its range, and the values it takes (up to 200 distinct before it stops collecting).

| severity | when |
| --- | --- |
| breaking | a common field disappears, a type changes between string and number, a field crosses 50% nulls |
| risky | a rare field disappears, numbers arrive as strings some of the time, a float becomes an int, nulls climb by 20 points, a value stops appearing, distinct values multiply by 3, presence drops by 20 points |
| benign | a new field appears (and is nullable), an int becomes a float, a new value appears |

The thresholds are flags, not constants:

```
python3 -m drift report --before old.json --after new.json --null-jump 0.1 --distinct-jump 2
```

`--null-jump` is the null-rate increase that counts as drift (default 0.2) and `--distinct-jump` is
the factor by which a field's distinct count has to grow to be reported (default 3.0).

## Library use

```python
from drift import build_report

report = build_report(before_rows, after_rows)
if report.of("breaking"):
    raise SystemExit(report.verdict)
```

Both inputs are lists of dicts. Rows do not have to agree on keys, which is the point: a field
present in one snapshot and absent from the other is the most common drift there is.

## Tests

```
$ python3 -m unittest discover -s tests -t .
Ran 40 tests in 0.004s
OK
```

40 tests over profiling, each comparison rule, the severity ordering, the verdict text, and the
command line's exit codes.

## What it does not do

- It compares two files you hand it. It does not connect to a warehouse, read a schema registry or
  keep history between runs; whatever produces `before.json` and `after.json` is your problem.
- Type detection is per value, not per schema. A field that is `int` in 99 rows and `string` in one
  is reported as a type change, which is usually what you want but is not a schema validator.
- Nested objects are profiled as `object` and not descended into, so a change inside a nested field
  shows up only as a change to the parent's presence or type.
- The thresholds are heuristics tuned on the sample data in `data/`. They are starting points, not
  calibrated statistics.
- It reads whole snapshots into memory. Fine for a few hundred thousand rows, not for a table.

## Layout

```
drift/profile.py    per-field types, nulls, presence, range, distinct values
drift/compare.py    the rules that assign a severity to each difference
drift/report.py     ordering, the table, the verdict
drift/cli.py        argument parsing and exit codes
data/make_data.py   regenerates the two sample snapshots
```
