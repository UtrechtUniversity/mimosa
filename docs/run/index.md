# Running MIMOSA

### Base run

A basic run of MIMOSA requires 4 steps: loading the parameters, building the model instance, solving the model and finally saving the output.
With this code, the default parameter values are used (see [Parameter reference](../parameters.md)).

```python
--8<-- "tests/runs/run_base.py"
```

1.  Read the default parameters
2.  Build the model using the parameters
3.  Once the model is built, send the model to the solver.<br>
    Note that if you use the NEOS solver, use the syntax `model1.solve(use_neos=True, neos_email="your.email@email.com")`
4.  Export the output to the file output/run1.csv

### ACCREU cost-benefit analysis

[Doing an ACCREU run](accreu.md).

ACCREU adaptation expenditure is a solver control by default, and `solve()`
therefore optimises mitigation and adaptation jointly. To use the ordered
cost-benefit workflow, select analytical adaptation and the sequential strategy.
One call to `solve()` then first optimises mitigation without adaptation and
evaluates analytical optimal adaptation along the resulting pathway. The final
values are loaded into the public model, so they can be saved normally:

```python
from mimosa import MIMOSA, load_params

params = load_params()
params["model structure"]["damage module"] = "ACCREU"
options = params["economics"]["damages"]["accreu"]
options["adaptation"] = "sectoral"
options["adaptation_determination"] = "analytical_optimum"
options["cba_strategy"] = "mitigation_then_adaptation"

model = MIMOSA(params)
model.solve()
model.save("run_accreu_cba")
```

For an adaptation-only scenario, select `analytical_optimum` and call
`run_simulation()` without controls. `run_nopolicy_baseline()` always disables
both mitigation and adaptation so avoided damages have a consistent reference.
The sequential strategy rejects a fixed carbon budget. Transferred pathways
remain available as `model.workflow_control_values` for diagnostics.

The `joint` strategy also supports `analytical_optimum`. In that combination,
MIMOSA performs one ordinary optimisation: the solver chooses mitigation while
adaptation responds through its analytical optimum equations. This differs from
`mitigation_then_adaptation`, which first chooses mitigation in a model without
adaptation.

### Configuring the time grid

The `time.dt` parameter sets the initial timestep length, while `time.periods`
optionally maps change years to the new timestep length used after that year.
The default grid uses five-year timesteps through 2050 and ten-year timesteps
thereafter:

```python
params = load_params()
params["time"]["start"] = 2025
params["time"]["end"] = 2150
params["time"]["dt"] = 5
params["time"]["periods"] = {2050: 10}
```

Additional changes can be added to the mapping. For example, with `end = 2290`,
`{2050: 10, 2150: 20}` uses five-year timesteps through 2050, ten-year
timesteps through 2150, and twenty-year timesteps thereafter. Every change year
and the final year must lie on the resulting grid. Within model equations,
`m.period_length[t]` gives the number of years between timestep `t - 1` and `t`;
it is zero for the initial timestep.

### Reading the output

Once the script above has finished running, it has produced two output files in the folder `output`: `run1.csv` and `run1.csv.params.json`. The latter is a JSON file with all the input parameters used for this particular run (for reproducibility), together with the MIMOSA version, scenario type and runtime in seconds. For optimisation output, the runtime measures the complete `model.solve()` call and excludes model creation and prerunning. For simulation output, it measures the `model.run_simulation()` call that produced the saved result. The CSV file contains all the output data. Every variable in MIMOSA is saved in this file in a format similar to [IAMC data format](https://pyam-iamc.readthedocs.io/en/stable/data.html). Variables that define an IAMC name (see [Variable and constraint definitions](../extending/variables_constraints.md)) keep their Pyomo name by default; pass `iamc=True` when saving, for example `model.save("run1", iamc=True)`, to export in IAMC format instead. In IAMC mode the CSV uses the columns `model`, `scenario`, `variable`, `region`, `unit` and the years, with model `MIMOSA` and the filename as scenario; variables use their IAMC name when defined, are sorted alphabetically (keeping the original region order within each variable), non-regional series get region `World`; and the derived `global_*` series are appended to their variable as `World` rows rather than as separate rows:

:fontawesome-solid-file-csv: `output/run1.csv`

{{ read_csv("docs/assets/data/run_cba.csv", nrows=3) }}
|... | ... |

These output files can be easily imported for plotting software (like using [Plotly](https://plotly.com/python/) in Python). An easier way, however, to quickly visualise and compare MIMOSA outputs, is by using the MIMOSA Dashboard. After opening the online Dashboard, simply drag and drop all output files to the drag-and-drop input to visualise one or multiple MIMOSA output files. Also include the parameter files to directly see the difference in input parameters.

[Open the MIMOSA Dashboard :octicons-arrow-right-24:](https://dashboard-mimosa.onrender.com/){.md-button}

??? info "Derived global variables"

    :::mimosa.export.save.add_derived_global_rows
