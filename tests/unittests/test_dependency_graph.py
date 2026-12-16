"""The graph export keeps variable roles and both dependency types."""

from xml.etree import ElementTree
from types import SimpleNamespace

import networkx as nx
import pytest

from docs.scripts.generate_dependency_graph import (
    build_graph, write_graph, configuration_example, context_graph,
    render_graph, subset_graph, subset_legend_html, load_subset_variables,
)
from docs.scripts.variable_docs import format_location
from mimosa.common import ConcreteModel, Set, Var, GlobalEquation, add_constraint


def test_export_keeps_roles_isolated_variables_and_previous_time_edges(tmp_path):
    pytest.importorskip("pygraphviz")
    graph = nx.DiGraph()
    graph.add_node("input", has_equation=False)
    graph.add_node("output", has_equation=True)
    graph.add_node("isolated", has_equation=True)
    graph.add_edge("input", "output", type="dependency")
    graph.add_edge("output", "input", type="prev_time_dependency")
    output = tmp_path / "graph.svg"

    exported = write_graph(graph, output)

    assert set(exported) == {"input", "output", "isolated"}
    assert set(exported.edges) == {("input", "output"), ("output", "input")}
    root = ElementTree.parse(output).getroot()
    namespace = {"svg": "http://www.w3.org/2000/svg"}
    groups = root.findall(".//svg:g", namespace)
    nodes = [group for group in groups if "node" in group.get("class", "").split()]
    edges = [group for group in groups if "edge" in group.get("class", "").split()]
    assert len(nodes) == 3
    assert len(edges) == 2
    types = {
        edge.find("svg:title", namespace).text: edge.get("class").split()
        for edge in edges
    }
    assert "current-time" in types["input->output"]
    assert "previous-time" in types["output->input"]
    for node in nodes:
        name = node.find("svg:title", namespace).text
        assert ("control" if name == "input" else "calculated") in node.get("class").split()
        link = node.find(".//svg:a", namespace)
        assert link.attrib["{http://www.w3.org/1999/xlink}href"] == (
            f"?graph_variable={name}#dependency-graph"
        )


def test_graph_analysis_supports_cycles_and_previous_time_without_running_model():
    m = ConcreteModel()
    m.t = Set(initialize=[0, 1])
    m.a = Var(m.t)
    m.b = Var(m.t)
    m.control = Var(m.t)
    equations = [
        GlobalEquation(m.a, lambda m, t: m.b[t] + (m.a[t - 1] if t else 0)),
        GlobalEquation(m.b, lambda m, t: m.a[t]),
    ]
    for equation in equations:
        add_constraint(m, equation.to_pyomo_constraint(m), equation.name)
    graph = build_graph(SimpleNamespace(concrete_model=m, equations=equations))

    assert set(graph) == {"a", "b", "control"}
    assert graph.nodes["a"]["has_equation"] is True
    assert graph.nodes["control"]["has_equation"] is False
    assert graph.edges["a", "a"]["type"] == "prev_time_dependency"
    assert graph.edges["a", "b"]["type"] == "dependency"
    assert graph.edges["b", "a"]["type"] == "dependency"


def test_build_graph_records_variable_and_equation_sources():
    m = ConcreteModel()
    m.t = Set(initialize=[0, 1])
    m.a = Var(m.t)
    m.control = Var(m.t)
    equation = GlobalEquation(m.a, lambda m, t: m.control[t])
    add_constraint(m, equation.to_pyomo_constraint(m), equation.name)
    graph = build_graph(SimpleNamespace(concrete_model=m, equations=[equation]))

    test_file = "tests/unittests/test_dependency_graph.py"
    node = graph.nodes["a"]
    assert node["definition_file"] == test_file
    assert isinstance(node["definition_line"], int)
    assert node["equation_file"] == test_file
    assert node["equation_line"] == equation.definition_line
    # Control variables have no equation, so no equation location either.
    assert graph.nodes["control"]["equation_file"] is None
    assert graph.nodes["control"]["equation_line"] is None
    assert graph.nodes["control"]["definition_file"] == test_file


def test_location_formats_file_line_and_tolerates_missing_values():
    assert format_location("mimosa/components/emissions.py", 191) == "mimosa/components/emissions.py:191"
    assert format_location("mimosa/components/emissions.py", None) == "mimosa/components/emissions.py"
    assert format_location(None, 191) is None
    assert format_location(None, None) is None


def test_configuration_example_only_sets_overrides_and_is_executable():
    from html import unescape
    import re
    from copy import deepcopy
    from mimosa.common.config.parseconfig import check_params
    from docs.scripts.variable_docs import DOCUMENTATION_CONFIGS

    defaults = check_params({})
    html = configuration_example(DOCUMENTATION_CONFIGS["accreu_sectoral"], defaults)
    code = unescape(re.sub(r"<[^>]+>", "", html)).strip()
    assert code.splitlines() == [
        "params = load_params()",
        "params['model structure']['damage module'] = 'ACCREU'",
        "params['economics']['damages']['accreu']['adaptation'] = 'sectoral'",
        "model = MIMOSA(params)",
    ]
    # Every example must reproduce the corresponding fully parsed configuration.
    for settings in DOCUMENTATION_CONFIGS.values():
        html = configuration_example(settings, defaults)
        code = unescape(re.sub(r"<[^>]+>", "", html))
        namespace = {"load_params": lambda: deepcopy(defaults), "MIMOSA": lambda p: p}
        exec(code, namespace)
        assert namespace["model"] == check_params(settings)


def test_subset_graph_keeps_listed_variables_and_shortcuts_removed_ones():
    graph = nx.DiGraph()
    for node in ["a", "b", "c", "d", "e", "x"]:
        graph.add_node(node, has_equation=True)
    graph.add_edge("a", "b", type="dependency")
    graph.add_edge("b", "c", type="dependency")
    graph.add_edge("c", "d", type="prev_time_dependency")
    graph.add_edge("a", "e", type="dependency")
    graph.add_edge("a", "x", type="dependency")
    graph.add_edge("x", "d", type="dependency")

    sub = subset_graph(graph, {"a": 1, "c": 2, "e": 3, "d": 4})

    assert set(sub) == {"a", "c", "d", "e"}
    # b is removed and no kept-only path a -> c exists, so a -> c is drawn directly.
    assert ("a", "c") in sub.edges
    assert sub.edges["a", "c"]["type"] == "dependency"
    assert ("a", "e") in sub.edges
    assert ("c", "d") in sub.edges
    assert all(data.get("type") for _, _, data in sub.edges(data=True))
    with pytest.raises(ValueError, match="missing from the graph"):
        subset_graph(graph, {"a": 1, "nope": 2})


def test_subset_graph_avoids_self_loops_through_removed_nodes():
    graph = nx.DiGraph([("x", "y"), ("y", "x")])
    graph.add_node("x", has_equation=True)
    graph.add_node("y", has_equation=True)

    sub = subset_graph(graph, {"x": 1})

    assert set(sub) == {"x"}
    assert set(sub.edges) == set()


def test_render_with_card_sets_colours_nodes_by_set():
    pytest.importorskip("pygraphviz")
    graph = nx.DiGraph()
    graph.add_node("a", has_equation=False)
    graph.add_node("b", has_equation=True)
    graph.add_edge("a", "b", type="dependency")

    svg = render_graph(graph, "coacch", sets={"a": 1, "b": 6})

    root = ElementTree.fromstring(svg)
    namespace = {"svg": "http://www.w3.org/2000/svg"}
    classes = {
        node.find("svg:title", namespace).text: node.get("class").split()
        for node in root.findall(".//svg:g", namespace)
        if "node" in node.get("class", "").split()
    }
    assert "set-1" in classes["a"]
    assert "set-6" in classes["b"]
    assert "control" not in classes["a"]


def test_viewer_panel_has_context_subset_and_fullscreen_button():
    from docs.scripts.generate_dependency_graph import render_dependency_graph_viewer

    plain = render_dependency_graph_viewer("coacch")
    assert 'data-variable-context="coacch"' in plain
    assert "data-graph-subset" not in plain
    assert 'data-action="fullscreen"' in plain
    assert 'data-action="focus"' not in plain

    subset = render_dependency_graph_viewer("accreu_sectoral_solver_adapt", "stsi_variable_subset")
    assert 'data-variable-context="accreu_sectoral_solver_adapt"' in subset
    assert 'data-graph-subset="stsi_variable_subset"' in subset


def test_stsi_subset_file_matches_its_documentation_context():
    from docs.scripts import generate_dependency_graph, variable_docs

    spec = generate_dependency_graph.GRAPH_SUBSETS["stsi_variable_subset"]
    sets = load_subset_variables("stsi_variable_subset")
    context = variable_docs.get_documentation_context(spec["context"])
    graph = generate_dependency_graph.context_graph(context)

    sub = subset_graph(graph, sets)

    assert set(sub) == set(sets)
    legend = subset_legend_html(sets)
    assert "Card set 1" in legend and "Card set 6" in legend


def test_failed_graph_analysis_removes_temporary_baseline_constraints(monkeypatch):
    from docs.scripts import generate_dependency_graph

    m = ConcreteModel()
    m.t = Set(initialize=[0, 1])
    m.a = Var(m.t)
    m.b = Var(m.t)
    equation = GlobalEquation(m.a, lambda m, t: m.b[t])
    context = SimpleNamespace(model=m, equations=(), baseline_equations=(equation,))

    def fail_analysis(model):
        assert hasattr(m, "constraint_a")
        raise ValueError("Failed graph analysis")

    monkeypatch.setattr(generate_dependency_graph, "build_graph", fail_analysis)
    with pytest.raises(ValueError, match="Failed graph analysis"):
        context_graph(context)
    assert not hasattr(m, "constraint_a")
