"""IAMC export flag: variable names, World region and column layout."""

import numpy as np
import pandas as pd
from pyomo.environ import ConcreteModel, Set, Param

from mimosa import MIMOSA, load_params
from mimosa.common import PyomoVar, Var, get_all_variables, get_indices, quant
from mimosa.export.save import save_output, var_to_row


def make_model():
    model = ConcreteModel()
    model.t = Set(initialize=[0, 1], ordered=True)
    model.regions = Set(initialize=["A", "B"], ordered=True)
    model.year = lambda time_points: 2025 + 5 * np.asarray(time_points)
    model.regional_emissions = Var(
        model.t,
        model.regions,
        initialize=1.0,
        units=quant.unit("people"),
        iamc="Emissions|CO2",
    )
    model.temperature = Var(model.t, initialize=2.0)
    model.some_param = Param(model.t, initialize=3.0)
    return model


def test_useful_var_reads_iamc_name():
    model = make_model()
    variables = {v.name: v for v in get_all_variables(model)}

    assert variables["regional_emissions"].iamc_name == "Emissions|CO2"
    assert variables["temperature"].iamc_name is None


def test_var_to_row_prefers_iamc_name():
    model = make_model()
    rows = []
    var_to_row(rows, model, model.regional_emissions, True, None, iamc_name="Emissions|CO2")
    var_to_row(rows, model, model.temperature, False, None)

    names = [row[0] for row in rows]
    assert names == ["Emissions|CO2", "Emissions|CO2", "temperature"]


def test_var_to_row_uses_world_region_in_iamc_mode():
    model = make_model()
    rows = []
    var_to_row(rows, model, model.temperature, False, None, iamc=True)
    var_to_row(rows, model, model.temperature, False, None)

    assert rows[0][1] == "World"
    assert rows[1][1] == "Global"


def test_save_output_iamc_flag_renames_variable_column(tmp_path):
    model = make_model()
    all_variables = get_all_variables(model)

    save_output(all_variables, {}, model, "iamc_run", folder=str(tmp_path), iamc=True)
    save_output(all_variables, {}, model, "plain_run", folder=str(tmp_path))

    iamc_df = pd.read_csv(tmp_path / "iamc_run.csv")
    plain_df = pd.read_csv(tmp_path / "plain_run.csv")

    assert "Emissions|CO2" in iamc_df["variable"].values
    assert "regional_emissions" not in iamc_df["variable"].values
    # Variables without an IAMC name keep their Pyomo name
    assert "temperature" in iamc_df["variable"].values

    assert "regional_emissions" in plain_df["Variable"].values
    assert "Emissions|CO2" not in plain_df["Variable"].values


def test_save_output_iamc_layout_folds_global_rows_into_world(tmp_path):
    model = make_model()
    all_variables = get_all_variables(model)

    save_output(all_variables, {}, model, "iamc_run", folder=str(tmp_path), iamc=True)
    save_output(all_variables, {}, model, "plain_run", folder=str(tmp_path))

    iamc_df = pd.read_csv(tmp_path / "iamc_run.csv")
    plain_df = pd.read_csv(tmp_path / "plain_run.csv")

    # IAMC column layout: model, scenario, variable, region, unit, years
    assert list(iamc_df.columns) == [
        "model",
        "scenario",
        "variable",
        "region",
        "unit",
        "2025",
        "2030",
    ]
    assert (iamc_df["model"] == "MIMOSA").all()
    assert (iamc_df["scenario"] == "iamc_run").all()

    # The derived global series is appended to the variable with region World
    emissions = iamc_df[iamc_df["variable"] == "Emissions|CO2"]
    assert sorted(emissions["region"]) == ["A", "B", "World"]
    world_row = emissions[emissions["region"] == "World"]
    assert world_row["2025"].item() == 2.0  # 1.0 per region, summed over A and B

    # Non-regional variables use region World as well
    temperature = iamc_df[iamc_df["variable"] == "temperature"]
    assert temperature["region"].tolist() == ["World"]

    # Variables are sorted alphabetically by exported name ...
    variable_order = list(dict.fromkeys(iamc_df["variable"]))
    assert variable_order == sorted(variable_order)
    # ... while the original region order is kept within a variable
    emissions_regions = emissions["region"].tolist()
    assert emissions_regions == ["A", "B", "World"]

    # Default output is unchanged: capitalised columns, Global region, global_ row
    assert list(plain_df.columns)[:3] == ["Variable", "Region", "Unit"]
    assert "global_regional_emissions" in plain_df["Variable"].values
    global_row = plain_df[plain_df["Variable"] == "global_regional_emissions"]
    assert global_row["Region"].tolist() == ["Global"]
    assert plain_df[plain_df["Variable"] == "temperature"]["Region"].tolist() == ["Global"]


def test_simulation_export_uses_iamc_name_and_world(tmp_path):
    params = load_params()
    params["time"]["end"] = 2030
    params["time"]["periods"] = {}

    model = MIMOSA(params, prerun=False)
    simulation = model.run_simulation(mitigation_level=0.5)
    model.save_simulation(simulation, "sim", folder=str(tmp_path), iamc=True)

    dataframe = pd.read_csv(tmp_path / "sim.csv")
    assert "Emissions|CO2" in dataframe["variable"].values
    assert "regional_emissions" not in dataframe["variable"].values
    assert "global_emissions" not in dataframe["variable"].values
    # The model-defined global_emissions variable is exported as the World row
    emissions = dataframe[dataframe["variable"] == "Emissions|CO2"]
    assert "World" in emissions["region"].values
    assert dataframe.columns[0] == "model"
    variable_order = list(dict.fromkeys(dataframe["variable"]))
    assert variable_order == sorted(variable_order)


def test_iamc_names_unique_within_same_index_structure():
    params = load_params()
    params["time"]["end"] = 2030
    params["time"]["periods"] = {}
    model = MIMOSA(params, prerun=False).concrete_model

    seen = {}
    for var in model.component_objects(PyomoVar):
        iamc_name = getattr(var, "iamc_name", None)
        if iamc_name is None or var.name.startswith("_"):
            continue
        # Regional and global counterparts may share an IAMC name (they are
        # distinguished by region), but two variables with the same indices
        # may not.
        key = (iamc_name, tuple(get_indices(var)))
        assert key not in seen, (
            f"IAMC name {iamc_name!r} used by both {seen[key]!r} and {var.name!r} "
            f"with identical indices {key[1]}"
        )
        seen[key] = var.name


def test_iamc_export_has_no_duplicate_variable_region_rows(tmp_path):
    params = load_params()
    params["time"]["end"] = 2030
    params["time"]["periods"] = {}

    model = MIMOSA(params, prerun=False)
    simulation = model.run_simulation(mitigation_level=0.5)
    model.save_simulation(simulation, "sim", folder=str(tmp_path), iamc=True)

    dataframe = pd.read_csv(tmp_path / "sim.csv")
    duplicated = dataframe.duplicated(subset=["variable", "region"])
    assert not duplicated.any(), dataframe[duplicated][
        ["variable", "region"]
    ].drop_duplicates().to_string(index=False)


def test_simulation_export_default_keeps_pyomo_names(tmp_path):
    params = load_params()
    params["time"]["end"] = 2030
    params["time"]["periods"] = {}

    model = MIMOSA(params, prerun=False)
    simulation = model.run_simulation(mitigation_level=0.5)
    model.save_simulation(simulation, "sim", folder=str(tmp_path))

    dataframe = pd.read_csv(tmp_path / "sim.csv")
    assert "regional_emissions" in dataframe["Variable"].values
    assert "Emissions|CO2" not in dataframe["Variable"].values
    assert "Global" in dataframe["Region"].values
