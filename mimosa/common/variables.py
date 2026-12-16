"""Variable construction with optional IAMC metadata."""

import inspect
import os

from pyomo.environ import Var as PyomoVar

# Directory that definition_file paths are relative to: the parent of the mimosa
# package, i.e. the repository root in a checkout (site-packages when installed).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _relative_source(filename: str) -> str:
    """Return filename relative to the repo root, or absolute if outside it."""
    relative = os.path.relpath(os.path.abspath(filename), _REPO_ROOT)
    return filename if relative.startswith("..") else relative


def Var(*args, iamc=None, **kwargs) -> PyomoVar:
    """Create a native Pyomo variable with an optional IAMC name.

    Ordinary Pyomo arguments are forwarded unchanged. Use ``PyomoVar`` for
    component filters and type checks; this function is a factory, not a class.
    """
    variable = PyomoVar(*args, **kwargs)
    variable.iamc_name = iamc

    # Add the filename and line number of the Var(...) call to the variable object
    frame = inspect.currentframe().f_back  # the function containing the Var(...) call
    variable.definition_file = _relative_source(frame.f_code.co_filename)
    variable.definition_line = frame.f_lineno

    del frame  # avoid a reference cycle
    return variable
