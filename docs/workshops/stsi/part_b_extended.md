
### 5. Make the benefit coefficient configurable

The value `0.002` is currently written directly in the equation. We will turn it
into a parameter so you can choose a different value from your run script.

Open `mimosa/inputdata/config/config_default.yaml`. Find `economics:`, then the
existing `damages:` section beneath it. Add `icecream_benefit_coefficient` at the
same indentation level as `scale factor`:

```yaml
economics:
  damages:
    icecream_benefit_coefficient:
      descr: Fictional ice-cream sales benefit fraction per degree of additional warming
      type: float
      min: 0
      default: 0.002
```

Keep the existing `economics:` and `damages:` headings and all their other entries.
Only add the new parameter entry.

`type: float` means the value is a decimal number, and `min: 0` prevents a negative
coefficient. We interpret the number as the benefit fraction per additional degree
of warming. The default remains `0.002`.

See [Adding parameters from configuration](../../extending/parameters.md#config-params) for more
detail on defining a new configuration entry.

In `new_component.py`, add this declaration **above `constraints = [...]`**, alongside
your variable declaration:

```python
    m.icecream_benefit_coefficient = Param(
        initialize=inputs.config("economics.damages.icecream_benefit_coefficient"),
        doc="Fictional ice-cream sales benefit fraction per degree of warming above the model's initial temperature.",
    )
```

`inputs.config(...)` reads the value from the configuration. Its name on the model
is `m.icecream_benefit_coefficient`, and it has the same value for every timestep
and region.

Finally, replace the `constraints = [...]` block in `new_component.py` with:

```python
    constraints = [
        RegionalEquation(
            m.icecream_sales_benefit,
            lambda m, t, r: m.icecream_benefit_coefficient * (m.temperature[t] - m.T0),
        ),
    ]
```

Save both files and run the script again. The results should match your previous
run when you open the new CSV in Excel or the dashboard: you have changed where
the coefficient comes from, while keeping its value at `0.002` per degree.

### 6. Try a stronger benefit assumption

Replace the contents of `run_extension.py` with the complete script below. The
highlighted lines change the coefficient and save this run with a different filename:

```python title="run_extension.py" hl_lines="4 9"
from mimosa import MIMOSA, load_params

params = load_params()
params["economics"]["damages"]["icecream_benefit_coefficient"] = 0.004

model = MIMOSA(params)
simulation = model.run_simulation()

model.save_simulation(simulation, "guided_exercise_stronger_benefits")
```

This doubles the benefit fraction assigned to a given amount of additional warming:
from `0.2%` to `0.4%` of GDP per degree. Save and rerun the script. The new results
are saved to `output/guided_exercise_stronger_benefits.csv`, keeping the original
`output/guided_exercise.csv` available for comparison.

Open both files in Excel, or drag and drop both into the
[MIMOSA Dashboard](https://dashboard-mimosa.onrender.com/). Compare
`icecream_sales_benefit` and `GDP_net` for the same region and year. You can now
change this assumption without editing the component or its configuration defaults.

As a second check, set the coefficient to `0` in the parameter line and rerun. In
the new CSV, `icecream_sales_benefit` should be zero in every year.

For more ways to supply parameter values, including regional data, see
[Adding parameters and data](../../extending/parameters.md).

??? info "Check your completed component"

    Your completed `mimosa/components/new_component.py` should look like this:

    ```python
    from mimosa.common import (
        ConcreteModel,
        RegionalEquation,
        GlobalEquation,
        Var,
        Param,
    )

    from mimosa.core.model_inputs import ModelInputs


    def get_constraints(m: ConcreteModel, inputs: ModelInputs):
        """Fictional ice-cream sales benefits for the guided exercise."""

        m.icecream_sales_benefit = Var(
            m.t,
            m.regions,
            doc="Fictional economic benefits from increased ice-cream sales, as a fraction of gross GDP, relative to the model start.",
        )
        m.icecream_benefit_coefficient = Param(
            initialize=inputs.config("economics.damages.icecream_benefit_coefficient"),
            doc="Fictional ice-cream sales benefit fraction per degree of warming above the model's initial temperature.",
        )

        constraints = [
            RegionalEquation(
                m.icecream_sales_benefit,
                lambda m, t, r: m.icecream_benefit_coefficient * (m.temperature[t] - m.T0),
            ),
        ]

        return constraints
    ```
