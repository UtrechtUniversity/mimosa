"""Discover export-derived series from declarations and evaluate them on demand."""

from dataclasses import dataclass
from typing import Tuple

import numpy as np

from mimosa.common import PyomoVar, quant, value


@dataclass(frozen=True)
class DerivedOutput:
    name: str
    unit: object
    dimensions: Tuple[str, ...]
    description: str
    calculation: str


def _regional_sum(m, regional):
    for t in m.t:
        yield sum(value(regional[t, r]) for r in m.regions)


def _cost_fraction(m, costs, absolute):
    for t in m.t:
        if absolute:
            total = sum(value(costs[t, r]) for r in m.regions)
        else:
            total = sum(
                value(costs[t, r]) * value(m.GDP_gross[t, r]) for r in m.regions
            )
        yield total / value(m.global_GDP_gross[t])


def _adaptation_fraction(m, level, damages):
    for t in m.t:
        weights = {
            r: value(damages[t, r]) * value(m.GDP_gross[t, r]) for r in m.regions
        }
        total = sum(weights.values())
        avoided = sum(value(level[t, r]) * weights[r] for r in m.regions)
        yield np.nan if np.isclose(total, 0.0) else avoided / total


def global_aggregations(m, variables, iamc=False):
    """Yield each missing global output and a lazy iterator over its values.

    In IAMC mode (`iamc=True`), the output name is the source variable's IAMC
    name (or its Pyomo name) instead of `global_<name>`, so the derived series
    folds into the source variable when the caller uses region `World`.
    """
    people = quant.unit("people", pyomo=False).dimensionality
    for name, regional in variables.items():
        source = getattr(regional.var, "_var", regional.var)
        global_name = f"global_{name}"
        if (
            getattr(source, "ctype", None) is not PyomoVar
            or regional.indices != ["t", "regions"]
            or global_name in variables
        ):
            continue

        unit = str(regional.unit) if regional.unit is not None else ""
        if unit and quant.unit(unit, pyomo=False).dimensionality == people:
            calculation = f"Sum `{name}` across regions."
            values = _regional_sum(m, regional.var)
        elif unit == "fraction_of_GDP" and "costs" in name:
            absolute = variables.get(f"{name}_abs")
            if absolute is not None:
                calculation = f"Sum `{absolute.name}` across regions and divide by `global_GDP_gross`."
                values = _cost_fraction(m, absolute.var, absolute=True)
            else:
                calculation = (
                    f"Multiply `{name}` by `GDP_gross` in each region, sum across regions "
                    "and divide by `global_GDP_gross`."
                )
                values = _cost_fraction(m, regional.var, absolute=False)
        elif unit == "fraction_of_gross_damages" and name.endswith("_adaptation_level"):
            sector = name[: -len("_adaptation_level")]
            damages = variables.get(f"{sector}_damage_costs_gross")
            if damages is None:
                continue
            calculation = (
                f"Average `{name}` across regions, weighting by `{damages.name}` "
                "times `GDP_gross`. The result is undefined when global gross damages are zero."
            )
            values = _adaptation_fraction(m, regional.var, damages.var)
        else:
            continue

        description = source.doc or name.replace("_", " ").capitalize() + "."
        output_name = (getattr(regional, "iamc_name", None) or name) if iamc else global_name
        yield DerivedOutput(
            output_name, regional.unit, ("t",), description, calculation
        ), values


def indirect_cost_outputs(variables):
    """Return regional and global attribution outputs for each cost category."""
    required = (
        "indirect_costs",
        "damage_costs_abs",
        "mitigation_costs_abs",
        "baseline_GDP",
    )
    if any(name not in variables for name in required):
        return {}

    unit = variables["indirect_costs"].unit
    categories = ("damage", "mitigation", "adaptation")
    direct_costs = ", ".join(
        f"`{category}_costs_abs`"
        for category in categories
        if f"{category}_costs_abs" in variables
    )
    outputs = {}
    for category in categories:
        name = f"indirect_{category}_costs"
        description = (
            f"Indirect costs attributed to {category}, as a fraction of baseline GDP."
        )
        regional = DerivedOutput(
            name,
            unit,
            ("t", "regions"),
            description,
            f"Multiply `indirect_costs` by the {category} share of cumulative direct costs "
            f"({direct_costs}). Each earlier period contributes its annual costs times its duration. "
            "Attribution starts at zero and is zero when cumulative direct costs are zero. "
            "Damage and adaptation contributions are zero when damages are ignored. "
            "Missing adaptation costs count as zero.",
        )
        worldwide = DerivedOutput(
            f"global_{name}",
            unit,
            ("t",),
            description,
            f"Multiply `{name}` by `baseline_GDP` in each region, sum across regions "
            "and divide by `global_baseline_GDP`.",
        )
        outputs[category] = regional, worldwide
    return outputs


def add_indirect_cost_rows(rows, m, variables_by_name, iamc=False):
    """Attribute indirect costs to direct cost categories in exported rows.

    In IAMC mode (`iamc=True`), the worldwide attribution uses the regional
    output's name with region `World` instead of a separate `global_*` row.
    """
    outputs = indirect_cost_outputs(variables_by_name)
    if not outputs:
        return
    indirect_costs = variables_by_name["indirect_costs"]
    cost_variables = {
        category: variables_by_name[f"{category}_costs_abs"].var
        if f"{category}_costs_abs" in variables_by_name
        else None
        for category in outputs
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
                    outputs[cost_type][0].name,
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
                    outputs[cost_type][0].name,
                    "World",
                    indirect_costs.unit,
                    *global_values,
                ]
            )
        else:
            rows.append(
                [
                    outputs[cost_type][1].name,
                    "Global",
                    indirect_costs.unit,
                    *global_values,
                ]
            )
