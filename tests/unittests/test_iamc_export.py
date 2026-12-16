"""IAMC export flag: variable names in the exported CSV use `iamc_name`."""

import numpy as np
import pandas as pd
from pyomo.environ import ConcreteModel, Set, Var as NativeVar, Param

from mimosa import MIMOSA, load_params
from mimosa.common import PyomoVar, Var, get_all_variables
from mimosa.export.save import save_output, var_to_row


def make_model():
    model = ConcreteModel()
    model.t = Set(initialize=[0, 1], ordered=True)
    model.regions = Set(initialize=["A", "B"], ordered=True)
    model.year = lambda time_points: 2025 + 5 * np.asarray(time_points)
    model.regional_emissions = Var(
        model.t, model.regions, initialize=1.0, iamc="Emissions|CO2"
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


def test_save_output_iamc_flag_renames_variable_column(tmp_path):
    model = make_model()
    all_variables = get_all_variables(model)

    save_output(all_variables, {}, model, "iamc_run", folder=str(tmp_path), iamc=True)
    save_output(all_variables, {}, model, "plain_run", folder=str(tmp_path))

    iamc_df = pd.read_csv(tmp_path / "iamc_run.csv")
    plain_df = pd.read_csv(tmp_path / "plain_run.csv")

    assert "Emissions|CO2" in iamc_df["Variable"].values
    assert "regional_emissions" not in iamc_df["Variable"].values
    # Variables without an IAMC name keep their Pyomo name
    assert "temperature" in iamc_df["Variable"].values

    assert "regional_emissions" in plain_df["Variable"].values
    assert "Emissions|CO2" not in plain_df["Variable"].values


def test_simulation_export_uses_iamc_name(tmp_path):
    params = load_params()
    params["time"]["end"] = 2030
    params["time"]["periods"] = {}

    model = MIMOSA(params, prerun=False)
    simulation = model.run_simulation(mitigation_level=0.5)
    model.save_simulation(simulation, "sim", folder=str(tmp_path), iamc=True)

    dataframe = pd.read_csv(tmp_path / "sim.csv")
    assert "Emissions|CO2" in dataframe["Variable"].values
    assert "regional_emissions" not in dataframe["Variable"].values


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
