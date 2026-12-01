

## Guided practice exercise: adding a new impact sector

For this exercise, you will add a new impact sector to MIMOSA. Specifically, you will model
the economic benefits of increased ice-cream sales in a warming climate. The exercise will guide you through the steps to add a new variable, define its relationship to existing variables, and include it in the total damages deducted from GDP. You will also make the benefit coefficient configurable, so you can explore different assumptions.

#### Where to work

Your course branch already contains `mimosa/components/new_component.py`, with the
empty `get_constraints(m, inputs)` function. It is already connected in
`model_builder.py`, so MIMOSA will include your additions automatically.

You will use these files:

```text
mimosa/
├── components/
│   ├── new_component.py        # Add the new sector here
│   └── damages/
│       └── accreu/
            └── all_damages.py  # Include it in total damages
└── inputdata/
    └── config/
        └── config_default.yaml # Define the new parameter here
run_extension.py                # Create this script to run the exercise
```

All paths start from MIMOSA's main directory: the folder containing the `mimosa`
folder and `pyproject.toml`.
This exercise uses the ACCREU damage module and assumes your editable copy of MIMOSA
is ready to run.

Inside `get_constraints`, `m` is the model. A **variable** holds a model result, a
**parameter** supplies an assumption, and an **equation** describes how to calculate
one variable from other model quantities.

### Our fictional benefit function

We assume that each additional degree of warming brings extra ice-cream sales
revenue equal to **0.2% of gross GDP**:

$$
\text{ice-cream benefit fraction}_{t,r}
= 0.002 \cdot
\left(\href{./#var__temperature}{T_t}
- \href{./#param__temperature.initial}{T_0}\right).
$$

Here $T_t$ is the temperature at timestep $t$, and $T_0$ is the temperature at the
model start. Subtracting $T_0$ makes the extra benefits zero in the initial year.
Under this simple linear relation, cooling below the initial temperature would
reduce sales, represented by a negative benefit value.

We store benefits as a **fraction** of GDP, so `0.002` means `0.2%`. For example,
one degree of additional warming gives `0.002`, and two degrees give `0.004`, or
`0.4%` of GDP. We use the same benefit fraction in every region for this exercise.

### 1. Add a variable

Open `mimosa/components/new_component.py`. The names used below, including `Var`,
`Param` and `RegionalEquation`, are already imported in your starter file.

Inside `get_constraints`, add the following code to define a new variable:

```python hl_lines="3-7"
    # Add your variables and parameters here

    m.icecream_sales_benefit = Var(
        m.t,
        m.regions,
        doc="Fictional economic benefits from increased ice-cream sales, as a fraction of gross GDP, relative to the model start.",
    )
```

| Part                       | Meaning                                     |
| -------------------------- | ------------------------------------------- |
| `m.icecream_sales_benefit` | The name of the new variable on the model   |
| `Var(m.t, m.regions, ...)` | Store a value for every timestep and region |
| `doc=...`                  | A short description of the variable         |

See [Variables](../../extending/variables_constraints.md#1-variables) for more ways to define variables.

### 2. Add the benefit equation

In the same file, replace the empty `constraints = [...]` block with:

```python
    constraints = [
        RegionalEquation(
            m.icecream_sales_benefit,
            lambda m, t, r: 0.002 * (m.temperature[t] - m.T0),
        ),
    ]
```

Keep the existing `return constraints` line below it. This returns your equation to
MIMOSA so it can be used when running the model.

Read `lambda m, t, r: ...` as: **“For this timestep and region, calculate the expression
after the colon.”** MIMOSA applies it to every timestep and region for you.

- `t` identifies a timestep and `r` identifies a region.
- `m.temperature[t]` is the global temperature at that timestep; it has no region index.
- `m.T0` is the initial temperature, which is the same for all timesteps and regions.
- The first argument, `m.icecream_sales_benefit`, names the result being calculated
  and is written without `[t, r]`.

See [Equations](../../extending/variables_constraints.md#2-equations) for more detail on
`RegionalEquation` and the `lambda` notation.

Save `new_component.py` before continuing.

### 3. Run the model and check your calculation

Create `run_extension.py` in MIMOSA's main directory and paste in:

```python title="run_extension.py"
from mimosa import MIMOSA, load_params

params = load_params()

model = MIMOSA(params)
simulation = model.run_simulation()

model.save_simulation(simulation, "guided_exercise")
```

This is a no-policy simulation using all default parameters, regions and timesteps.
Calling `run_simulation()` without control values sets mitigation to zero. This
exercise uses simulation and does not need IPOPT.

Run the script from MIMOSA's main directory:

```bash
python run_extension.py
```

The results are saved to `output/guided_exercise.csv`. You can open this file in
**Excel**, or open the [MIMOSA Dashboard](https://dashboard-mimosa.onrender.com/)
and **drag and drop the CSV file** onto it to explore the results.

In the CSV, the `Variable` and `Region` columns identify each row, and the year
columns contain the results. Your new variable is included automatically. Look for:

| Variable                 | Region   | What to check                                                                                              |
| ------------------------ | -------- | ---------------------------------------------------------------------------------------------------------- |
| `icecream_sales_benefit` | `WEU`    | Extra benefits are zero in 2025 and positive in 2050. Values are fractions of GDP, so `0.002` means `0.2%`. |
| `temperature`            | `Global` | The temperature values in 2025 and 2050 show how much additional warming has occurred.                     |
| `GDP_net`                | `WEU`    | Write down the value in the 2050 column to compare after the next step.                                    |

To check your equation using the CSV, subtract the 2025 temperature from the 2050
temperature and multiply by `0.002`. This should match the ice-cream benefit
fraction in the 2050 column, allowing for rounding in the saved values.

At this stage, the new benefit variable is calculated and saved. The next step makes
it part of the damages deducted from GDP.

### 4. Include the new sector in total damages

Open `mimosa/components/damages/accreu/all_damages.py`. Inside `get_constraints`, find the
`RegionalEquation` for `m.damage_costs`. It currently adds `m.labourprod_damage_costs_net`,
`m.riverine_damage_costs` and `m.slr_damage_costs`.

Replace **only that equation** with the version below, which subtracts your new
sector's benefit from the total damages. Keep the other equations and the
surrounding list in place:

```python hl_lines="7"
            RegionalEquation(
                m.damage_costs,
                lambda m, t, r: (
                    m.labourprod_damage_costs_net[t, r]
                    + m.riverine_damage_costs[t, r]
                    + m.slr_damage_costs[t, r]
                    - m.icecream_sales_benefit[t, r]
                ),
            ),
```

The total damage fraction now subtracts the new ice-cream benefit, so warming
lowers the total damages through this sector. The economic module deducts the
total damage costs from GDP, which affects consumption and welfare as well.

Save `all_damages.py` and run `run_extension.py` again. Reopen the CSV in Excel or load
the new file into the dashboard. Check the ice-cream benefit value and compare
`GDP_net` for the USA in 2050 with the value you wrote down. It should be higher
when the ice-cream benefit is included. Each run replaces the previous
`output/guided_exercise.csv` file.

For this exercise, we treat the fictional ice-cream sector as an additional impact
that is not already included in the ACCREU damage functions.
