"""Shared model and variable metadata for the documentation build.

Named configurations cover selectable modules and variable-declaring options.
They are documentation examples, not an exhaustive combination of all settings.
"""

import os
import re
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional, Tuple

from mimosa import MIMOSA, __version__
from mimosa.common import (
    ConcreteModel,
    UsefulVar,
    PyomoVar,
    get_all_time_dependent_params,
)
from mimosa.common.config.parseconfig import check_params
from mimosa.common.pyomo_utils import get_indices, get_unit
from mimosa.common.utils import SOURCE_ROOT
from mimosa.components.after_initialisation import avoided_damages
from mimosa.export.derived_outputs import global_aggregations, indirect_cost_outputs


def _damage_config(module, **options):
    return {
        "model structure": {"damage module": module},
        "economics": {"damages": options},
    }


def _effortsharing_config(module):
    # Use the trading and welfare choices recommended by the component docs.
    return {
        "model structure": {
            "effortsharing module": module,
            "emissiontrade module": "emissiontrade",
            "welfare module": "cost_minimising",
        },
        "economics": {"MAC": {"rel_mitigation_costs_min_level": -0.5}},
    }


# Every entry is a set of overrides on the ordinary model defaults. Keep these
# explicit so new variable-declaring branches are easy to add and review.
DOCUMENTATION_CONFIGS = {
    "coacch": _damage_config(
        "COACCH", coacch_slr_withadapt=True, coacch_combined_slr_nonslr_damages=False
    ),
    "accreu_noadaptation": _damage_config(
        "ACCREU", accreu={"adaptation": "noadaptation", "monetise_mortality": True}
    ),
    "accreu_sectoral": _damage_config(
        "ACCREU", accreu={"adaptation": "sectoral", "monetise_mortality": True}
    ),
    "accreu_sectoral_solver_adapt": {
        **_damage_config(
            "ACCREU",
            accreu={
                "adaptation": "sectoral",
                "monetise_mortality": True,
                "adaptation_determination": "solver_control",
            },
        ),
        "emissions": {"baseline carbon intensity": False},
    },
    "accreu_sectoral_no_mortality_monetisation": _damage_config(
        "ACCREU", accreu={"adaptation": "sectoral", "monetise_mortality": False}
    ),
    "emissiontrade": {"model structure": {"emissiontrade module": "emissiontrade"}},
    "effortsharing_equal_mitigation_costs": _effortsharing_config(
        "equal_mitigation_costs"
    ),
    "financialtransfer_globaldamagepool": {
        "model structure": {"financialtransfer module": "globaldamagepool"}
    },
    "effortsharing_equal_total_costs": _effortsharing_config("equal_total_costs"),
    "effortsharing_per_cap_convergence": _effortsharing_config("per_cap_convergence"),
    "effortsharing_ability_to_pay": _effortsharing_config("ability_to_pay"),
    "effortsharing_equal_cumulative_per_cap": _effortsharing_config(
        "equal_cumulative_per_cap"
    ),
    "welfare_cost_minimising": {
        "model structure": {"welfare module": "cost_minimising"}
    },
    "welfare_inequal_aversion_general": {
        "model structure": {"welfare module": "inequal_aversion_general"}
    },
    "objective_globalcosts": {"model structure": {"objective module": "globalcosts"}},
}


def format_location(
    definition_file: Optional[str], definition_line: Optional[int]
) -> Optional[str]:
    """Format a captured source location as file:line, or None if unknown."""
    if definition_file is None:
        return None
    return (
        f"{definition_file}:{definition_line}"
        if definition_line is not None
        else definition_file
    )


def _read_text(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf8") as handle:
            return handle.read()
    except OSError:
        return None


@lru_cache(maxsize=1)
def _github_repo_url() -> Optional[str]:
    """The repository URL declared in mkdocs.yml, without a trailing slash.

    mkdocs.yml uses Python-specific YAML tags, so the repo_url line is extracted
    with a regex instead of parsing the whole file.
    """
    config_text = _read_text(os.path.join(SOURCE_ROOT, "mkdocs.yml")) or ""
    match = re.search(r"^repo_url:\s*(\S+)\s*$", config_text, re.MULTILINE)
    return match.group(1).rstrip("/") if match else None


_RELEASE_VERSION = re.compile(r"^\d+\.\d+\.\d+$")


def _source_ref() -> Optional[str]:
    """The release tag matching mimosa.__version__, or None for dev versions."""
    if _RELEASE_VERSION.match(__version__):
        return f"v{__version__}"
    return None


def github_source_url(path: Optional[str], line: Optional[int]) -> Optional[str]:
    """GitHub blob URL for a repo-relative source path at the current release tag.

    Returns None when the location should not be linked: absolute paths (files
    outside this repository), a missing repo URL, or a non-release version
    with no matching tag.
    """
    if not path or os.path.isabs(path):
        return None
    repo_url = _github_repo_url()
    ref = _source_ref()
    if repo_url is None or ref is None:
        return None
    url = f"{repo_url}/blob/{ref}/{path}"
    return f"{url}#L{line}" if line is not None else url


@dataclass(frozen=True)
class VariableMetadata:
    """Reference card metadata, with no model references or variable values."""

    name: str
    description: Optional[str]
    unit: str
    dimensions: Tuple[str, ...]
    context: str
    has_declared_units: bool
    requires_baseline: bool = False
    definition_file: Optional[str] = None
    definition_line: Optional[int] = None
    equation_file: Optional[str] = None
    equation_line: Optional[int] = None
    export_calculation: str = ""


def collect_variables(
    model: ConcreteModel,
    context: str,
    baseline_variables: Tuple[str, ...] = (),
    equations: Tuple = (),
) -> Tuple[VariableMetadata, ...]:
    """Snapshot public Var declarations without reading their values.

    Missing descriptions and units are preserved for later validation. In
    particular, Pyomo can report dimensionless units even when none were declared.
    Parameters and export-derived output series are not model variables.

    ``definition_file``/``definition_line`` record where the Var was declared and
    ``equation_file``/``equation_line`` where its equation's rhs is defined, both
    captured at construction time; they are None when unavailable.
    """
    equations_by_name = {equation.name: equation for equation in equations}

    def metadata(var) -> VariableMetadata:
        equation = equations_by_name.get(var.name)
        return VariableMetadata(
            name=var.name,
            description=var.doc,
            unit=get_unit(var),
            dimensions=tuple(get_indices(var)) if var.is_indexed() else (),
            context=context,
            has_declared_units=var.get_units() is not None,
            requires_baseline=var.name in baseline_variables,
            definition_file=getattr(var, "definition_file", None),
            definition_line=getattr(var, "definition_line", None),
            equation_file=getattr(equation, "definition_file", None),
            equation_line=getattr(equation, "definition_line", None),
        )

    return tuple(
        metadata(var)
        for var in sorted(model.component_objects(PyomoVar), key=lambda var: var.name)
        if not var.name.startswith("_")
    )


@dataclass(frozen=True)
class DocumentationContext:
    """The model shared by parameter, constraint and variable documentation."""

    model: ConcreteModel
    parser_tree: dict
    variables: Tuple[VariableMetadata, ...]
    params: dict
    equations: tuple = ()
    baseline_equations: tuple = ()


@lru_cache(maxsize=None)
def get_documentation_context(context: str = "default") -> DocumentationContext:
    """Construct each named documentation model once, without a prerun.

    Both MkDocs entry points import this provider through docs.scripts so they
    share the cache for the command's lifetime, including live serve rebuilds.
    The former default context is an alias for coacch.
    Baseline-dependent declarations are added without attaching or evaluating
    their equations; no baseline simulation or solve is performed here.
    """
    if context == "default":
        return get_documentation_context("coacch")
    if context not in DOCUMENTATION_CONFIGS:
        raise ValueError(f"Unknown documentation context: {context!r}")
    params, parser_tree = check_params(
        deepcopy(DOCUMENTATION_CONFIGS[context]), return_parser_tree=True
    )
    engine = MIMOSA(params, prerun=False)
    model = engine.concrete_model
    baseline_equations = tuple(avoided_damages.get_constraints(model))
    baseline_variables = tuple(equation.lhs for equation in baseline_equations)
    # Same join order as the dependency graph: baseline equations win name clashes.
    all_equations = tuple(engine.equations) + baseline_equations
    return DocumentationContext(
        model=model,
        parser_tree=parser_tree,
        variables=collect_variables(model, context, baseline_variables, all_equations),
        params=params,
        equations=tuple(engine.equations),
        baseline_equations=baseline_equations,
    )


def collect_export_variables(model, context):
    """Describe the exporter's additional rows without consuming their values."""
    variables = {
        var.name: UsefulVar(model, var)
        for var in model.component_objects(PyomoVar)
        if not var.name.startswith("_") and "t" in get_indices(var)
    }
    variables.update((p.name, p) for p in get_all_time_dependent_params(model))
    outputs = [output for output, _ in global_aggregations(model, variables)]
    for regional, worldwide in indirect_cost_outputs(variables).values():
        outputs.extend((regional, worldwide))
    return tuple(
        VariableMetadata(
            name=output.name,
            description=output.description,
            unit=str(output.unit),
            dimensions=output.dimensions,
            context=context,
            has_declared_units=output.unit is not None,
            export_calculation=output.calculation,
        )
        for output in outputs
    )


@lru_cache(maxsize=1)
def get_variable_catalogue() -> Tuple[VariableMetadata, ...]:
    """Collect model variables and export-derived series in each configuration."""
    catalogue = []
    for name in DOCUMENTATION_CONFIGS:
        context = get_documentation_context(name)
        catalogue.extend(context.variables)
        catalogue.extend(collect_export_variables(context.model, name))
    return tuple(catalogue)


def clear_documentation_cache():
    """Release contexts and metadata at command startup and shutdown."""
    get_variable_catalogue.cache_clear()
    get_documentation_context.cache_clear()
    _github_repo_url.cache_clear()
