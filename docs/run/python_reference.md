# Python reference

This page summarises the functions and methods intended for ordinary MIMOSA
runs. For worked examples, see [Changing parameters](changingparams.md) and
[Simulation and optimisation](simulation.md).

## Loading parameters

::: mimosa.load_params
    options:
      show_root_heading: true
      show_source: false

## Building and running a model

::: mimosa.MIMOSA
    options:
      show_root_heading: true
      show_source: false
      members:
        - solve
        - run_simulation
        - run_nopolicy_baseline
        - save
        - save_simulation
        - params


## Loading adaptation-readiness data

```python
from mimosa import load_adaptation_readiness

readiness = load_adaptation_readiness()
factor = readiness.loc[("SSP1", "CAN"), "2030"]
```

::: mimosa.load_adaptation_readiness
    options:
      show_root_heading: true
      show_source: false
