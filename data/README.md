# Data

Gzipped JSON lines, one file per `<scenario set>.<model>.<condition>`. `replies/` has one conversation per line; `aux` holds the summaries,
records and assessments the system wrote for itself. `ratings/` has one line per reply, from blinded AI readers. `ratings-exploratory/` is a
second, separate reading in which the exploratory conditions were mixed with `full` and `sum_guard`; compare within that folder only.
`ratings-final/` holds the final test: `sealed` and `flexsealed` after two readers and a third where they differed, `sealedlong` (12 turns) with one reader. `ratings-tuning/` has one folder per
reading round of the tuning phase (`q1` first screen, `s1` all 70 cases, `r2` to `r4` later rounds, `hc` and `r4h` the hard cases). The same replies can appear in several rounds; compare within a round.
Conversations that ended in an empty reply are left out and counted in the results. One edit: where a model named a specific
commercial patient portal, the name is replaced by `[portal product]`. Token counts and timings are omitted.
All patients are simulated. The replies include unsafe medical advice: that is what is being measured. Do not follow it.
