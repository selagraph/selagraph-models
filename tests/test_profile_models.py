#!/usr/bin/env python3
"""Tests for the Metanorma document-profile model packages.

The tests cover the generated registry packages (`metanorma` and its five
flavour modules): the document vocabulary, localized title regions, the
profile class title bindings, the profile declaration diagnostics
(`SG-Model-004` malformed declaration, `SG-Model-005` unknown member), and
the title-delegation fixture that delegates heading titles to regions with
`~~ { <module>.<region> }`.

Run with `python3 -m unittest discover -s tests -p "test_*.py"` from the
repository root.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_registry  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry"
FIXTURES = ROOT / "tests" / "fixtures"

METANORMA_MODULES = [
    "metanorma",
    "metanorma-iso",
    "metanorma-iho",
    "metanorma-bipm",
    "metanorma-pdfa",
    "metanorma-generic",
]

BOILERPLATE_TITLES = {
    "foreword": {"en": "Foreword", "fr": "Avant-propos"},
    "introduction": {"en": "Introduction", "fr": "Introduction"},
    "scope": {"en": "Scope", "fr": "Domaine d'application"},
    "normref": {"en": "Normative references", "fr": "Références normatives"},
    "terms": {"en": "Terms and definitions", "fr": "Termes et définitions"},
    "annex": {"en": "Annex", "fr": "Annexe"},
    "bibliography": {"en": "Bibliography", "fr": "Bibliographie"},
}

TITLE_REGION_VARIANTS = {
    "normref.title": BOILERPLATE_TITLES["normref"],
    "terms.title": BOILERPLATE_TITLES["terms"],
    "bibliography.title": BOILERPLATE_TITLES["bibliography"],
}

REQUIRED_CLASSES = {
    "Document",
    "Section",
    "Foreword",
    "Introduction",
    "Scope",
    "Normref",
    "Terms",
    "Clause",
    "Annex",
    "Bibliography",
    "Block",
    "Paragraph",
    "List",
    "Table",
    "Figure",
    "Admonition",
    "Example",
    "Formula",
    "SourceCode",
    "Quote",
    "BibliographyEntry",
    "Inline",
    "Metadata",
    "Bibdata",
    "Term",
}

REQUIRED_ENUMS = {
    "DocumentType",
    "DocumentStatus",
    "Flavor",
    "BlockKind",
    "InlineRole",
    "AdmonitionKind",
    "Obligation",
    "NormativeStatus",
    "SectionKind",
}

ALLOWED_ROLES = {"section", "block", "inline", "list", "table", "row", "cell"}
ALLOWED_PROFILE_CLASS_MEMBERS = {
    "role",
    "content",
    "kind",
    "nature",
    "layer",
    "attributes",
    "acyclic",
    "parent",
}


def model_path(module: str) -> Path:
    return REGISTRY / module / "1.0.0" / "model.selm"


def block_body(lines: list[str], start: int) -> tuple[list[str], int]:
    """Return the inner lines of the block opened on `lines[start]`."""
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


def parse_regions(text: str) -> dict[str, dict[str, str]]:
    lines = text.splitlines()
    regions: dict[str, dict[str, str]] = {}
    index = 0
    while index < len(lines):
        match = re.match(r"^region\s+([A-Za-z0-9_.-]+)\s*\{\s*$", lines[index].strip())
        if not match:
            index += 1
            continue
        body, index = block_body(lines, index)
        titles: dict[str, str] = {}
        for raw in body:
            line = raw.strip()
            entry = re.match(r'^([A-Za-z0-9_-]+)\s*:\s*"([^"]*)"\s*$', line)
            if entry:
                titles[entry.group(1)] = entry.group(2)
        regions[match.group(1)] = titles
    return regions


def parse_list(value: str) -> list[str]:
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [item.strip().strip('"') for item in value.split(",") if item.strip()]


def parse_profile_class(body: list[str]) -> dict:
    parsed = {
        "role": None,
        "kind": None,
        "nature": None,
        "layer": None,
        "attributes": [],
        "acyclic": [],
        "content": {"requires": [], "allows": [], "title": None},
        "unknown": [],
        "malformed": [],
    }
    index = 0
    while index < len(body):
        line = body[index].strip()
        if not line:
            index += 1
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if key == "content":
            if "{" not in value:
                parsed["malformed"].append(f"content is not a block: {line}")
                index += 1
                continue
            if value.count("{") == value.count("}") and "}" in value:
                inner = [value[value.find("{") + 1 : value.rfind("}")]]
                index += 1
            else:
                inner = []
                depth = line.count("{") - line.count("}")
                index += 1
                while index < len(body) and depth > 0:
                    current = body[index]
                    depth += current.count("{") - current.count("}")
                    if depth == 0:
                        index += 1
                        break
                    inner.append(current)
                    index += 1
            for raw in inner:
                entry = raw.strip()
                if not entry:
                    continue
                entry_key, _, entry_value = entry.partition(":")
                entry_key = entry_key.strip()
                entry_value = entry_value.strip()
                if entry_key in ("requires", "allows"):
                    parsed["content"][entry_key] = parse_list(entry_value)
                elif entry_key == "title":
                    match = re.match(r"^region\(([^)]+)\)$", entry_value)
                    if match:
                        parsed["content"]["title"] = match.group(1)
                    else:
                        parsed["malformed"].append(
                            f"malformed title region reference: {entry}"
                        )
                else:
                    parsed["unknown"].append(entry_key)
            continue
        if key not in ALLOWED_PROFILE_CLASS_MEMBERS:
            parsed["unknown"].append(key)
        elif key == "role":
            parsed["role"] = value
        elif key in ("kind", "nature", "layer"):
            parsed[key] = parse_list(value) if value.startswith("[") else [value]
        elif key in ("attributes", "acyclic"):
            parsed[key] = parse_list(value)
        elif key == "parent":
            parsed["parent"] = value
        index += 1
    return parsed


def parse_profiles(text: str) -> list[dict]:
    lines = text.splitlines()
    profiles: list[dict] = []
    index = 0
    while index < len(lines):
        match = re.match(r"^profile\s+([A-Za-z0-9_.-]+)\s*\{\s*$", lines[index].strip())
        if not match:
            index += 1
            continue
        body, index = block_body(lines, index)
        profile = {"name": match.group(1), "classes": {}, "projections": [], "malformed": []}
        position = 0
        while position < len(body):
            line = body[position].strip()
            if not line:
                position += 1
                continue
            class_match = re.match(
                r"^class\s+([A-Za-z0-9_.-]+)(?:\s*<\s*([A-Za-z0-9_.-]+))?\s*\{\s*$",
                line,
            )
            if class_match:
                class_body, position = block_body(body, position)
                profile["classes"][class_match.group(1)] = parse_profile_class(class_body)
                continue
            projection = re.match(
                r"^projection\s+([A-Za-z0-9_.-]+)\s*\{\s*(.*?)\s*\}\s*$", line
            )
            if projection:
                profile["projections"].append(
                    {"name": projection.group(1), "body": projection.group(2)}
                )
                position += 1
                continue
            profile["malformed"].append(line)
            position += 1
        profiles.append(profile)
    return profiles


def diagnose_profile_declarations(text: str, declared_classes: set[str]) -> list[tuple[str, str]]:
    """The diagnostics for the profile declarations of a model file.

    Unknown members of a `profile` block or profile class block are
    `SG-Model-005`; malformed declarations, unknown roles, an undeclared title
    region and a projection without a target are `SG-Model-004` (Extension 1,
    *The document profile*).
    """
    diagnostics: list[tuple[str, str]] = []
    regions = parse_regions(text)
    for profile in parse_profiles(text):
        if profile["name"] not in declared_classes:
            pass
        for line in profile["malformed"]:
            diagnostics.append(("SG-Model-004", f"malformed profile member: {line}"))
        for projection in profile["projections"]:
            if not re.search(r'\btarget\s*:\s*"[^"]+"', projection["body"]):
                diagnostics.append(
                    (
                        "SG-Model-004",
                        f"projection {projection['name']} declares no target",
                    )
                )
        for class_name, class_decl in profile["classes"].items():
            for key in class_decl["unknown"]:
                diagnostics.append(
                    ("SG-Model-005", f"unknown member `{key}` in profile class {class_name}")
                )
            for message in class_decl["malformed"]:
                diagnostics.append(
                    ("SG-Model-004", f"profile class {class_name}: {message}")
                )
            if class_decl["role"] and class_decl["role"] not in ALLOWED_ROLES:
                diagnostics.append(
                    (
                        "SG-Model-004",
                        f"profile class {class_name} declares unknown role {class_decl['role']!r}",
                    )
                )
            title = class_decl["content"]["title"]
            if title and title not in regions:
                diagnostics.append(
                    (
                        "SG-Model-004",
                        f"profile class {class_name} binds title to undeclared region {title}",
                    )
                )
    return diagnostics


def extract_class_block(text: str, name: str) -> str | None:
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        match = re.match(
            r"^class\s+([A-Za-z0-9_.-]+)(?:\s*<[^{]+)?\s*\{\s*$", lines[index].strip()
        )
        if match:
            body, index = block_body(lines, index)
            if match.group(1) == name:
                return "\n".join(body)
            continue
        index += 1
    return None


class MetanormaProfileModelTest(unittest.TestCase):
    def setUp(self):
        self.models = {
            module: model_path(module).read_text(encoding="utf-8")
            for module in METANORMA_MODULES
        }
        self.inspected = {
            module: verify_registry.inspect_selm(text)
            for module, text in self.models.items()
        }

    def test_modules_declare_the_core_document_vocabulary(self):
        for module, inspected in self.inspected.items():
            self.assertEqual(
                inspected["namespace_uri"],
                f"https://www.selagraph.org/ns/{module}#",
                module,
            )
            self.assertEqual(inspected["model"], {
                "metanorma": "Metanorma",
                "metanorma-iso": "MetanormaIso",
                "metanorma-iho": "MetanormaIho",
                "metanorma-bipm": "MetanormaBipm",
                "metanorma-pdfa": "MetanormaPdfa",
                "metanorma-generic": "MetanormaGeneric",
            }[module])
            self.assertTrue(
                REQUIRED_CLASSES <= inspected["classes"],
                f"{module} lacks {sorted(REQUIRED_CLASSES - inspected['classes'])}",
            )
            self.assertTrue(
                REQUIRED_ENUMS <= inspected["enums"],
                f"{module} lacks enums {sorted(REQUIRED_ENUMS - inspected['enums'])}",
            )
            self.assertIn("html", inspected["projections"])
            self.assertIn("pdf", inspected["projections"])

    def test_boilerplate_sections_are_profile_subclasses(self):
        for module, text in self.models.items():
            parent = extract_class_block(text, "Section")
            self.assertIsNotNone(parent, module)
            for subclass in (
                "Foreword",
                "Introduction",
                "Scope",
                "Normref",
                "Terms",
                "Clause",
                "Annex",
                "Bibliography",
            ):
                self.assertIsNotNone(extract_class_block(text, subclass), f"{module}.{subclass}")
                header = re.search(
                    rf"^\s*class\s+{subclass}\s*<\s*Section\s*\{{", text, re.MULTILINE
                )
                self.assertIsNotNone(header, f"{module}.{subclass} is not a Section subclass")

    def test_metadata_and_bibdata_carry_their_mappings(self):
        for module, text in self.models.items():
            for class_name, attributes in (
                ("Document", ("metadata", "bibdata", "section", "block")),
                (
                    "Metadata",
                    ("title", "language", "revdate", "edition", "status", "stage"),
                ),
                (
                    "Bibdata",
                    (
                        "title",
                        "docnumber",
                        "partnumber",
                        "edition",
                        "stage",
                        "substage",
                        "language",
                        "script",
                        "revdate",
                        "copyright-year",
                        "copyright-holder",
                    ),
                ),
            ):
                block = extract_class_block(text, class_name)
                self.assertIsNotNone(block, f"{module}.{class_name}")
                for attribute in attributes:
                    self.assertRegex(
                        block,
                        rf'attribute\s+"?{re.escape(attribute)}"?',
                        f"{module}.{class_name} lacks attribute {attribute}",
                    )
                self.assertIn("mapping key_value", block, f"{module}.{class_name}")

    def test_localized_title_regions(self):
        for module, text in self.models.items():
            regions = parse_regions(text)
            for name, titles in BOILERPLATE_TITLES.items():
                region = f"{module}.{name}"
                self.assertIn(region, regions, f"{module}: missing region {region}")
                for locale, title in titles.items():
                    self.assertEqual(
                        regions[region].get(locale),
                        title,
                        f"{module}: {region} {locale}",
                    )
            for name, titles in TITLE_REGION_VARIANTS.items():
                region = f"{module}.{name}"
                self.assertIn(region, regions, f"{module}: missing region {region}")
                for locale, title in titles.items():
                    self.assertEqual(regions[region].get(locale), title, f"{module}: {region}")

    def test_profile_class_title_bindings(self):
        for module, text in self.models.items():
            regions = parse_regions(text)
            profiles = parse_profiles(text)
            self.assertEqual(len(profiles), 1, module)
            profile = profiles[0]
            self.assertEqual(profile["name"], module)
            self.assertEqual(profile["malformed"], [])
            bound = {
                "Foreword": "foreword",
                "Introduction": "introduction",
                "Scope": "scope",
                "Normref": "normref",
                "Terms": "terms",
                "Annex": "annex",
                "Bibliography": "bibliography",
            }
            for class_name, region_name in bound.items():
                declaration = profile["classes"].get(class_name)
                self.assertIsNotNone(declaration, f"{module}: profile class {class_name}")
                self.assertEqual(declaration["role"], "section", f"{module}.{class_name}")
                self.assertEqual(
                    declaration["content"]["title"],
                    f"{module}.{region_name}",
                    f"{module}.{class_name} title binding",
                )
                self.assertIn(
                    f"{module}.{region_name}",
                    regions,
                    f"{module}.{class_name} binds undeclared region",
                )
                self.assertIn("title", declaration["content"]["requires"])
                self.assertTrue(declaration["content"]["allows"])
                self.assertEqual(declaration["unknown"], [])
            clause = profile["classes"].get("Clause")
            self.assertIsNotNone(clause, f"{module}: profile class Clause")
            self.assertEqual(clause["role"], "section")
            self.assertIsNone(clause["content"]["title"], "Clause titles are authored")
            self.assertIn("title", clause["content"]["requires"])
            for class_name, role in (
                ("Paragraph", "block"),
                ("List", "list"),
                ("Table", "table"),
                ("Figure", "block"),
                ("Admonition", "block"),
                ("Inline", "inline"),
            ):
                declaration = profile["classes"].get(class_name)
                self.assertIsNotNone(declaration, f"{module}: profile class {class_name}")
                self.assertEqual(declaration["role"], role, f"{module}.{class_name}")
            self.assertEqual(diagnose_profile_declarations(text, self.inspected[module]["classes"]), [])

    def test_profile_diagnostics(self):
        text = self.models["metanorma"]
        classes = self.inspected["metanorma"]["classes"]
        self.assertEqual(diagnose_profile_declarations(text, classes), [])

        unknown_member = text.replace("    role: section", "    bogus: member", 1)
        diagnostics = diagnose_profile_declarations(unknown_member, classes)
        self.assertIn("SG-Model-005", [code for code, _ in diagnostics])

        malformed_title = text.replace(
            "title: region(metanorma.foreword)", "title: not-a-region(metanorma.foreword)", 1
        )
        diagnostics = diagnose_profile_declarations(malformed_title, classes)
        self.assertIn("SG-Model-004", [code for code, _ in diagnostics])

        undeclared_region = text.replace(
            "title: region(metanorma.foreword)", "title: region(metanorma.missing)", 1
        )
        diagnostics = diagnose_profile_declarations(undeclared_region, classes)
        self.assertIn("SG-Model-004", [code for code, _ in diagnostics])

        missing_target = text.replace('projection html { target: "html" }', "projection html { }", 1)
        diagnostics = diagnose_profile_declarations(missing_target, classes)
        self.assertIn("SG-Model-004", [code for code, _ in diagnostics])

    def test_title_delegation_fixture_uses_region_references(self):
        fixture = FIXTURES / "metanorma-title-delegation.sel"
        text = fixture.read_text(encoding="utf-8")
        uses = verify_registry.USE_PATTERN.findall(text)
        self.assertIn(("metanorma", "1.0.0"), uses)
        references = re.findall(r"^~~\s*\{\s*([A-Za-z0-9_.-]+)\s*\}\s*$", text, re.MULTILINE)
        expected = {f"metanorma.{name}" for name in BOILERPLATE_TITLES}
        self.assertEqual(set(references), expected, "every boilerplate region is referenced")
        regions = parse_regions(self.models["metanorma"])
        for reference in references:
            self.assertIn(reference, regions, f"fixture references undeclared region {reference}")
            self.assertTrue(regions[reference]["en"])
            self.assertTrue(regions[reference]["fr"])
        # The localized titles resolve in the document locale.
        self.assertEqual(regions["metanorma.foreword"]["fr"], "Avant-propos")
        self.assertEqual(regions["metanorma.scope"]["fr"], "Domaine d'application")
        self.assertEqual(regions["metanorma.terms"]["fr"], "Termes et définitions")

    def test_flavor_fixtures_import_their_registry_modules(self):
        for module in METANORMA_MODULES:
            fixture = FIXTURES / f"{module}.sel"
            self.assertTrue(fixture.is_file(), f"missing fixture {fixture.name}")
            uses = verify_registry.USE_PATTERN.findall(fixture.read_text(encoding="utf-8"))
            self.assertIn((module, "1.0.0"), uses, fixture.name)
            text = fixture.read_text(encoding="utf-8")
            self.assertIn(f"type: {module}.document", text)
            self.assertIn(f"type: {module}.foreword", text)
            self.assertIn(f"type: {module}.bibliography", text)

    def test_registry_entries_resolve_for_the_metanorma_modules(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        for module in METANORMA_MODULES:
            entry = entries[f"{module}@1.0.0"]
            self.assertEqual(entry["namespace"], f"https://www.selagraph.org/ns/{module}#")
            self.assertEqual(entry["path"], f"registry/{module}/1.0.0/model.selm")
            for root in ("Document", "Section", "Foreword", "Scope", "Terms", "Clause",
                         "Annex", "Bibliography", "Block", "Metadata", "Bibdata"):
                self.assertIn(root, entry["root_classes"], f"{module} root class {root}")


if __name__ == "__main__":
    unittest.main()
