"""
Common functions and utilities
"""

import os
import time
import yaml
from functools import wraps
from mimosa.common import logger

# Directory that source-location paths are relative to: the parent of the mimosa
# package, i.e. the repository root in a checkout (site-packages when installed).
SOURCE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def relative_source(filename: str) -> str:
    """Return filename relative to the repo root, or absolute if outside it.

    Separators are normalized to "/" so the result is stable across platforms
    and safe to embed in URLs (e.g. GitHub blob links in the documentation).
    """
    relative = os.path.relpath(os.path.abspath(filename), SOURCE_ROOT)
    if relative.startswith(".."):
        return filename
    return relative.replace(os.sep, "/")


def firstk(dictionary):
    """Returns the first key of a dictionary"""
    keys = list(dictionary.keys())
    return keys[0]


def first(dictionary):
    """Returns the first element (value) of a dictionary"""
    return dictionary[firstk(dictionary)]


def timer(name, log=False, store_as=None):
    """Decorator which times functions

    Arguments:
        name {str} -- Description of the function
        log {bool} -- Log the elapsed time in addition to printing it
        store_as {str | None} -- Attribute name on the first argument in which to
            store the elapsed time
    """

    def decorator(fct):
        @wraps(fct)
        def wrapper(*args, **kwargs):
            time1 = time.perf_counter()
            result = fct(*args, **kwargs)
            elapsed = time.perf_counter() - time1
            if store_as is not None:
                setattr(args[0], store_as, elapsed)
            message = "{} took {:.3g} seconds.".format(name, elapsed)
            if log:
                logger.info(message)
            print(message)
            return result

        return wrapper

    return decorator


def load_yaml(filename):
    full_filename = os.path.join(
        os.path.dirname(__file__), "../inputdata/config/", filename
    )
    with open(full_filename, "r", encoding="utf8") as configfile:
        output = yaml.safe_load(configfile)
    return output


class MimosaSolverWarning(Warning):
    pass


def load_from_registry(name: str, registry: dict):
    """
    Load a model component from the registry by name.
    Raises NotImplementedError if the name is not found.
    """
    try:
        return registry[name]
    except KeyError:
        raise NotImplementedError(
            f"Module `{name}` not implemented. Available modules: {list(registry.keys())}"
        )
