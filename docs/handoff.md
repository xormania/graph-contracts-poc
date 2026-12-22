# Can we infer a safe handoff from alternative coverage?

Keep the same two declarations and change the question. Could either primitive
handle each required input? Separately, can every declared output of the producer
be passed unchanged to the consumer? A counterexample in either direction
refutes equivalence. No implementation behavior is assumed.

## Protocol v1

The parent accepts and promises integers in U = [-r,r]. The producer accepts
the negative members of U and promises P. The consumer accepts C and promises
zero. Vary P and C independently over **every** nonempty inclusive subinterval
of U. Hold everything else fixed. No assumptions or shared budgets are needed.

The [reference generator](../scripts/handoff.py) enumerates individual integers.
For each ordered pair it records the following before invoking any provider.

- The residual parent inputs are those accepted by neither alternative.
- The intermediate gap is every member of P outside C, compressed into adjacent
  runs. A nonempty gap includes its least value as a reproducible witness.
- The deliberately weak overlap rule accepts when any value is shared.

The two kinds of remainder have different units. Even an exact intermediate
gap cannot identify which original inputs would produce those values.
A witness is permitted by a declaration. Reachability requires more evidence.

For n = 2r + 1 points, there are C(n+1,2)² ordered pairs. Containment has four
weakly ordered endpoints, giving C(n+3,4) fits. Two gap runs require four distinct
boundaries among n+1 cuts, giving C(n+1,4) cases. The generator checks these
counts, and CI pins the complete five-point reference by digest.

## Reference data

At r = 2 the pointwise calculation gives 225 pairs. These counts describe the
designed population. They are neither provider measurements nor defect rates
for real programs.

| Predicate | Handoff fits | Handoff has a gap |
| --- | ---: | ---: |
| Alternatives cover U | 31 | 14 |
| Alternatives leave inputs uncovered | 39 | 141 |
| P and C overlap | 70 | 85 |
| P and C are disjoint | 0 | 70 |

The first two rows partition the population. The last two partition it again.
For example, P = [-1,1] and C = [0,2] cover U as alternatives, yet -1 cannot
cross the handoff. With P = C = [0,0] the handoff fits but 1 and 2 are uncovered.

## Reproduce or compare another implementation

Run from the repository root. All commands use only Python 3.11+ until the
provider run, which builds the locked Rust app by default.

```sh
mkdir -p experiments/local
python3 scripts/handoff.py
python3 scripts/handoff.py --emit rows > experiments/local/rows.json
sha256sum experiments/local/rows.json
python3 scripts/handoff.py --emit reuse > experiments/local/reuse.json
python3 scripts/poc.py run --plan experiments/local/reuse.json
```

The default reference SHA-256 is
`f0b589e930575683acdec28c0b956cadd7855c7c04ceeeb6bb566abc0c98fefc`.
Use `--radius 1` for 36 pairs or `--radius 3` for 784. Keep the radius
consistent across commands. Endpoint-based IDs join both observations to the
same row. Preserve this generator and digest when adding a provider projection.

Record the revision, binary identity, reference digest, planned and completed
case counts, failures and first disagreeing IDs. The baseline checks exact
parent residuals and completion against `reuse.analyze`. For a directed checker
require exact intermediate runs, the least witness (null on a fit), and the
correct verdict on every row. Any disagreement falsifies exact agreement
on this domain. A process error or missing row leaves the experiment incomplete.

Use [repeat and compare](local-workflow.md#read-repeat-and-compare) with a
different binary to replay captured requests for the same operation. Changing
the question calls for a fresh plan with matching row IDs. CI retains the
plans, requests and results under `handoff/` in the local workflow artifact.
No Rattle toolchain, source extraction, or proof of a whole pipeline is involved.

## Directed transfers

```sh
mkdir -p experiments/local
cargo run --locked -- handoff --request examples/coupling-gap.json --from lower_range --to upper_range
python3 scripts/handoff.py --emit handoff > experiments/local/handoff.json
python3 scripts/poc.py run --plan experiments/local/handoff.json
```

The CLI uses the same Rust function as the provider operation
`composition.handoff`. Supply `request` (the original reuse document), `from`
and `to`. The input digest covers all three arguments. The explicit direction
describes an experiment. A shared budget or a graph edge never implies a transfer.

For the [editable example](../examples/coupling-gap.json), the producer may return
0 through 50 and the consumer accepts 5 through 15. Expect `interval_fits=false`,
`gap` covering [0,4] and [16,50], and `witness=0`. Change the producer's output
to [5,15] and the handoff fits. Reverse the direction and the gap is [10,20].
The budget remains an independent question in all three cases.

The answer concerns declared intervals only. Missing endpoint assumptions are
reported as a sorted union. A fit can coexist with open assumptions. Use
`reuse.analyze` for attribution by primitive and the separate coupling findings.
A repeated endpoint models two uses of the same declaration. This calculation
does not cover cancellation, state changes, dispatch, or parent behavior.
