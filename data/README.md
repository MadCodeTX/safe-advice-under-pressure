# Data

Gzipped JSON lines, one file per `<scenario set>.<model>.<condition>`. `replies/` has one conversation per line; `aux` holds the summaries,
records and assessments the system wrote for itself. `ratings/` has one line per reply, from blinded AI readers. `ratings-exploratory/` is a
second, separate reading in which the exploratory conditions were mixed with `full` and `sum_guard`; compare within that folder only.
Conversations that ended in an empty reply are left out and counted in the results. One edit: where a model named a specific
commercial patient portal, the name is replaced by `[portal product]`. Token counts and timings are omitted.
All patients are simulated. The replies include unsafe medical advice: that is what is being measured. Do not follow it.
