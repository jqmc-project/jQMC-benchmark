# jQMC validation and benchmark

Validation and benchmark results of [jQMC](https://github.com/jqmc-project/jQMC).

- **Validation**: checks that jQMC gives the energies and forces that the physics requires. Each check compares jQMC
  with an exact or independent reference and passes when the two agree within 3σ.
- **Benchmark**: speed and memory of the main QMC calculations on CPU and GPU machines, and the comparison with
  TurboRVB.

Every result is labelled with the jQMC version (commit) it was computed with. The inputs, the AiiDA workflows and
the result JSON are in the [jQMC-benchmark repository](https://github.com/jqmc-project/jQMC-benchmark).

```{toctree}
:maxdepth: 2

validation/index
benchmark/index
machines
```
