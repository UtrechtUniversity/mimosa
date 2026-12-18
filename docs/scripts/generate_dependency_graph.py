"""Generate documentation graphs from the shared, cached documentation models.

MkDocs calls this once per build command or serve session. Only symbolic
constraints are inspected; no simulation or optimisation is performed.
"""

import importlib.util
import json
import math
import os
from collections import deque
from functools import lru_cache
from types import SimpleNamespace
from typing import Optional
from urllib.parse import urlencode

import networkx as nx
from networkx.drawing.nx_agraph import to_agraph

from mimosa.common import PyomoVar, add_constraint
from mimosa.common.config.parseconfig import check_params
from mimosa.core.simulation.helpers import calc_dependencies
from docs.scripts import variable_docs
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

DEPENDENCY_GRAPH_MARKER = "{dependency_graph::viewer}"

# Card set numbers of workshop subsets. Their colours are defined once as the
# --set-N custom properties in docs/assets/extra.css, which colour the SVG nodes.
CARD_SETS = tuple(range(1, 7))

# Named variable subsets of a context's graph, for pages that set the
# `graph_subset` frontmatter value. Each file maps variable names to card sets.
GRAPH_SUBSETS = {
    "stsi_variable_subset": {
        "context": "accreu_sectoral_solver_adapt",
        "file": "../workshops/stsi/list_variables_stsi.py",
    },
}


def load_subset_variables(name: str) -> dict:
    """Load a subset's variable to card set mapping from its workshop file."""
    path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), GRAPH_SUBSETS[name]["file"])
    )
    module_spec = importlib.util.spec_from_file_location(
        f"docs_graph_subset_{name}", path
    )
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    variables = getattr(module, "variables", None)
    if not isinstance(variables, dict) or not all(
        isinstance(key, str) and isinstance(value, int)
        for key, value in variables.items()
    ):
        raise ValueError(f"{path}: expected a dict of variable name to card set number")
    unknown_sets = set(variables.values()) - set(CARD_SETS)
    if unknown_sets:
        raise ValueError(f"{path}: unknown card sets {sorted(unknown_sets)}")
    return variables


def subset_graph(graph, variables: dict):
    """Keep the listed variables, shortcutting dependencies through removed ones.

    If a -> b -> c and b is not kept, the subset gains a direct a -> c edge, so
    dependencies stay visible without the hidden intermediates.
    """
    unknown = set(variables) - set(graph)
    if unknown:
        raise ValueError(f"Subset variables missing from the graph: {sorted(unknown)}")
    keep = set(variables)
    sub = nx.DiGraph()
    sub.add_nodes_from(
        (node, data) for node, data in graph.nodes(data=True) if node in keep
    )
    for source, target, data in graph.edges(data=True):
        if source in keep and target in keep:
            sub.add_edge(source, target, **data)
    for source in keep:
        # Breadth-first through removed nodes only, stopping at kept nodes.
        removed_distance = {}
        queue = deque((successor, 1) for successor in graph.successors(source))
        seen = set()
        while queue:
            node, distance = queue.popleft()
            if node in seen:
                continue
            seen.add(node)
            if node in keep:
                removed_distance[node] = distance
            else:
                queue.extend(
                    (successor, distance + 1) for successor in graph.successors(node)
                )
        for target, distance in removed_distance.items():
            if target != source:
                sub.add_edge(source, target, type="dependency")
    return sub


def subset_legend_html(sets: dict) -> str:
    return "".join(
        f'<span class="dependency-set-key dependency-set-{number}">Card set {number}</span>'
        for number in sorted(set(sets.values()))
    )


def render_dependency_graph_viewer(
    context: str = "coacch", subset: Optional[str] = None
) -> str:
    """The interactive graph panel, embedded on a page instead of in a dialog."""
    subset_attribute = f' data-graph-subset="{subset}"' if subset else ""
    return f"""<div class="dependency-graph" id="dependency-graph-viewer" data-variable-context="{context}"{subset_attribute}>
  <div class="dependency-graph-header">
    <div class="dependency-graph-toolbar">
      <div class="dependency-graph-controls">
        <label>Variable <select aria-label="Graph variable"></select></label>
        <button type="button" data-action="zoom-out" aria-label="Zoom out">−</button>
        <output class="dependency-graph-zoom" aria-label="Graph zoom"></output>
        <button type="button" data-action="zoom-in" aria-label="Zoom in">+</button>
        <button type="button" data-action="fit">Fit graph</button>
        <button type="button" data-action="fullscreen" aria-label="Open the graph in a dialog" title="Open in dialog">⤢ Full screen</button>
      </div>
      <div class="dependency-graph-legend">
        <span class="dependency-control-key">Control variable</span>
        <span class="dependency-calculated-key">Calculated variable</span>
        <span class="dependency-selected-key">Selected variable</span>
        <span class="dependency-incoming-key">Incoming: depends on</span>
        <span class="dependency-outgoing-key">Outgoing: used by</span>
        <span class="dependency-previous-key">Previous time step</span>
      </div>
    </div>
    <div class="dependency-graph-parameters">
      <p class="dependency-graph-parameters-title">Required parameters</p>
      <div class="dependency-graph-configuration md-typeset"></div>
    </div>
  </div>
  <div class="dependency-graph-message" role="status" hidden></div>
  <div class="dependency-graph-viewport">
    <p>Loading dependency graph…</p>
  </div>
  <noscript>Enable JavaScript to explore the dependency graph.</noscript>
</div>"""


def render_graph(graph, context=None, sets: Optional[dict] = None):
    """Export variable roles and both edge types, laying out by current time.

    With `sets`, nodes are coloured by card set instead of by variable role.
    """
    drawing = to_agraph(graph)
    drawing.graph_attr.update(
        rankdir="LR", nodesep="0.35", ranksep="0.8", bgcolor="transparent"
    )
    drawing.node_attr.update(
        shape="box",
        style="rounded,filled",
        fontname="sans-serif",
        fontsize="13",
        margin="0.14,0.1",
    )
    drawing.edge_attr.update(color="#999", arrowsize="0.7")

    for node in drawing.nodes():
        name = str(node)
        parts = name.split("_")
        middle = (len(parts) + 1) // 2
        label = "_".join(parts[:middle])
        if middle < len(parts):
            label += "\n" + "_".join(parts[middle:])
        query = {"graph_variable": name}
        if context is not None:
            query["graph_context"] = context
        attributes = {
            "label": label,
            "id": f"dependency-node-{name}",
            "URL": "?" + urlencode(query) + "#dependency-graph",
            "tooltip": name,
        }
        if sets is not None:
            # The set-N class carries the colour; extra.css owns the palette.
            attributes.update(**{"class": f"set-{sets[name]}"})
        else:
            attributes.update(
                fillcolor=(
                    "#89a041" if graph.nodes[name].get("has_equation") else "#ed6a2f"
                ),
                **{
                    "class": (
                        "calculated"
                        if graph.nodes[name].get("has_equation")
                        else "control"
                    )
                },
            )
        node.attr.update(**attributes)

    for source, target, data in graph.edges(data=True):
        previous_time = data["type"] == "prev_time_dependency"
        edge = drawing.get_edge(source, target)
        edge.attr.update(
            constraint="false" if previous_time else "true",
            style="dashed" if previous_time else "solid",
            color="#cccccc" if previous_time else "#999999",
            **{"class": "previous-time" if previous_time else "current-time"},
        )

    return drawing.draw(format="svg", prog="dot")


def write_graph(graph, output, context=None):
    """Save an SVG for standalone inspection."""
    output.write_bytes(render_graph(graph, context))
    return graph


def build_graph(model):
    """Use the simulator's dependency analysis, including graphs with cycles."""
    equations = {equation.name: equation for equation in model.equations}
    calc_dependencies(equations, model.concrete_model)
    graph = nx.DiGraph()
    for variable in model.concrete_model.component_objects(PyomoVar):
        if not variable.name.startswith("_"):
            equation = equations.get(variable.name)
            graph.add_node(
                variable.name,
                has_equation=equation is not None,
                definition_file=getattr(variable, "definition_file", None),
                definition_line=getattr(variable, "definition_line", None),
                equation_file=getattr(equation, "definition_file", None) if equation else None,
                equation_line=getattr(equation, "definition_line", None) if equation else None,
            )
    for name, equation in equations.items():
        for dependencies, kind in (
            (equation.dependencies, "dependency"),
            (equation.prev_time_dependencies, "prev_time_dependency"),
        ):
            for dependency in dependencies:
                if dependency in graph and name in graph:
                    graph.add_edge(dependency, name, type=kind)
    return graph


def configuration_label(config):
    """Describe the actual parameter choices rather than the internal context ID."""
    settings = []
    for key, value in config.items():
        if isinstance(value, dict):
            settings.append(configuration_label(value))
        else:
            settings.append(f"{key.replace('_', ' ')}: {value}")
    return " · ".join(settings)


def configuration_example(config, defaults):
    """Show the overrides needed to reproduce this graph, omitting defaults."""
    assignments = []

    def visit(options, default_options, path=()):
        for key, value in options.items():
            keys = path + (key,)
            default = default_options.get(key)
            if isinstance(value, dict):
                visit(value, default or {}, keys)
            elif value != default:
                lookup = "".join(f"[{part!r}]" for part in keys)
                assignments.append(f"params{lookup} = {value!r}")

    visit(config, defaults)
    code = "\n".join(["params = load_params()", *assignments, "model = MIMOSA(params)"])
    highlighted = highlight(
        code,
        PythonLexer(),
        HtmlFormatter(nowrap=True, hl_lines=list(range(2, len(assignments) + 2))),
    )
    return f'<div class="highlight"><pre><code>{highlighted}</code></pre></div>'


def context_graph(context):
    """Inspect the existing model, temporarily attaching baseline equations."""
    model = context.model
    added_constraints = []
    try:
        for equation in context.baseline_equations:
            added_constraints.append(
                add_constraint(
                    model, equation.to_pyomo_constraint(model), equation.name
                )
            )
        return build_graph(
            SimpleNamespace(
                concrete_model=model,
                equations=context.equations + context.baseline_equations,
            )
        )
    finally:
        for name in added_constraints:
            model.del_component(name)


@lru_cache(maxsize=1)
def get_dependency_graph_assets():
    """Cache SVG layouts and their index across all live reloads in a session."""
    assets = {}
    contexts = {}
    defaults = check_params({})
    for name, settings in variable_docs.DOCUMENTATION_CONFIGS.items():
        graph = context_graph(variable_docs.get_documentation_context(name))
        source = f"{name}.svg"
        assets[f"assets/dependency-graphs/{source}"] = render_graph(graph, name)
        entry = {
            "label": configuration_label(settings),
            "configuration_html": configuration_example(settings, defaults),
            "source": source,
            "variables": sorted(graph),
        }
        subsets = {}
        for subset, spec in GRAPH_SUBSETS.items():
            if spec["context"] != name:
                continue
            sets = load_subset_variables(subset)
            filtered = subset_graph(graph, sets)
            subset_source = f"{name}--{subset}.svg"
            assets[f"assets/dependency-graphs/{subset_source}"] = render_graph(
                filtered, name, sets=sets
            )
            subsets[subset] = {
                "label": f"{entry['label']} - STSI tutorial variables",
                "configuration_html": entry["configuration_html"],
                "legend_html": subset_legend_html(sets),
                "source": subset_source,
                "variables": sorted(filtered),
            }
        if subsets:
            entry["subsets"] = subsets
        contexts[name] = entry
    manifest = {"default_context": "coacch", "contexts": contexts}
    assets["assets/dependency-graphs/index.json"] = json.dumps(manifest)
    return assets
