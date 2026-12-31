# PROSPECT Memory

When an agent is working with stale facts, which facts are worth checking together? This development audit compares a search over known fact groups with a tuned nonadaptive beam. Both use the same dependency map and exact scoring rule.

## Sequential acquisition study

A separate frozen synthetic holdout tests actual reply-dependent checks with cost, failures, abstention and matched baselines. Across 24 maps and 2,400 paired worlds, the adaptive exact planner earned .68370 mean net utility versus .65125 for optimal fixed acquisition (paired difference .03245; 95% map-cluster bootstrap [.01922, .04807]). This meets the prespecified scoped synthetic gate, not a real-user or scaling claim. A separate post-hoc reviewer control found almost all exact gain can be reproduced by adaptive stopping of a fixed query order; changing next-gate identity adds only .00030 utility.

[Study, independent verifier and reproduction instructions](adaptive-audit/) · [Raw records](adaptive-audit/evidence/episodes.csv) · [Summary](adaptive-audit/evidence/summary.json)

## December 28 replay

At the 1,024-set limit, both methods earned the same reward in all 81 synthetic cases. Group search evaluated 9.30 sets on average and the tuned beam evaluated 458.26. These counts measure search work. The comparison is archived.

[Read the results and reproduce the example](review/2026-12-28/) · [View the figure](review/2026-12-28/ties.svg) · [Inspect the 243 paired results](review/2026-12-28/evidence/paired-results.csv)

## Run it

Python 3.10 or newer. No packages, credentials, or network required.

```sh
# From the repository root; checks only, no training or generated outputs.
python -B -m unittest discover -s adaptive-audit -p 'test*.py' -v
python -B search-audit/verify.py
python -B adaptive-audit/verify.py adaptive-audit/evidence
```

These checks cover the eight policy tests and four verification tests, exact scores and small macro-optimality decisions, and the saved 24-map/12,000-policy-episode evidence. To regenerate the fixed comparison in a disposable checkout, run `python -B search-audit/compare.py`. The full frozen adaptive reproduction is `sh adaptive-audit/reproduce.sh`.

The verifier checks 224 exact scores and three small macro-optimality cases against direct enumeration. The comparison writes `results.json` locally. The synthetic check split has 27 maps with three variants each. At the largest search budget the beam matched the group method on all 81 variants. This is not a claim about adaptive search, real users, or a sealed evaluation.

The repository includes development code, artificial fixtures and the replay logs. Sealed data, participant records and the manuscript are outside its scope.

## What changes the result?

An agent can save checks by stopping early, or it can change which fact it checks next. The [fixed-order control](adaptive-audit/evidence/stopping-sensitivity.json) separates those two decisions after the original experiment. It recovers about 98.8% of the **expected** gain through early stopping. The observed 0.03245 and the expected 0.02522 are different quantities. Only the latter is used in that decomposition.

Run `sh adaptive-audit/reproduce.sh` for a clean temporary replay. The independent verifier rejects missing receipts, replays the choices, and reconstructs every summary field from the paired worlds and map expectations, including the 10,000 map resamples and the frozen decision. No holdout seed, cost or policy was changed.
