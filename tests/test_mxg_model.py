#!/usr/bin/env python3
"""Tests for the MXG configuration and projection model package.

The tests cover the checked-in `registry/mxg/1.0.0/model.selm` model, its
deterministic generator (`tools/generate_mxg_model.py`) and the `mxg`
fixture document.

Run with `python3 -m unittest discover -s tests -p "test_*.py"` from the
repository root.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_registry  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry"
FIXTURES = ROOT / "tests" / "fixtures"
MODEL_PATH = REGISTRY / "mxg" / "1.0.0" / "model.selm"
GENERATOR_PATH = ROOT / "tools" / "generate_mxg_model.py"

EXPECTED_CLASSES = {
    "Config.File",
    "Config.Component",
    "Config.DataSource",
    "Config.Expansion",
    "Config.Layout",
    "Config.Model",
    "Config.Output",
    "Config.Process",
    "Config.Profile",
    "Config.Redirect",
    "Config.Site",
    "Config.View",
    "Projection.Compose",
    "Projection.Definition",
    "Projection.Emit",
    "Projection.Fidelity",
    "Projection.Parameter",
    "Projection.Predicate",
    "Projection.ProfileBinding",
    "Projection.Query",
    "Projection.TransformDeclaration",
}

EXPECTED_ATTRIBUTES = {
    "Config.File": {
        "schema_version",
        "id",
        "strict",
        "includes",
        "source_root",
        "data_sources",
        "components",
        "expansions",
        "models",
        "processes",
        "outputs",
        "views",
        "layouts",
        "profiles",
        "site",
        "variants",
        "parameters",
        "transforms",
        "projections",
    },
    "Config.DataSource": {
        "id",
        "file",
        "root",
        "kind",
        "attach_to",
        "config_attributes",
        "aliases",
    },
    "Config.Component": {"id", "inputs", "outputs", "models", "processes"},
    "Config.Expansion": {"id", "component", "members", "bind"},
    "Config.Model": {"id", "kind", "config_attributes", "aliases", "children"},
    "Config.Process": {
        "id",
        "processor",
        "processor_method",
        "input",
        "args",
        "output",
    },
    "Config.Output": {"id", "processor", "processor_method", "input", "args"},
    "Config.View": {"name", "description", "query"},
    "Config.Layout": {"name", "strategy", "group_by", "path_template"},
    "Config.Profile": {"name", "kind", "version", "source", "options"},
    "Config.Site": {
        "base_url",
        "base_path",
        "start_route",
        "routing_policy",
        "redirects",
        "nav_override",
        "search",
        "feeds",
        "metadata",
        "edit_url",
    },
    "Config.Redirect": {"from", "to", "status"},
    "Projection.Definition": {
        "schema_version",
        "name",
        "description",
        "parameters",
        "select",
        "compose",
        "derives",
        "label",
        "present",
        "emits",
        "fidelity",
    },
    "Projection.Query": {
        "kind",
        "ids",
        "ancestor_kinds",
        "depth",
        "metadata",
        "predicates",
        "edition",
        "locale",
        "script",
        "language",
        "stage",
        "amendment",
        "direction",
    },
    "Projection.Compose": {
        "order",
        "context",
        "include_kinds",
        "exclude_kinds",
        "collapse_kinds",
    },
    "Projection.TransformDeclaration": {"name", "parameters"},
    "Projection.Parameter": {
        "name",
        "type",
        "default",
        "allowed_values",
        "description",
    },
    "Projection.Predicate": {"field", "operator", "value", "values"},
    "Projection.ProfileBinding": {"profile", "kind", "style"},
    "Projection.Emit": {
        "kind",
        "layout",
        "destination",
        "profile",
        "path_template",
        "group_by",
    },
    "Projection.Fidelity": {"preserves", "allows", "description"},
}

EXPECTED_FIXTURE_TYPES = {
    "mxg.config.file",
    "mxg.config.component",
    "mxg.config.data-source",
    "mxg.config.expansion",
    "mxg.config.model",
    "mxg.config.process",
    "mxg.config.output",
    "mxg.config.view",
    "mxg.config.layout",
    "mxg.config.profile",
    "mxg.config.site",
    "mxg.config.redirect",
    "mxg.projection.definition",
    "mxg.projection.query",
    "mxg.projection.predicate",
    "mxg.projection.compose",
    "mxg.projection.parameter",
    "mxg.projection.transform-declaration",
    "mxg.projection.profile-binding",
    "mxg.projection.emit",
    "mxg.projection.fidelity",
}


def load_generator():
    spec = importlib.util.spec_from_file_location("generate_mxg_model", GENERATOR_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    # Python 3.12 dataclasses resolve annotations through sys.modules.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def block_body(lines: list[str], start: int) -> tuple[list[str], int]:
    depth = lines[start].count("{") - lines[start].count("}")
    body: list[str] = []
    index = start + 1
    while index < len(lines) and depth > 0:
        line = lines[index]
        depth += line.count("{") - line.count("}")
        if depth == 0:
            return body, index + 1
        body.append(line)
        index += 1
    raise AssertionError(f"unterminated block at line {start + 1}")


def parse_model_classes(text: str) -> dict[str, dict]:
    lines = text.splitlines()
    classes: dict[str, dict] = {}
    start = None
    for index, raw in enumerate(lines):
        if re.match(r"^models\s+[A-Za-z0-9_.-]+\s*\{\s*$", raw.strip()):
            start = index
            break
    if start is None:
        return classes
    body, _ = block_body(lines, start)
    index = 0
    while index < len(body):
        match = re.match(r"^class\s+([A-Za-z0-9_.]+)\s*\{\s*$", body[index].strip())
        if not match:
            index += 1
            continue
        class_body, index = block_body(body, index)
        attributes: dict[str, dict] = {}
        mappings: dict[str, str] = {}
        position = 0
        while position < len(class_body):
            line = class_body[position].strip()
            attribute = re.match(
                r'^attribute\s+("[^"]+"|[A-Za-z0-9_-]+)(?:\s*,\s*([^{]+?))?(?:\s*\{)?\s*$',
                line,
            )
            if attribute:
                name = attribute.group(1).strip('"')
                declared = {"type": (attribute.group(2) or "").strip()}
                if line.endswith("{"):
                    inner, position = block_body(class_body, position)
                    for raw in inner:
                        entry = raw.strip()
                        if entry.startswith("type "):
                            declared["type"] = entry[len("type "):].strip()
                        elif entry.startswith("cardinality "):
                            declared["cardinality"] = entry[len("cardinality "):].strip()
                        elif entry.startswith("default"):
                            declared["default"] = entry
                        elif entry.startswith("pattern "):
                            declared["pattern"] = entry[len("pattern "):].strip()
                    attributes[name] = declared
                    continue
                attributes[name] = declared
                position += 1
                continue
            if line.startswith("mapping key_value {"):
                inner, position = block_body(class_body, position)
                for raw in inner:
                    entry = raw.strip()
                    mapping = re.match(r'^map\s+("[^"]+"|\S+)\s+to:\s+(\S+)$', entry)
                    if mapping:
                        mappings[mapping.group(1).strip('"')] = mapping.group(2)
                continue
            position += 1
        classes[match.group(1)] = {"attributes": attributes, "mappings": mappings}
    return classes


class MxgModelTest(unittest.TestCase):
    def setUp(self):
        self.text = MODEL_PATH.read_text(encoding="utf-8")
        self.classes = parse_model_classes(self.text)

    def test_model_declares_every_mxg_config_and_projection_class(self):
        self.assertEqual(set(self.classes), EXPECTED_CLASSES)
        inspected = verify_registry.inspect_selm(self.text)
        self.assertEqual(inspected["namespace_uri"], "https://www.selagraph.org/ns/mxg#")
        self.assertEqual(inspected["model"], "Mxg")
        self.assertEqual(inspected["classes"], EXPECTED_CLASSES)
        self.assertIn("json", inspected["projections"])
        self.assertIn("yaml", inspected["projections"])
        self.assertIn("Config.File", self.text)
        self.assertIn("NextGraph::Config::File", self.text)
        self.assertIn("NextGraph::Projection::Definition", self.text)

    def test_every_class_declares_the_lml_attributes(self):
        for class_name, expected in EXPECTED_ATTRIBUTES.items():
            declared = set(self.classes[class_name]["attributes"])
            self.assertEqual(
                declared,
                expected,
                f"{class_name} attributes: missing {sorted(expected - declared)}, "
                f"extra {sorted(declared - expected)}",
            )

    def test_attribute_types_defaults_and_patterns_are_preserved(self):
        file_attributes = self.classes["Config.File"]["attributes"]
        self.assertEqual(file_attributes["schema_version"]["type"], "String")
        self.assertEqual(file_attributes["strict"]["type"], "Boolean")
        self.assertEqual(file_attributes["data_sources"]["type"], "Config.DataSource")
        self.assertEqual(file_attributes["data_sources"]["cardinality"], "0..n")
        self.assertEqual(file_attributes["site"]["type"], "Config.Site")
        self.assertEqual(file_attributes["parameters"]["type"], "Projection.Parameter")
        self.assertEqual(file_attributes["projections"]["type"], "Projection.Definition")
        definition = self.classes["Projection.Definition"]["attributes"]
        self.assertEqual(definition["schema_version"]["default"], 'default = "1"')
        self.assertEqual(definition["compose"]["type"], "Projection.Compose")
        emit = self.classes["Projection.Emit"]["attributes"]
        self.assertEqual(emit["path_template"]["default"], 'default = "{slug}.html"')
        compose = self.classes["Projection.Compose"]["attributes"]
        self.assertEqual(compose["order"]["default"], 'default = "source"')
        data_source = self.classes["Config.DataSource"]["attributes"]
        self.assertIn("pattern", data_source["kind"])
        parameter = self.classes["Projection.Parameter"]["attributes"]
        self.assertEqual(parameter["type"]["type"], "String")

    def test_key_value_mappings_are_preserved(self):
        file_mappings = self.classes["Config.File"]["mappings"]
        self.assertEqual(file_mappings["include"], "includes")
        self.assertEqual(file_mappings["schema_version"], "schema_version")
        self.assertEqual(file_mappings["data_sources"], "data_sources")
        self.assertEqual(file_mappings["parameters"], "parameters")
        self.assertEqual(file_mappings["transforms"], "transforms")
        self.assertEqual(file_mappings["projections"], "projections")
        self.assertEqual(
            self.classes["Config.Process"]["mappings"]["method"], "processor_method"
        )
        self.assertEqual(
            self.classes["Config.DataSource"]["mappings"]["attributes"],
            "config_attributes",
        )
        self.assertEqual(
            self.classes["Projection.Definition"]["mappings"]["derive"], "derives"
        )
        self.assertEqual(
            self.classes["Projection.Parameter"]["mappings"]["values"], "allowed_values"
        )
        for class_name, model in self.classes.items():
            self.assertTrue(model["mappings"], f"{class_name} declares key_value mappings")

    def test_generator_is_deterministic_and_matches_the_checked_in_model(self):
        generator = load_generator()
        source = generator.DEFAULT_SOURCE
        if not source.is_dir():
            self.skipTest(f"the MXG LML source directory is not present at {source}")
        first = generator.render_model(source)
        second = generator.render_model(source)
        self.assertEqual(first, second, "the generator must be deterministic")
        self.assertEqual(
            self.text,
            first,
            "registry/mxg/1.0.0/model.selm is stale: run tools/generate_mxg_model.py",
        )
        self.assertEqual(generator.main(["--source", str(source), "--check"]), 0)
        # Every source LML class becomes a class of the model, and every
        # source attribute survives the conversion.
        parsed_classes = []
        for path, relative in generator.discover_sources(source):
            parsed_classes.extend(generator.parse_lml_file(path, relative))
        self.assertEqual(
            {model.name for model in parsed_classes},
            set(self.classes),
            "every source LML class is declared by the model",
        )
        for model in parsed_classes:
            self.assertEqual(
                {attribute.name for attribute in model.attributes},
                set(self.classes[model.name]["attributes"]),
                f"{model.name} attributes match its LML source",
            )
            self.assertEqual(
                dict(model.mappings),
                self.classes[model.name]["mappings"],
                f"{model.name} mappings match its LML source",
            )

    def test_fixture_imports_the_module_and_fills_the_config_model(self):
        fixture = FIXTURES / "mxg.sel"
        text = fixture.read_text(encoding="utf-8")
        uses = verify_registry.USE_PATTERN.findall(text)
        self.assertIn(("mxg", "1.0.0"), uses)
        types = set(re.findall(r"^\s*type:\s+([A-Za-z0-9_.-]+)\s*$", text, re.MULTILINE))
        self.assertTrue(
            EXPECTED_FIXTURE_TYPES <= types,
            f"fixture does not exercise {sorted(EXPECTED_FIXTURE_TYPES - types)}",
        )

    def test_registry_entry_resolves_for_mxg(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        entry = entries["mxg@1.0.0"]
        self.assertEqual(entry["namespace"], "https://www.selagraph.org/ns/mxg#")
        self.assertEqual(entry["path"], "registry/mxg/1.0.0/model.selm")
        self.assertIn("Config.File", entry["root_classes"])
        self.assertIn("Projection.Definition", entry["root_classes"])
        for class_name in entry["root_classes"]:
            self.assertIn(class_name, self.classes, f"root class {class_name}")


if __name__ == "__main__":
    unittest.main()
