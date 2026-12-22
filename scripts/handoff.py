"""Generate reproducible pointwise references and plans for scripts/poc.py."""

import argparse
from collections import Counter
import hashlib
import sys
from itertools import combinations_with_replacement, product
import json
from math import comb


def interval(points):
    return {"min": min(points), "max": max(points)}


def runs(points):
    """Encode adjacent missing integers without using an interval subtraction rule."""
    result = []
    for x in sorted(points):
        if result and result[-1]["max"] + 1 == x:
            result[-1]["max"] = x
        else:
            result.append({"min": x, "max": x})
    return result


def reference(radius):
    universe = set(range(-radius, radius + 1))
    left = {x for x in universe if x < 0}
    spans = [set(range(lo, hi + 1))
             for lo, hi in combinations_with_replacement(sorted(universe), 2)]
    for output, accepted in product(spans, repeat=2):
        gap = output - accepted
        yield {
            "id": f"r{radius}_p{min(output)}_{max(output)}_c{min(accepted)}_{max(accepted)}",
            "request": {
                "schema_version": 1,
                "required": {"input": interval(universe), "output": interval(universe)},
                "primitives": [
                    {"id": "producer", "contract": {"input": interval(left), "output": interval(output)}},
                    {"id": "consumer", "contract": {"input": interval(accepted), "output": interval({0})}},
                ],
            },
            "residual": runs(universe - (left | accepted)),
            "overlap": bool(output & accepted),
            "gap": runs(gap),
            "witness": min(gap, default=None),
        }


def summary(rows):
    def cross(predicate):
        return {
            label: {
                key: sum(predicate(row) == value and bool(row["gap"]) == gap for row in rows)
                for key, gap in [("fits", False), ("gap", True)]
            }
            for label, value in [("yes", True), ("no", False)]
        }

    return {
        "pairs": len(rows),
        "reference_sha256": hashlib.sha256(encode(rows)).hexdigest(),
        "alternatives_complete": cross(lambda row: not row["residual"]),
        "overlap": cross(lambda row: row["overlap"]),
        "gap_runs": dict(Counter(len(row["gap"]) for row in rows)),
    }


def reuse_case(row):
    return {"id": row["id"], "name": "reuse.analyze",
            "arguments": {"request": row["request"]},
            "expect": {"/basis": "declared_contracts", "/complete": not row["residual"],
                       "/residual": row["residual"]}}


def handoff_case(row):
    endpoints = {"from": "producer", "to": "consumer"}
    producer, consumer = row["request"]["primitives"]
    return {"id": row["id"], "name": "composition.handoff",
            "arguments": {"request": row["request"], **endpoints},
            "expect": {"/basis": "declared_intervals", "/from": "producer", "/to": "consumer",
                       "/producer_output": producer["contract"]["output"],
                       "/consumer_input": consumer["contract"]["input"],
                       "/interval_fits": not row["gap"], "/gap": row["gap"],
                       "/witness": row["witness"], "/missing_assumptions": []}}


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius", type=int, choices=(1, 2, 3), default=2)
    projections = {"reuse": reuse_case, "handoff": handoff_case}
    parser.add_argument("--emit", choices=("summary", "rows", *projections), default="summary")
    args = parser.parse_args()
    rows = list(reference(args.radius))
    counts = summary(rows)
    n = 2 * args.radius + 1
    # Independent counts: four ordered endpoints with repetitions for containment,
    # four distinct run boundaries for two separated gaps.
    if (len(rows) != comb(n + 1, 2) ** 2 or len({row["id"] for row in rows}) != len(rows)
            or counts["gap_runs"][0] != comb(n + 3, 4)
            or counts["gap_runs"][2] != comb(n + 1, 4)):
        raise ValueError("Finite reference failed the endpoint counts")
    if args.emit == "summary":
        print(json.dumps(counts, sort_keys=True))
    elif args.emit == "rows":
        sys.stdout.buffer.write(encode(rows))
    else:
        project = projections[args.emit]
        plan = {"schema_version": 1, "scenarios": [
            {"id": args.emit, "cases": [project(row) for row in rows]}]}
        sys.stdout.buffer.write(encode(plan))


if __name__ == "__main__":
    main()
