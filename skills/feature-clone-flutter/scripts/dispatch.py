#!/usr/bin/env python3
"""Read the lead's reviewed JSON plan and suggest the next safe assignments."""
import argparse
import json
from pathlib import Path

ACTIVE = {"starting", "coding", "qa", "review", "fixing"}
STATES = ACTIVE | {"queued", "blocked", "ready", "integrated", "skipped"}


def plan(rows, limit):
    if not isinstance(rows, list) or limit < 1:
        raise ValueError("Expected an array and a positive worker limit")
    jobs = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected job objects")
        key = row.get("id")
        if not isinstance(key, str) or not key.strip() or key != key.strip() or key in jobs:
            raise ValueError(f"Missing, spaced or duplicate id: {key!r}")
        if row.get("state") not in STATES:
            raise ValueError(f"Unknown state for {key}")
        for field in ("locks", "after"):
            values = row.get(field, [])
            if not isinstance(values, list) or any(
                not isinstance(x, str) or not x.strip() or x != x.strip() for x in values
            ):
                raise ValueError(f"Invalid {field} for {key}")
        if not row.get("locks") and row["state"] in ACTIVE | {"queued"}:
            raise ValueError(f"Assign ownership before scheduling {key}")
        jobs[key] = row

    checked = set()

    def check(key, path):
        if key in checked:
            return
        if key in path or key not in jobs:
            raise ValueError(f"Cycle or unknown dependency at {key}")
        for dep in jobs[key].get("after", []):
            check(dep, path | {key})
        checked.add(key)

    occupied = set()
    active = []
    for key, row in jobs.items():
        check(key, set())
        if row["state"] in ACTIVE:
            if occupied.intersection(row["locks"]):
                raise ValueError(f"Overlapping active ownership at {key}")
            active.append(key)
            occupied.update(row["locks"])

    start, wait = [], {}
    for key, row in jobs.items():
        if row["state"] != "queued":
            continue
        unmet = [d for d in row.get("after", []) if jobs[d]["state"] != "integrated"]
        conflict = sorted(occupied.intersection(row["locks"]))
        if unmet:
            wait[key] = {"dependencies": unmet}
        elif conflict:
            wait[key] = {"locks": conflict}
        elif len(active) + len(start) >= limit:
            wait[key] = {"capacity": limit}
        else:
            occupied.update(row["locks"])
            start.append(key)
    return {"active": active, "start": start, "wait": wait}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--limit", type=int, default=2)
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.plan.read_text(encoding="utf-8")), args.limit)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
