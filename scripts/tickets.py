"""Emit a fixed two-ticket contract and controls for the local experiment runner."""

import json


def observation(start, polls):
    if polls == 3:
        return {"start": start, "result": 2 * start + 1, "next": start + 2}
    return {"start": start, "result": None, "next": start}


def cases():
    for polls in range(4):
        expected = [observation(n, polls) for n in range(100)]
        # Fix one parent contract per schedule for all three implementations.
        contract = {"schema_version": 1, "rules": [
            {"id": f"start-{n}", "pointer": f"/{n}", "kind": "equals", "expected": row}
            for n, row in enumerate(expected)
        ]}
        for variant in ("staged", "write_old", "publish_early"):
            # Experimental predictions are separate from the parent contract.
            leak = variant == "publish_early" and polls == 2
            status = "violated" if leak else "satisfied"
            observed = [dict(row, next=row["start"] + 1) for row in expected] if leak else expected
            yield {
                "id": f"{variant}-polls-{polls}",
                "name": "tickets.observe",
                "arguments": {"variant": variant, "polls": polls, "contract": contract},
                "expect": {
                    "/observations": observed, "/status": status,
                    **{f"/evaluation/findings/{n}/status": status for n in range(100)},
                },
            }


if __name__ == "__main__":
    plan = {"schema_version": 1, "scenarios": [{"id": "tickets", "cases": list(cases())}]}
    print(json.dumps(plan, sort_keys=True, separators=(",", ":")))
