"""Two snapshots of an orders feed: 40 rows each, the second with six drifts."""

import json
import pathlib

STATUSES = ["paid", "shipped", "cancelled"]
BEFORE, AFTER = [], []

for i in range(40):
    before = {
        "order_id": "o%04d" % i,
        "customer_id": "c%02d" % (i % 4),
        "qty": 1 + i % 3,
        "total": 100 + 7 * i,
        "currency": "INR",
        "status": STATUSES[i % 3],
        "note": "leave at door" if i % 10 == 0 else "gift",
        "placed_at": "2026-12-0%d" % (1 + i % 9),
    }
    BEFORE.append(before)

    after = {
        "order_id": "o%04d" % i,
        # customer_id: 4 distinct values became 40
        "customer_id": "c%04d" % i,
        # total: int -> float, the same numbers in a different type
        "total": float(100 + 7 * i),
        # qty: int -> string, a parser changed upstream
        "qty": str(1 + i % 3),
        # currency is gone entirely
        # gift_wrap: new field, usually null
        "gift_wrap": None if i % 5 else True,
        # note: was never null, now null half the time
        "note": None if i % 2 == 0 else "gift",
        # status loses one of its three values
        "status": ["paid", "shipped"][i % 2],
        "placed_at": "2026-12-0%d" % (1 + i % 9),
    }
    AFTER.append(after)

here = pathlib.Path(__file__).parent
json.dump(BEFORE, open(here / "before.json", "w"), indent=1)
json.dump(AFTER, open(here / "after.json", "w"), indent=1)
print("wrote %d before, %d after" % (len(BEFORE), len(AFTER)))
