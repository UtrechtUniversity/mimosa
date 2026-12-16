"""Render variable documentation after MkDocs has processed component docstrings."""

import re
from html import escape
from html.parser import HTMLParser
from textwrap import indent
from urllib.parse import quote

from docs.scripts.variable_availability import render_availability_examples
from docs.scripts.variable_docs import (
    format_location,
    get_documentation_context,
    github_source_url,
)
from docs.scripts.variable_references import (
    group_variables,
    resolve_variable_reference,
    variable_reference_url,
)

REFERENCE_MARKER = "{variables::reference}"
VARIABLE_MARKER = re.compile(r"(?<![\w:])(?:varref|var)::[\w.]*(?:::[\w.]*)*")


def _description(variable):
    return escape(variable.description or "Description not provided.")


def _source_bullet(label, path, line):
    """A reference bullet for a source location, linked to GitHub when possible."""
    location = format_location(path, line)
    if location is None:
        return None
    url = github_source_url(path, line)
    if url is None:
        return f"- {label} <code>{escape(location)}</code>"
    return (
        f'- {label} <a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
        f"<code>{escape(location)}</code></a>"
    )


def _details(variable):
    unit = variable.unit if variable.has_declared_units else "not declared"
    dimensions = ", ".join(variable.dimensions) or "scalar"
    details = (
        f"Units: <code>{escape(unit)}</code>; "
        f"dimensions: <code>{escape(dimensions)}</code>."
    )
    if variable.requires_baseline:
        details += " Requires a no-policy baseline."
    return f'<span class="variable-metadata">{details}</span>'


def _export_calculation(variable, available_contexts):
    def link_source(match):
        name = match[1]
        label = f"<code>{escape(name)}</code>"
        if variable.context in available_contexts.get(name, ()):
            return f'<a href="#var__{variable.context}::{name}">{label}</a>'
        return label

    return re.sub(r"`(\w+)`", link_source, escape(variable.export_calculation))


def render_variable_reference(catalogue, context_params=None):
    """Render Markdown admonitions, retaining context-specific anchors."""
    all_contexts = {variable.context for variable in catalogue}
    available_contexts = {}
    derived_names = {
        variable.name for variable in catalogue if variable.export_calculation
    }
    for variable in catalogue:
        available_contexts.setdefault(variable.name, set()).add(variable.context)

    entries = []
    for entry in group_variables(catalogue):
        variable = entry.metadata
        export_attribute = " data-export-derived" if variable.export_calculation else ""
        anchors = "".join(
            f'<span id="{escape(anchor, quote=True)}" class="variable_anchor"{export_attribute}></span>'
            for anchor in entry.anchors
        )
        unit = variable.unit if variable.has_declared_units else "not declared"
        dimensions = ", ".join(variable.dimensions) or "scalar"
        content = [
            anchors,
            "",
            f"<p>{_description(variable)}</p>",
            "",
            f"- Units: <code>{escape(unit)}</code>",
            f"- Dimensions: <code>{escape(dimensions)}</code>",
        ]
        defined_in = _source_bullet("Defined in", variable.definition_file, variable.definition_line)
        if defined_in:
            content.append(defined_in)
        equation_in = _source_bullet(
            "Equation defined in", variable.equation_file, variable.equation_line
        )
        if equation_in:
            content.append(equation_in)
        if variable.requires_baseline:
            content.append("- Requires a no-policy baseline.")
        # A name can be derived in one configuration and declared in another.
        contexts = (
            set(entry.contexts)
            if variable.name in derived_names
            else available_contexts[variable.name]
        )
        if variable.export_calculation:
            calculation = _export_calculation(variable, available_contexts)
            content.extend(["", f"Calculated when results are exported. {calculation}"])
        if contexts != all_contexts:
            if context_params is None:
                context_params = {
                    name: get_documentation_context(name).params for name in sorted(all_contexts)
                }
            examples = render_availability_examples(contexts, context_params)
            content.append("\nAvailable when:\n")
            content.append(examples)
        title = f'!!! variable "{escape(variable.name)}"\n\n'
        entries.append(title + indent("\n".join(content), "    "))
    return "\n\n".join(entries) + "\n"


def expand_variable_reference(markdown, catalogue):
    """Expand a standalone reference marker, leaving Markdown code examples alone."""
    lines = []
    fence = None
    for line in markdown.splitlines(keepends=True):
        match = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if match:
            marker, suffix = match.groups()
            if fence is None:
                fence = marker
            elif (
                marker[0] == fence[0]
                and len(marker) >= len(fence)
                and not suffix.strip()
            ):
                fence = None
        if fence is None and line.rstrip("\r\n") == REFERENCE_MARKER:
            lines.append(render_variable_reference(catalogue) + "\n")
        else:
            lines.append(line)
    return "".join(lines)


class _VariableHTMLRenderer(HTMLParser):
    """Replace markers only in text, preserving code, links and HTML attributes."""

    def __init__(self, catalogue, page_context, page_path, page_url, reference_url):
        super().__init__(convert_charrefs=False)
        self.catalogue = catalogue
        self.page_context = page_context
        self.page_path = page_path
        self.page_url = page_url
        self.reference_url = reference_url
        self.output = []
        self.ignored = []

    def handle_starttag(self, tag, attrs):
        self.output.append(self.get_starttag_text())
        if tag in ("code", "pre", "a", "script", "style"):
            self.ignored.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.output.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.output.append(f"</{tag}>")
        if self.ignored and self.ignored[-1] == tag:
            self.ignored.pop()

    def handle_data(self, data):
        self.output.append(
            data if self.ignored else VARIABLE_MARKER.sub(self._replace, data)
        )

    def _replace(self, match):
        # A sentence-ending period is punctuation, not part of a variable name.
        marker = match.group().rstrip(".")
        punctuation = match.group()[len(marker) :]
        variable = resolve_variable_reference(
            marker, self.page_context, self.page_path, self.catalogue
        )
        target = variable.name
        if len(marker.split("::")) == 3:
            target = f"{variable.context}::{target}"
        url = f"#var__{quote(target, safe=':_.')}"
        if variable.export_calculation:
            url = variable_reference_url(variable, self.page_url, self.reference_url)
        link = f'<a href="{escape(url, quote=True)}"><code>{escape(variable.name)}</code></a>'
        if marker.startswith("varref::"):
            return link + punctuation
        return (
            f'<span class="variable-description">{link}: '
            f"{_description(variable)} {_details(variable)}</span>{punctuation}"
        )

    def handle_entityref(self, name):
        self.output.append(f"&{name};")

    def handle_charref(self, name):
        self.output.append(f"&#{name};")

    def handle_comment(self, data):
        self.output.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.output.append(f"<!{decl}>")

    def handle_pi(self, data):
        self.output.append(f"<?{data}>")


def render_variable_markers(
    html, catalogue, page_context, page_path, page_url, reference_url
):
    """Process both page prose and mkdocstrings output with the same renderer."""
    renderer = _VariableHTMLRenderer(
        catalogue, page_context, page_path, page_url, reference_url
    )
    renderer.feed(html)
    renderer.close()
    return "".join(renderer.output)
