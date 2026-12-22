# Two tickets or none

Can a completion-only test distinguish an early write from a staged update?
What changes if cancellation is observed after each poll?

This bounded Rust experiment draws on Rattle's
[two-ticket contract](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/programs/cancel/src/main.rt#L31-L55)
and its [paired write mutations](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/programs/variants.sh#L488-L493).
It exercises real Rust futures under manual polling. No Rattle code or AnTT proof
runs here. A finite match cannot establish universal correctness.

## Protocol

For each initial counter n from 0 through 99, two calls to the same child
return consecutive ticket numbers. Each child suspends once before incrementing
a private counter. A successful parent returns 2n + 1 and publishes n + 2.
Dropping a pending parent must leave the shared counter at n. The controlled
child makes completion on poll three a fixture condition.

Vary just the write between the two awaits. The staged implementation waits
until success. The write-old control stores n between awaits. The early
publication fault stores n + 1 there. The parent contract is identical across
variants for each budget. The negative control must fail for the predicted
state change. A panic, missing observation or any other failure is inconclusive.

| Poll budget | Drop or completion point | Expected violations per 100 starts, staged / write-old / early |
| ---: | --- | --- |
| 0 | Never polled | 0 / 0 / 0 |
| 1 | First child pending | 0 / 0 / 0 |
| 2 | Second child pending | 0 / 0 / 100 |
| 3 | Completed | 0 / 0 / 0 |

The result of interest is the set of violating starts for each schedule.
A single unexpected value or verdict falsifies the prediction. A clean final
return across all starts would still leave the cancellation obligation open.

## Reproduce and extend

```sh
mkdir -p experiments/local
cargo build --locked --example tickets
python3 scripts/tickets.py > experiments/local/tickets.json
python3 scripts/poc.py --binary target/debug/examples/tickets run --plan experiments/local/tickets.json
```

The [plan generator](../scripts/tickets.py) supplies the native equality rules
and, separately, expected observations and statuses. CI pins the plan. The
[example](../examples/tickets.rs) receives the contract and schedule. It polls
and drops each future, records the raw observations, then passes them to the
existing native evaluator. The provider is local to this example. No new
capability is installed in the app.

A run has 12 batches of 100 transitions. A passing experiment includes an
expected `violated` batch. Inspect `observations`, `evaluation.findings` and
the input and contract digests under the saved run's `results/` directory.
CI retains the plan and runs under `tickets/` in the local workflow artifact.

To evaluate a new implementation, change the staged variant, leave the two
controls intact and rebuild the example. Replay the captured requests on the
new binary. This runs the futures again and preserves the original expectations.

```sh
python3 scripts/poc.py --binary target/debug/examples/tickets repeat FIRST_RUN
python3 scripts/poc.py compare FIRST_RUN SECOND_RUN
```

Check that the requests match, the binary changed and the experiment completed.
Keep both runs, including any failures. The simulation observes the counter
after drop or completion. It cannot detect transient writes that were undone,
other side effects, or scheduler behavior outside these four schedules.
