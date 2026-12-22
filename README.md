# PROSPECT Memory

When an agent is working with stale facts, which facts are worth checking together? This development audit compares a search over known fact groups with a tuned nonadaptive beam. Both use the same dependency map and exact scoring rule.

## Run it

Python 3.10 or newer. No packages, credentials, or network required.

```sh
cd search-audit
python -B verify.py
python -B compare.py
```

The verifier checks 224 exact scores and three small macro-optimality cases against direct enumeration. The comparison writes `results.json` locally. The synthetic check split has 27 maps with three variants each. At the largest search budget the beam matched the group method on all 81 variants. This is not a claim about adaptive search, real users, or a sealed evaluation.

The repository contains the development code and artificial fixtures, not sealed data, logs, or the manuscript.
