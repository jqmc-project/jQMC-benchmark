# work/: local scratch (git-ignored)

Everything under `work/` except this file is ignored by git. Since the move to AiiDA, the raw data of a campaign
is kept in the local AiiDA database and repository and on the remote machines, not here. It is never published:
only the JSON that `scripts/collect_*.py` writes into `results/<...>/<JQMC_ID>/` is committed.

Campaigns are identified by the jQMC commit under test, `<JQMC_ID> = <YYYYMMDD>_<short hash>`
(`python scripts/jqmc_id.py /path/to/jQMC`). The AiiDA groups are:

```
jqmc-bench/validation/<NN_check>/<JQMC_ID>/<machine>            (data/validation/<check>/run_validation.py)
jqmc-bench/benchmark/<NN_case>/<JQMC_ID>/run<N>/<machine>       (data/benchmark/<case>/run_benchmark.py)
```
