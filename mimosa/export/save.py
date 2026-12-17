"""
Generates a CSV file with a row for each variable (`Var`)
in the ConcreteModel `m`.
"""

import json
import os
import hashlib
import numpy as np
import pandas as pd

import mimosa
from mimosa.common import (
    PyomoVar,
    get_all_variables,
    get_all_time_dependent_params,
    quant,
    value,
)


def save_output_pyomo(
    params,
    m,
    filename="run1",
    hash_suffix=False,
    folder="output",
    runtime=None,
    iamc=False,
    return_values=False,
):
    # 2. Save the Pyomo variables and data functions
    all_variables = get_all_variables(m) + get_all_time_dependent_params(m)
    return save_output(
        all_variables,
        params,
        m,
        filename,
        "optimisation",
        hash_suffix,
        folder,
        runtime=runtime,
        iamc=iamc,
        return_values=return_values,
    )


def save_output(
    all_variables,
    params,
    m,
    filename,
    scenario_type="optimisation",
    hash_suffix=False,
    folder="output",
    runtime=None,
    iamc=False,
    return_values=False,
):
    # 1. Create a unique identifier
    if hash_suffix:
        settings_hash = hashlib.md5(json.dumps(params).encode()).hexdigest()[:9]
    else:
        settings_hash = ""

    rows = []
    for useful_var in all_variables:
        iamc_name = getattr(useful_var, "iamc_name", None) if iamc else None
        var_to_row(
            rows,
            m,
            useful_var.var,
            useful_var.is_regional,
            useful_var.unit,
            iamc_name=iamc_name,
            iamc=iamc,
        )
    add_derived_global_rows(rows, m, all_variables, iamc=iamc)
    if iamc:
        # Sort variables alphabetically by exported name. The sort is stable,
        # so the original region order is kept within each variable.
        rows.sort(key=lambda row: row[0])
    dataframe = rows_to_dataframe(rows, m, iamc=iamc, scenario=filename)

    # add_param_columns(df, params, id, experiment)

    # 3. Save the CSV file
    os.makedirs(folder + "/", exist_ok=True)
    filename = f"{filename}_{settings_hash}" if hash_suffix else filename

    path = f"{folder}/{filename}.csv"
    dataframe.to_csv(path, float_format="%.6g", index=False)
    print(f"Saved to {path}")

    # 3. Save the param file
    if params is not None:
        # Add MIMOSA version
        params_with_version = {
            "MIMOSA version": mimosa.__version__,
            "Scenario type": scenario_type,
            **params,
        }
        if runtime is not None:
            params_with_version["Runtime (seconds)"] = round(runtime, 2)
        with open(f"{path}.params.json", "w") as fh:
            json.dump(params_with_version, fh)

    # 4. If used in Google Colab, download the created file to the browser, if possible:
    try:
        from IPython import get_ipython

        shell = get_ipython()
    except ImportError:
        shell = None

    if shell is not None and type(shell).__module__.startswith("google.colab"):
        try:
            from google.colab import files

            files.download(path)
        except ImportError:
            pass

    if return_values:
        return dataframe


def var_to_row(rows, m, var, is_regional, unit, iamc_name=None, iamc=False):
    # If var is a list, second element is the name
    if isinstance(var, list):
        name = var[1]
        var = var[0]
    else:
        name = var.name

    # In IAMC mode, use the IAMC name from the variable definition if present
    if iamc_name is not None:
        name = iamc_name

    # In IAMC mode, non-regional series use the World region
    global_region = "World" if iamc else "Global"

    # Check if var is a function or a pyomo variable
    if is_regional:
        for r in m.regions:
            rows.append([name, r, unit] + [value(var[t, r]) for t in m.t])
    else:
        rows.append([name, global_region, unit] + [value(var[t]) for t in m.t])


def add_derived_global_rows(rows, m, all_variables, iamc=False):
    r"""
    Add derived regional and missing global series to the exported results.

    Indirect costs are attributed to damage, mitigation, and adaptation using
    their shares of cumulative direct costs. Only costs before the current time
    step are included, and annual cost flows are weighted by the length of the
    interval over which they affect capital accumulation. Global series are the
    baseline-GDP-weighted aggregations of the regional attributed costs. All
    attributed series are zero in the initial period or when cumulative direct
    costs are zero. Damage and adaptation shares are zero when damages are
    ignored; a missing adaptation-cost series is also treated as zero.

    Some variables are defined only by time and region because their global
    counterparts are not needed while solving the model. To keep selected
    variables available at the global level without adding equations to the
    optimisation problem, MIMOSA derives the corresponding series while exporting
    the results.

    A variable can be aggregated when it:

    - is a Pyomo variable indexed by time and region;
    - does not already have a `global_<variable name>` counterpart.

    Regional population quantities, such as variables measured in `billion
    people`, are summed directly:

    $$
    \text{global population quantity}_t =
    \sum_r \text{population quantity}_{t,r}.
    $$

    Regional cost variables are aggregated when they have `fraction_of_GDP` as
    their unit and contain `costs` in their name.

    If an exported `<variable name>_abs` quantity exists, its regional values are
    used as the numerator:

    $$
    \text{global costs}_t =
    \frac{\sum_r \text{absolute costs}_{t,r}}
    {\href{./#var__global_GDP_gross}{\text{global GDP gross}_t}}.
    $$

    Otherwise, absolute regional costs are reconstructed from the GDP-relative
    values:

    $$
    \text{global costs}_t =
    \frac{\sum_r \left(\text{costs}_{t,r}
    \cdot \href{./#var__GDP_gross}{\text{GDP gross}_{t,r}}\right)}
    {\href{./#var__global_GDP_gross}{\text{global GDP gross}_t}}.
    $$

    Regional adaptation effectiveness variables measured as
    `fraction_of_gross_damages` are weighted by the corresponding sector's
    absolute gross damages. The corresponding gross-damage variable is inferred
    from the name: `<sector>_adaptation_level` uses
    `<sector>_damage_costs_gross`. If global gross damages are zero, the exported
    avoided fraction is `NaN`.

    The resulting `global_*` rows are added only to the exported CSV file. They
    are not added as Pyomo components and therefore cannot be accessed as
    attributes of the model. Global variables that already exist in the model are
    exported normally and are not replaced by this calculation.

    In IAMC mode (`iamc=True`), the derived values are not written as separate
    `global_*` rows: they are appended to the source variable's rows with
    region `World` instead, using the source variable's IAMC name if it has one.
    """
    variables_by_name = {useful_var.name: useful_var for useful_var in all_variables}
    existing_names = set(variables_by_name)

    add_indirect_cost_rows(rows, m, variables_by_name, iamc=iamc)

    people_dimensionality = quant.unit("people", pyomo=False).dimensionality

    for useful_var in all_variables:
        source_var = getattr(useful_var.var, "_var", useful_var.var)
        global_name = f"global_{useful_var.name}"

        if (
            getattr(source_var, "ctype", None) is not PyomoVar
            or useful_var.indices != ["t", "regions"]
            or global_name in existing_names
        ):
            continue

        unit_str = str(useful_var.unit) if useful_var.unit is not None else ""
        unit_dimensionality = (
            quant.unit(unit_str, pyomo=False).dimensionality if unit_str else None
        )

        if unit_dimensionality == people_dimensionality:
            global_values = [
                sum(value(useful_var.var[t, r]) for r in m.regions) for t in m.t
            ]
        elif unit_str == "fraction_of_GDP" and "costs" in useful_var.name:
            absolute_costs = variables_by_name.get(f"{useful_var.name}_abs")
            global_values = []
            for t in m.t:
                if absolute_costs is not None:
                    numerator = sum(value(absolute_costs.var[t, r]) for r in m.regions)
                else:
                    numerator = sum(
                        value(useful_var.var[t, r]) * value(m.GDP_gross[t, r])
                        for r in m.regions
                    )
                global_values.append(numerator / value(m.global_GDP_gross[t]))
        elif unit_str == "fraction_of_gross_damages":
            adapt_level_suffix = "_adaptation_level"
            if not useful_var.name.endswith(adapt_level_suffix):
                continue

            sector_name = useful_var.name[: -len(adapt_level_suffix)]
            gross_damages = variables_by_name.get(f"{sector_name}_damage_costs_gross")
            if gross_damages is None:
                continue

            global_values = []
            for t in m.t:
                gross_damages_abs = {
                    r: value(gross_damages.var[t, r]) * value(m.GDP_gross[t, r])
                    for r in m.regions
                }
                denominator = sum(gross_damages_abs.values())
                numerator = sum(
                    value(useful_var.var[t, r]) * gross_damages_abs[r]
                    for r in m.regions
                )
                global_values.append(
                    np.nan if np.isclose(denominator, 0.0) else numerator / denominator
                )
        else:
            continue

        if iamc:
            export_name = getattr(useful_var, "iamc_name", None) or useful_var.name
            rows.append([export_name, "World", useful_var.unit, *global_values])
        else:
            rows.append([global_name, "Global", useful_var.unit, *global_values])


def add_indirect_cost_rows(rows, m, variables_by_name, iamc=False):
    """Attribute indirect costs to direct cost categories in exported rows."""
    required_names = (
        "indirect_costs",
        "damage_costs_abs",
        "mitigation_costs_abs",
        "baseline_GDP",
    )
    if any(name not in variables_by_name for name in required_names):
        return

    indirect_costs = variables_by_name["indirect_costs"]
    cost_variables = {
        "damage": variables_by_name["damage_costs_abs"].var,
        "mitigation": variables_by_name["mitigation_costs_abs"].var,
        "adaptation": (
            variables_by_name["adaptation_costs_abs"].var
            if "adaptation_costs_abs" in variables_by_name
            else None
        ),
    }
    baseline_gdp = variables_by_name["baseline_GDP"].var
    time_steps = list(m.t)
    ignore_damages = bool(value(getattr(m, "ignore_damages", False)))

    regional_values = {cost_type: {} for cost_type in cost_variables}
    for region in m.regions:
        cumulative_costs = {cost_type: 0.0 for cost_type in cost_variables}
        values = {cost_type: [] for cost_type in cost_variables}

        for position, t in enumerate(time_steps):
            cumulative_total_costs = sum(cumulative_costs.values())
            for cost_type in cost_variables:
                if np.isclose(cumulative_total_costs, 0.0):
                    attributed_costs = 0.0
                else:
                    cost_share = cumulative_costs[cost_type] / cumulative_total_costs
                    attributed_costs = value(indirect_costs.var[t, region]) * cost_share
                values[cost_type].append(attributed_costs)

            if position + 1 < len(time_steps):
                next_t = time_steps[position + 1]
                interval_length = value(m.period_length[next_t])
                for cost_type, cost_var in cost_variables.items():
                    excluded_by_configuration = ignore_damages and cost_type in (
                        "damage",
                        "adaptation",
                    )
                    direct_costs = (
                        0.0
                        if cost_var is None or excluded_by_configuration
                        else value(cost_var[t, region])
                    )
                    cumulative_costs[cost_type] += interval_length * direct_costs

        for cost_type in cost_variables:
            regional_values[cost_type][region] = values[cost_type]
            rows.append(
                [
                    f"indirect_{cost_type}_costs",
                    region,
                    indirect_costs.unit,
                    *values[cost_type],
                ]
            )

    for cost_type in cost_variables:
        global_values = []
        for position, t in enumerate(time_steps):
            numerator = sum(
                regional_values[cost_type][region][position]
                * value(baseline_gdp[t, region])
                for region in m.regions
            )
            global_values.append(numerator / value(m.global_baseline_GDP[t]))

        if iamc:
            rows.append(
                [
                    f"indirect_{cost_type}_costs",
                    "World",
                    indirect_costs.unit,
                    *global_values,
                ]
            )
        else:
            rows.append(
                [
                    f"global_indirect_{cost_type}_costs",
                    "Global",
                    indirect_costs.unit,
                    *global_values,
                ]
            )


def rows_to_dataframe(rows, m, iamc=False, model="MIMOSA", scenario=None):
    years = ["{:g}".format(year) for year in m.year(np.array(m.t))]
    if iamc:
        dataframe = pd.DataFrame(rows, columns=["variable", "region", "unit"] + years)
        dataframe.insert(0, "scenario", scenario)
        dataframe.insert(0, "model", model)
        return dataframe
    columns = ["Variable", "Region", "Unit"] + years
    return pd.DataFrame(rows, columns=columns)


# def add_param_columns(dataframe, params, exp_id, experiment):
#     values = {
#         "carbonbudget": params["emissions"]["carbonbudget"],
#         "minlevel": params["emissions"]["global min level"],
#         "inertia": params["emissions"]["inertia"]["regional"],
#         "gamma": params["economics"]["MAC"]["gamma"],
#         "PRTP": params["economics"]["PRTP"],
#         "damage_coeff": first(params["regions"])["damages"][
#             "a2"
#         ],  # NOTE, only for global run
#         "perc_reversible": params["economics"]["damages"]["percentage reversible"],
#         "TCRE": params["temperature"]["TCRE"],
#     }
#     for i, (name, val) in enumerate(values.items()):
#         dataframe.insert(i + 2, name, val)

#     # Add ID:
#     dataframe.insert(0, "ID", exp_id)
#     if experiment is not None:
#         dataframe.insert(1, "Experiment", experiment)
