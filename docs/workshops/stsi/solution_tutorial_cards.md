---
variable_context: accreu_sectoral_solver_adapt
graph_subset: stsi_variable_subset
---

# Solution tutorial cards

The dependency graph below shows the variables used in the STSI tutorial and their dependencies in the ACCREU damage module with sectoral adaptation determined by the solver (the `accreu_sectoral_solver_adapt` configuration), which is the configuration used in the STSI solutions. It is the same interactive graph as on the [variable reference](../../variables.md), shown directly on this page instead of in a dialog, but restricted to the tutorial variables listed in [`list_variables_stsi.py`](list_variables_stsi.py). The node colours match the card sets given to the students. Dependencies that run through a variable not shown are drawn directly: if the full graph has a -> b -> c and only a and c are shown, the graph shows a -> c. Use the controls above the graph to select a variable, zoom in/out, fit the graph to the viewport, or focus on a selected variable. Click a variable to highlight what it depends on and what uses it; hover a variable to see its documentation card.

{dependency_graph::viewer}
