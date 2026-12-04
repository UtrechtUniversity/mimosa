"""Variable construction with optional IAMC metadata."""

from pyomo.environ import Var as PyomoVar


def Var(*args, iamc=None, **kwargs) -> PyomoVar:
    """Create a native Pyomo variable with an optional IAMC name.

    Ordinary Pyomo arguments are forwarded unchanged. Use ``PyomoVar`` for
    component filters and type checks; this function is a factory, not a class.
    """
    variable = PyomoVar(*args, **kwargs)
    variable.iamc_name = iamc
    return variable
