#!/usr/bin/env python3
"""Generate the MXG configuration and projection Selagraph model package.

The source of truth is the set of LML model files the NextGraph LML schema
generator emits under `generated/schema/lml/config/*.lml` and
`generated/schema/lml/projection/*.lml` (one model per file, generated from
the `NextGraph::Config::*` and `NextGraph::Projection::*` lutaml-model
declarations). This tool reads those LML files and writes the deterministic
Selagraph `.selm` package:

    registry/mxg/1.0.0/model.selm

Namespaced LML classes are spelled with a dotted Selagraph class path:
`Config::File` becomes `Config.File` (type value `mxg.config.file`) and
`Projection::Definition` becomes `Projection.Definition` (type value
`mxg.projection.definition`). Attributes keep their LML names, types,
cardinalities, defaults and patterns, and every `mapping key_value` entry is
emitted as a key mapping.

Run from the repository root:

    python3 tools/generate_mxg_model.py --source \\
        ~/src/mn/next-graph/generated/schema/lml

Use `--check` to verify that the checked-in model is up to date without
writing it. The generator uses only the Python standard library and produces
byte-identical output for the same LML inputs.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "registry" / "mxg" / "1.0.0" / "model.selm"
DEFAULT_SOURCE = Path(
    os.environ.get(
        "MXG_LML_DIR",
        Path.home() / "src" / "mn" / "next-graph" / "generated" / "schema" / "lml",
    )
)
MODULE = "mxg"
NAMESPACE_URI = "https://www.selagraph.org/ns/mxg#"

IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
CLASS_LINE = re.compile(r"^class\s+([A-Za-z0-9_:.]+)\s*\{$")
COLLECTION_SUFFIX = re.compile(r"^(.*?)\s*\[\s*([^\]]+)\s*\]\s*$")
ATTRIBUTE_COLON = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*\s*:")


@dataclass
class Attribute:
    name: str
    type_name: str = ""
    cardinality: str | None = None
    default: str | None = None
    pattern: str | None = None


@dataclass
class ClassModel:
    name: str
    source: str
    attributes: list[Attribute] = field(default_factory=list)
    mappings: list[tuple[str, str]] = field(default_factory=list)


def _class_path(name: str) -> str:
    """`Config::File` -> `Config.File`; already dotted names stay as written."""
    return ".".join(name.split("::")) if "::" in name else name


def _selm_type(type_name: str) -> str:
    return _class_path(type_name.strip())


def _unquote(identifier: str) -> str:
    identifier = identifier.strip()
    if len(identifier) >= 2 and identifier[0] == identifier[-1] and identifier[0] in "\"'":
        return identifier[1:-1]
    return identifier


def _attribute_name(name: str) -> str:
    name = _unquote(name)
    return name if IDENTIFIER.match(name) else f'"{name}"'


def _parse_type_text(text: str) -> tuple[str, str | None]:
    """Split a leading type name from an optional `[cardinality]` suffix."""
    text = text.strip().rstrip("{").strip()
    match = COLLECTION_SUFFIX.match(text)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return text, None


def _parse_attribute(header: str, body: list[str] | None) -> Attribute:
    """Parse one LML attribute declaration (comma, colon or block form)."""
    rest = header.strip()
    rest = re.sub(r"^attribute\s+", "", rest).strip()
    rest = rest.rstrip("{").strip()
    type_name = ""
    cardinality: str | None = None
    name: str

    colon = re.match(r"^([A-Za-z0-9_\"'-]+)\s*:\s*(.+)$", rest)
    comma = re.match(r"^([A-Za-z0-9_\"'-]+)\s*,\s*(.+)$", rest)
    if colon:
        name = colon.group(1)
        type_name, cardinality = _parse_type_text(colon.group(2))
    elif comma:
        name = comma.group(1)
        type_name, cardinality = _parse_type_text(comma.group(2))
    else:
        name = rest.split()[0] if rest.split() else ""

    default = None
    pattern = None
    for raw in body or []:
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        if line.startswith("definition "):
            continue
        if line.startswith("type "):
            type_name = line[len("type "):].strip()
            continue
        if line.startswith("cardinality "):
            cardinality = line[len("cardinality "):].strip()
            continue
        if line.startswith("default"):
            _, _, value = line.partition("=")
            if value.strip():
                default = value.strip()
            else:
                pieces = line.split(None, 1)
                if len(pieces) == 2:
                    default = pieces[1].strip()
            continue
        if line.startswith("pattern "):
            pattern = line[len("pattern "):].strip()
            continue
    return Attribute(
        name=_unquote(name),
        type_name=_selm_type(type_name),
        cardinality=cardinality,
        default=default,
        pattern=pattern,
    )


def _collect_block(lines: list[str], start: int) -> tuple[list[str], int]:
    """Collect the lines of a `{ ... }` block starting at `start`.

    Returns the inner lines (excluding the header line and closing brace) and
    the index of the line after the closing brace.
    """
    depth = 0
    body: list[str] = []
    index = start
    header = lines[start]
    depth += header.count("{") - header.count("}")
    index += 1
    while index < len(lines) and depth > 0:
        line = lines[index]
        depth += line.count("{") - line.count("}")
        if depth == 0:
            return body, index + 1
        body.append(line)
        index += 1
    if depth != 0:
        raise ValueError(f"unterminated block starting at line {start + 1}")
    return body, index


def _parse_class(name: str, source: str, body: list[str]) -> ClassModel:
    model = ClassModel(name=_class_path(name), source=source)
    index = 0
    while index < len(body):
        line = body[index].strip()
        if not line or line.startswith("//") or line.startswith("definition "):
            index += 1
            continue
        if line.startswith("attribute ") or ATTRIBUTE_COLON.match(line):
            opens = line.count("{") - line.count("}")
            if "{" in line and opens > 0:
                inner, index = _collect_block(body, index)
                model.attributes.append(_parse_attribute(line, inner))
            else:
                model.attributes.append(_parse_attribute(line, None))
                index += 1
            continue
        if line.startswith("mapping "):
            if "{" in line:
                inner, index = _collect_block(body, index)
                for raw in inner:
                    entry = raw.strip()
                    if not entry.startswith("map "):
                        continue
                    rest = entry[len("map "):].strip()
                    match = re.match(r'^("[^"]*"|\'[^\']*\'|[A-Za-z0-9_.:-]+)\s+([A-Za-z0-9_.:-]+)$', rest)
                    if not match:
                        raise ValueError(f"cannot parse mapping entry in {source}: {entry!r}")
                    wire = _unquote(match.group(1))
                    slot = match.group(2)
                    model.mappings.append((wire, slot))
            else:
                index += 1
            continue
        index += 1
    if not model.attributes:
        raise ValueError(f"class {name} in {source} declares no attributes")
    return model


def parse_lml_file(path: Path, relative_source: str) -> list[ClassModel]:
    lines = path.read_text(encoding="utf-8").splitlines()
    classes: list[ClassModel] = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        match = CLASS_LINE.match(line)
        if match:
            body, index = _collect_block(lines, index)
            classes.append(_parse_class(match.group(1), relative_source, body))
            continue
        index += 1
    return classes


def discover_sources(source: Path) -> list[tuple[Path, str]]:
    """Find the config and projection LML files, deterministically ordered."""
    source = source.expanduser()
    if not source.is_dir():
        repo_candidate = source / "generated" / "schema" / "lml"
        if repo_candidate.is_dir():
            source = repo_candidate
        else:
            raise FileNotFoundError(f"the MXG LML source directory does not exist: {source}")
    directories = [
        (source / "config", "config"),
        (source / "projection", "projection"),
    ]
    found: list[tuple[Path, str]] = []
    for directory, label in directories:
        if not directory.is_dir():
            raise FileNotFoundError(f"the MXG LML directory has no {label}/ directory: {directory}")
        for path in sorted(directory.glob("*.lml")):
            found.append((path, f"generated/schema/lml/{label}/{path.name}"))
    if not found:
        raise FileNotFoundError(f"no LML model files found under {source}")
    return found


def _render_attribute(attribute: Attribute, indent: str = "    ") -> list[str]:
    name = _attribute_name(attribute.name)
    modifiers: list[str] = []
    if attribute.cardinality:
        modifiers.append(f"      cardinality {attribute.cardinality}")
    if attribute.default is not None:
        modifiers.append(f"      default = {attribute.default}")
    if attribute.pattern is not None:
        modifiers.append(f"      pattern {attribute.pattern}")
    if not modifiers:
        return [f"{indent}attribute {name}, {attribute.type_name}"]
    lines = [f"{indent}attribute {name} {{", f"{indent}  type {attribute.type_name}"]
    for modifier in modifiers:
        lines.append(f"{indent}  {modifier.strip()}")
    lines.append(f"{indent}}}")
    return lines


def render_model(source: Path) -> str:
    files = discover_sources(source)
    classes: list[ClassModel] = []
    source_names: list[str] = []
    for path, relative in files:
        source_names.append(relative)
        classes.extend(parse_lml_file(path, relative))
    if not classes:
        raise ValueError("the LML sources declare no classes")
    # The configuration root comes first; the remaining classes keep their
    # deterministic source order (config/*.lml, then projection/*.lml).
    classes.sort(key=lambda model: (0 if model.name == "Config.File" else 1, model.source))
    seen: set[str] = set()
    for model in classes:
        if model.name in seen:
            raise ValueError(f"duplicate class {model.name}")
        seen.add(model.name)

    lines = [
        'lml "1.0"',
        "",
        "// The MXG configuration and projection model.",
        "// Generated deterministically from the NextGraph::Config::* and",
        "// NextGraph::Projection::* LML models by tools/generate_mxg_model.py;",
        "// do not edit by hand. Source LML files:",
    ]
    for relative in source_names:
        lines.append(f"//   {relative}")
    lines.append(
        "// Classes: "
        + ", ".join(f"NextGraph::{model.name.replace('.', '::')}" for model in classes)
    )
    lines.extend(
        [
            "",
            f"namespace {MODULE} {{",
            f"  prefix {MODULE}",
            f'  uri "{NAMESPACE_URI}"',
            "}",
            "",
            "models Mxg {",
        ]
    )
    for class_index, model in enumerate(classes):
        if class_index:
            lines.append("")
        lines.append(f"  class {model.name} {{")
        for attribute in model.attributes:
            lines.extend(_render_attribute(attribute))
        if model.mappings:
            lines.append("")
            lines.append("    mapping key_value {")
            for wire, slot in model.mappings:
                wire_name = wire if IDENTIFIER.match(wire) else f'"{wire}"'
                lines.append(f"      map {wire_name} to: {slot}")
            lines.append("    }")
        lines.append("  }")
    lines.extend(
        [
            "}",
            "",
            f"profile {MODULE} {{",
            "  class Config.File {",
            "    role: block",
            "  }",
            "",
            '  projection json { target: "json" }',
            '  projection yaml { target: "yaml" }',
            '  projection jsonld { target: "jsonld" }',
            '  projection xml { target: "xml" }',
            "}",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help="the generated/schema/lml directory of next-graph (or MXG_LML_DIR)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="the model file to write",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the checked-in output matches the generated bytes",
    )
    args = parser.parse_args(argv)
    try:
        generated = render_model(args.source)
    except (OSError, ValueError) as error:
        print(f"generate_mxg_model: {error}", file=sys.stderr)
        return 1
    if args.check:
        if not args.output.is_file():
            print(f"FAIL {args.output}: missing", file=sys.stderr)
            return 1
        if args.output.read_text(encoding="utf-8") != generated:
            print(
                f"FAIL {args.output}: model differs from the generator output",
                file=sys.stderr,
            )
            return 1
        print(f"{args.output}: up to date")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(generated, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
