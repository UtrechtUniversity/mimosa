"""Compatibility of MIMOSA's variable factory with native Pyomo components."""

from pyomo.environ import ConcreteModel, Set, Var as NativeVar, units, value

from mimosa.common import PyomoVar, Var, get_all_variables
from mimosa.core.simulation.objects import SimulationObjectModel


def test_iamc_metadata_preserves_pyomo_behavior_and_survives_cloning():
    model = ConcreteModel()
    model.t = Set(initialize=[0, 1], ordered=True)
    model.regions = Set(initialize=["A", "B"], ordered=True)
    model.year = lambda t: 2025 + 5 * t
    model.emissions = Var(
        model.t,
        model.regions,
        initialize=lambda m, t, r: t + 1,
        bounds=(0, 10),
        units=units.kg,
        doc="Regional emissions",
        iamc="Emissions|CO2",
    )
    model.other = Var(model.t, initialize=2)
    clone = model.clone()

    assert PyomoVar is NativeVar
    assert isinstance(model.emissions, NativeVar)
    assert model.emissions.ctype is NativeVar
    assert model.emissions.iamc_name == "Emissions|CO2"
    assert model.other.iamc_name is None
    assert model.emissions.doc == "Regional emissions"
    assert str(units.get_units(model.emissions)) == "kg"
    assert model.emissions[1, "A"].bounds == (0, 10)
    assert value(model.emissions[1, "A"]) == 2
    assert clone.emissions.iamc_name == "Emissions|CO2"
    assert [v.name for v in get_all_variables(model)] == ["emissions", "other"]
    simulation = SimulationObjectModel(model)
    assert simulation.emissions[1, "A"] == 2


def test_scalar_variable_accepts_iamc_metadata():
    model = ConcreteModel()
    model.scalar = Var(initialize=3, iamc="Example")

    assert isinstance(model.scalar, NativeVar)
    assert model.scalar.iamc_name == "Example"
    assert value(model.scalar) == 3
