"""Variable construction with optional IAMC metadata."""

import inspect

from pyomo.environ import Var as PyomoVar

from mimosa.common.utils import relative_source


def Var(*args, iamc=None, **kwargs) -> PyomoVar:
    """Create a native Pyomo variable with an optional IAMC name.

    Ordinary Pyomo arguments are forwarded unchanged. Use ``PyomoVar`` for
    component filters and type checks; this function is a factory, not a class.
    """
    variable = PyomoVar(*args, **kwargs)
    variable.iamc_name = iamc

    # Add the filename and line number of the Var(...) call to the variable object
    frame = inspect.currentframe().f_back  # the function containing the Var(...) call
    variable.definition_file = relative_source(frame.f_code.co_filename)
    variable.definition_line = frame.f_lineno

    del frame  # avoid a reference cycle
    return variable
