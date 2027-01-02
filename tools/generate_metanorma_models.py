#!/usr/bin/env python3
"""Generate the Metanorma document-profile registry models.

The canonical `metanorma` document profile and its per-flavour modules
(`metanorma-iso`, `metanorma-iho`, `metanorma-bipm`, `metanorma-pdfa`,
`metanorma-generic`) share one document vocabulary: the document root, its
sections (including the boilerplate section subclasses), blocks, inline
roles, metadata and bibdata, the enums, the localized title regions and the
document-profile class title bindings. Each module publishes the vocabulary
under its own namespace and module name, with regions qualified by that
module name.

Run from the repository root:

    python3 tools/generate_metanorma_models.py

The output is deterministic: the same vocabulary always writes the same
model bytes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODULES = [
    {
        "module": "metanorma",
        "namespace": "metanorma",
        "prefix": "metanorma",
        "model": "Metanorma",
        "flavor": "canonical",
    },
    {
        "module": "metanorma-iso",
        "namespace": "metanorma_iso",
        "prefix": "metanorma_iso",
        "model": "MetanormaIso",
        "flavor": "iso",
    },
    {
        "module": "metanorma-iho",
        "namespace": "metanorma_iho",
        "prefix": "metanorma_iho",
        "model": "MetanormaIho",
        "flavor": "iho",
    },
    {
        "module": "metanorma-bipm",
        "namespace": "metanorma_bipm",
        "prefix": "metanorma_bipm",
        "model": "MetanormaBipm",
        "flavor": "bipm",
    },
    {
        "module": "metanorma-pdfa",
        "namespace": "metanorma_pdfa",
        "prefix": "metanorma_pdfa",
        "model": "MetanormaPdfa",
        "flavor": "pdfa",
    },
    {
        "module": "metanorma-generic",
        "namespace": "metanorma_generic",
        "prefix": "metanorma_generic",
        "model": "MetanormaGeneric",
        "flavor": "generic",
    },
]

# Localized boilerplate titles: the title regions the document-profile
# classes bind their title slot to (Extension 1, *Region*).
BOILERPLATE_TITLES = [
    ("foreword", {"en": "Foreword", "fr": "Avant-propos"}),
    ("introduction", {"en": "Introduction", "fr": "Introduction"}),
    ("scope", {"en": "Scope", "fr": "Domaine d'application"}),
    ("normref", {"en": "Normative references", "fr": "Références normatives"}),
    ("normref.title", {"en": "Normative references", "fr": "Références normatives"}),
    ("terms", {"en": "Terms and definitions", "fr": "Termes et définitions"}),
    ("terms.title", {"en": "Terms and definitions", "fr": "Termes et définitions"}),
    ("annex", {"en": "Annex", "fr": "Annexe"}),
    ("bibliography", {"en": "Bibliography", "fr": "Bibliographie"}),
    ("bibliography.title", {"en": "Bibliography", "fr": "Bibliographie"}),
]


def _attribute_line(name: str, type_name: str, cardinality: str | None = None) -> str:
    if name.replace("_", "").isalnum() and not name[0].isdigit():
        rendered = name
    else:
        rendered = f'"{name}"'
    if cardinality is None:
        return f"    attribute {rendered}, {type_name}"
    return (
        f"    attribute {rendered} {{\n"
        f"      type {type_name}\n"
        f"      cardinality {cardinality}\n"
        f"    }}"
    )


def _class_block(name: str, parent: str | None, attributes, mappings=()) -> list[str]:
    header = f"  class {name}"
    if parent:
        header += f" < {parent}"
    lines = [header + " {"]
    lines.extend(_attribute_line(*attribute) for attribute in attributes)
    if mappings:
        lines.append("")
        lines.append("    mapping key_value {")
        for wire, slot in mappings:
            lines.append(f"      map {wire} to: {slot}")
        lines.append("    }")
    lines.append("  }")
    return lines


def _enum_block(name: str, values) -> list[str]:
    lines = [f"  enum {name} {{"]
    for value in values:
        if value.replace("-", "").replace("_", "").isalnum() and not value[0].isdigit():
            lines.append(f"    value {value}")
        else:
            lines.append(f'    value "{value}"')
    lines.append("  }")
    return lines


def _classes() -> list[str]:
    blocks: list[list[str]] = []

    blocks.append(
        _class_block(
            "Document",
            None,
            [
                ("id", "String", None),
                ("identifier", "String", None),
                ("title", "String", "1"),
                ("doctype", "DocumentType", None),
                ("flavor", "String", None),
                ("status", "DocumentStatus", None),
                ("language", "String", None),
                ("script", "String", None),
                ("locale", "String", None),
                ("revdate", "String", None),
                ("edition", "String", None),
                ("publisher", "String", None),
                ("copyright-year", "Number", None),
                ("copyright-holder", "String", None),
                ("metadata", "Metadata", None),
                ("bibdata", "Bibdata", None),
                ("section", "Section", "0..n"),
                ("block", "Block", "0..n"),
            ],
            [
                ("documentTitle", "title"),
                ("documentIdentifier", "identifier"),
                ("docidentifier", "identifier"),
                ("id", "id"),
                ("revdate", "revdate"),
                ("language", "language"),
                ("script", "script"),
                ("edition", "edition"),
            ],
        )
    )

    blocks.append(
        _class_block(
            "Section",
            None,
            [
                ("id", "String", None),
                ("title", "String", None),
                ("number", "String", None),
                ("obligation", "Obligation", None),
                ("status", "String", None),
                ("language", "String", None),
                ("script", "String", None),
                ("locale", "String", None),
                ("unnumbered", "Boolean", None),
                ("discrete", "Boolean", None),
                ("statement", "String", None),
                ("section", "Section", "0..n"),
                ("block", "Block", "0..n"),
            ],
            [
                ("title", "title"),
                ("sectionTitle", "title"),
                ("sectionNumber", "number"),
                ("id", "id"),
            ],
        )
    )

    blocks.append(
        _class_block(
            "Foreword",
            "Section",
            [
                ("unnumbered", "Boolean", None),
                ("statement", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Introduction",
            "Section",
            [
                ("unnumbered", "Boolean", None),
                ("statement", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Scope",
            "Section",
            [
                ("statement", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Normref",
            "Section",
            [
                ("references", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Terms",
            "Section",
            [
                ("statement", "String", None),
                ("term", "Term", "0..n"),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Clause",
            "Section",
            [
                ("statement", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Annex",
            "Section",
            [
                ("letter", "String", None),
                ("normative", "Boolean", None),
                ("statement", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Bibliography",
            "Section",
            [
                ("references", "String", None),
                ("entry", "BibliographyEntry", "0..n"),
            ],
        )
    )

    blocks.append(
        _class_block(
            "Block",
            None,
            [
                ("id", "String", None),
                ("title", "String", None),
                ("role", "String", None),
                ("kind", "BlockKind", None),
                ("content", "String", None),
                ("language", "String", None),
                ("format", "String", None),
                ("source", "String", None),
                ("alt", "String", None),
                ("caption", "String", None),
                ("header-rows", "Number", None),
                ("normative", "Boolean", None),
            ],
            [
                ("id", "id"),
                ("title", "title"),
                ("kind", "kind"),
                ("content", "content"),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Paragraph",
            "Block",
            [
                ("text", "String", None),
                ("align", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "List",
            "Block",
            [
                ("ordered", "Boolean", None),
                ("items", "String", "0..n"),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Table",
            "Block",
            [
                ("header-rows", "Number", None),
                ("columns", "Number", None),
                ("rows", "String", "0..n"),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Figure",
            "Block",
            [
                ("path", "String", None),
                ("alt", "String", None),
                ("caption", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Admonition",
            "Block",
            [
                ("kind", "AdmonitionKind", None),
                ("body", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Example",
            "Block",
            [
                ("body", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Formula",
            "Block",
            [
                ("formula", "String", None),
                ("format", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "SourceCode",
            "Block",
            [
                ("language", "String", None),
                ("code", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Quote",
            "Block",
            [
                ("attribution", "String", None),
                ("body", "String", None),
            ],
        )
    )
    blocks.append(
        _class_block(
            "BibliographyEntry",
            "Block",
            [
                ("reference", "String", None),
                ("normative", "Boolean", None),
                ("docnumber", "String", None),
                ("edition", "String", None),
            ],
        )
    )

    blocks.append(
        _class_block(
            "Inline",
            None,
            [
                ("id", "String", None),
                ("role", "InlineRole", None),
                ("content", "String", None),
                ("target", "String", None),
                ("title", "String", None),
                ("reference", "String", None),
                ("style", "String", None),
            ],
            [
                ("id", "id"),
                ("role", "role"),
                ("content", "content"),
            ],
        )
    )

    blocks.append(
        _class_block(
            "Metadata",
            None,
            [
                ("id", "String", None),
                ("title", "String", None),
                ("language", "String", None),
                ("script", "String", None),
                ("locale", "String", None),
                ("revdate", "String", None),
                ("edition", "String", None),
                ("doctype", "DocumentType", None),
                ("status", "DocumentStatus", None),
                ("stage", "String", None),
                ("substage", "String", None),
                ("publisher", "String", None),
                ("organization", "String", None),
                ("author", "String", None),
                ("identifier", "String", None),
                ("copyright-year", "Number", None),
                ("copyright-holder", "String", None),
                ("source", "String", None),
                ("bibdata", "Bibdata", None),
            ],
            [
                ("title", "title"),
                ("language", "language"),
                ("revdate", "revdate"),
                ("edition", "edition"),
                ("status", "status"),
                ("stage", "stage"),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Bibdata",
            None,
            [
                ("id", "String", None),
                ("title", "String", None),
                ("docnumber", "String", None),
                ("partnumber", "String", None),
                ("edition", "String", None),
                ("stage", "String", None),
                ("substage", "String", None),
                ("doctype", "DocumentType", None),
                ("status", "DocumentStatus", None),
                ("language", "String", None),
                ("script", "String", None),
                ("revdate", "String", None),
                ("copyright-year", "Number", None),
                ("copyright-holder", "String", None),
                ("publisher", "String", None),
                ("contributor", "String", None),
                ("identifier", "String", None),
                ("tc", "String", None),
                ("sc", "String", None),
                ("working-group", "String", None),
                ("url", "String", None),
                ("isbn", "String", None),
                ("issn", "String", None),
                ("iso-reference", "String", None),
                ("series", "String", None),
                ("note", "String", None),
            ],
            [
                ("documentNumber", "docnumber"),
                ("documentTitle", "title"),
                ("documentIdentifier", "identifier"),
                ("revdate", "revdate"),
                ("stage", "stage"),
                ("substage", "substage"),
                ("language", "language"),
                ("script", "script"),
                ("edition", "edition"),
                ("partnumber", "partnumber"),
            ],
        )
    )
    blocks.append(
        _class_block(
            "Term",
            None,
            [
                ("id", "String", None),
                ("term", "String", None),
                ("definition", "String", None),
                ("source", "String", None),
                ("designation", "String", None),
                ("normative-status", "NormativeStatus", None),
                ("notes", "String", None),
                ("examples", "String", None),
                ("domain", "String", None),
                ("subject", "String", None),
                ("language", "String", None),
                ("script", "String", None),
                ("locale", "String", None),
            ],
            [
                ("term", "term"),
                ("definitionText", "definition"),
                ("sourceId", "source"),
                ("designationText", "designation"),
            ],
        )
    )

    blocks.append(
        _enum_block(
            "DocumentType",
            [
                "international-standard",
                "technical-specification",
                "technical-report",
                "publicly-available-specification",
                "international-workshop-agreement",
                "guide",
                "amendment",
                "corrigendum",
                "other",
            ],
        )
    )
    blocks.append(
        _enum_block(
            "DocumentStatus",
            [
                "working-draft",
                "committee-draft",
                "enquiry-draft",
                "approval",
                "published",
                "withdrawn",
            ],
        )
    )
    blocks.append(
        _enum_block(
            "Flavor",
            ["iso", "iho", "bipm", "pdfa", "generic"],
        )
    )
    blocks.append(
        _enum_block(
            "BlockKind",
            [
                "paragraph",
                "list",
                "table",
                "figure",
                "admonition",
                "example",
                "formula",
                "sourcecode",
                "quote",
                "bibliography-entry",
                "image",
                "note",
            ],
        )
    )
    blocks.append(
        _enum_block(
            "InlineRole",
            [
                "emphasis",
                "strong",
                "mark",
                "underline",
                "sub",
                "sup",
                "code",
                "literal",
                "link",
                "xref",
                "citation",
                "footnote",
                "concept-mention",
                "index-term",
                "span",
                "image",
            ],
        )
    )
    blocks.append(
        _enum_block(
            "AdmonitionKind",
            ["note", "tip", "important", "warning", "caution", "example"],
        )
    )
    blocks.append(_enum_block("Obligation", ["normative", "informative"]))
    blocks.append(
        _enum_block(
            "NormativeStatus",
            ["preferred", "admitted", "deprecated"],
        )
    )
    blocks.append(
        _enum_block(
            "SectionKind",
            [
                "document",
                "foreword",
                "introduction",
                "scope",
                "normref",
                "terms",
                "clause",
                "annex",
                "bibliography",
                "definitions",
            ],
        )
    )

    lines: list[str] = []
    for index, block in enumerate(blocks):
        if index:
            lines.append("")
        lines.extend(block)
    return lines


def _regions(module: str) -> list[str]:
    lines: list[str] = []
    for name, titles in BOILERPLATE_TITLES:
        if lines:
            lines.append("")
        lines.append(f"region {module}.{name} {{")
        lines.append("  title: {")
        for locale, title in titles.items():
            lines.append(f'    {locale}: "{title}"')
        lines.append("  }")
        lines.append("}")
    return lines


def _profile(module: str) -> list[str]:
    lines = [f"profile {module} {{"]
    lines.extend(
        [
            "  class Foreword {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [block, paragraph, list, table, figure, admonition, example, formula, quote, sourcecode]",
            f"      title: region({module}.foreword)",
            "    }",
            "  }",
            "",
            "  class Introduction {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [block, paragraph, list, table, figure, admonition, example, formula, quote, sourcecode]",
            f"      title: region({module}.introduction)",
            "    }",
            "  }",
            "",
            "  class Scope {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [block, paragraph, list, table, figure, admonition, example, formula, quote, sourcecode]",
            f"      title: region({module}.scope)",
            "    }",
            "  }",
            "",
            "  class Normref {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [bibliography-entry, block, paragraph]",
            f"      title: region({module}.normref)",
            "    }",
            "  }",
            "",
            "  class Terms {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [term, block, paragraph, table, figure]",
            f"      title: region({module}.terms)",
            "    }",
            "  }",
            "",
            "  class Clause {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [block, section, paragraph, list, table, figure, admonition, example, formula, quote, sourcecode]",
            "    }",
            "  }",
            "",
            "  class Annex {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [block, section, paragraph, list, table, figure, admonition, example, formula, quote, sourcecode]",
            f"      title: region({module}.annex)",
            "    }",
            "  }",
            "",
            "  class Bibliography {",
            "    role: section",
            "    content: {",
            "      requires: [title]",
            "      allows: [bibliography-entry, block, paragraph]",
            f"      title: region({module}.bibliography)",
            "    }",
            "  }",
            "",
            "  class Paragraph {",
            "    role: block",
            "  }",
            "",
            "  class List {",
            "    role: list",
            "  }",
            "",
            "  class Table {",
            "    role: table",
            "  }",
            "",
            "  class Figure {",
            "    role: block",
            "  }",
            "",
            "  class Admonition {",
            "    role: block",
            "  }",
            "",
            "  class Inline {",
            "    role: inline",
            "  }",
            "",
            '  projection html { target: "html" }',
            '  projection pdf { target: "pdf" }',
            '  projection xml { target: "xml" }',
            '  projection json { target: "json" }',
            '  projection jsonld { target: "jsonld" }',
            '  projection docx { target: "docx" }',
            "}",
        ]
    )
    return lines


def render_model(spec: dict) -> str:
    module = spec["module"]
    namespace_name = spec["namespace"]
    prefix = spec["prefix"]
    model = spec["model"]
    lines = [
        'lml "1.0"',
        "",
        f"// The {module} Metanorma document-profile model.",
        "// Generated by tools/generate_metanorma_models.py; do not edit by hand.",
        "",
        f"namespace {namespace_name} {{",
        f"  prefix {prefix}",
        f'  uri "https://www.selagraph.org/ns/{module}#"',
        "}",
        "",
        f"models {model} {{",
    ]
    lines.extend(_classes())
    lines.append("}")
    lines.append("")
    lines.extend(_regions(module))
    lines.append("")
    lines.extend(_profile(module))
    return "\n".join(lines) + "\n"


def output_path(module: str) -> Path:
    return ROOT / "registry" / module / "1.0.0" / "model.selm"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the checked-in model files match the generated bytes",
    )
    args = parser.parse_args(argv)
    problems: list[str] = []
    for spec in MODULES:
        path = output_path(spec["module"])
        generated = render_model(spec)
        if args.check:
            if not path.is_file():
                problems.append(f"{path.relative_to(ROOT)}: missing")
            elif path.read_text() != generated:
                problems.append(
                    f"{path.relative_to(ROOT)}: model differs from the generator output"
                )
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(generated)
        print(f"wrote {path.relative_to(ROOT)}")
    for problem in problems:
        print("FAIL", problem, file=sys.stderr)
    if problems:
        return 1
    if args.check:
        print(f"{len(MODULES)} Metanorma document-profile models are up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
