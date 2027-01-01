#!/usr/bin/env python3
"""Unit tests for the canonical LML renderer and the profile model library.

Run with `python3 -m unittest discover -s tests -p "test_*.py"` from the
repository root (or `python3 tests/test_canonical_lml.py`).
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canonical_lml as c  # noqa: E402
import verify_registry  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry"


class CanonicalFormTest(unittest.TestCase):
    def test_member_groups_are_ordered_and_layout_is_canonical(self):
        source = (
            'lml "1.0"\n\n'
            "package Ceramics {\n"
            "  enum FiringProfile {\n"
            '    value "low"\n'
            "    value medium\n"
            "  }\n"
            "  class CeramicTile {\n"
            "    attribute dimensions, Float { cardinality 2 }\n"
            "    attribute firing_profile, FiringProfile\n"
            "  }\n"
            "}\n"
        )
        expected = (
            'lml "1.0"\n\n'
            "package Ceramics {\n"
            "  class CeramicTile {\n"
            "    attribute dimensions {\n"
            "      type Float\n"
            "      cardinality 2\n"
            "    }\n\n"
            "    attribute firing_profile, FiringProfile\n"
            "  }\n\n"
            "  enum FiringProfile {\n"
            "    value low\n\n"
            "    value medium\n"
            "  }\n"
            "}\n"
        )
        self.assertEqual(c.canonicalize(source), expected)
        self.assertEqual(c.canonicalize(expected), expected)
        self.assertTrue(c.is_canonical(expected))

    def test_instances_references_and_null(self):
        source = (
            'lml "1.0"\n\n'
            "instances Glazes {\n"
            '  GlazeFormula "blue_matte" {\n'
            '    components = ["silica", "cobalt"]\n'
            "    retired = null\n"
            "  }\n"
            '  CeramicTile "tile_002" {\n'
            "    glaze = ref:(Glazes.blue_matte)\n"
            "  }\n"
            "}\n"
        )
        once = c.canonicalize(source)
        self.assertIn('GlazeFormula "blue_matte" {', once)
        self.assertIn('components = ["silica", "cobalt"]\n\n    retired = null', once)
        self.assertIn("glaze = ref:(Glazes.blue_matte)", once)
        self.assertEqual(c.canonicalize(once), once)

    def test_requires_and_namespace_order(self):
        source = (
            'lml "1.0"\n\n'
            'require "selm/1.0"\n\n'
            "namespace selm {\n"
            "  prefix selm\n"
            '  uri "https://www.selagraph.org/ns/selm#"\n'
            "}\n"
        )
        expected = (
            'lml "1.0"\n\n'
            'require "selm/1.0"\n\n'
            "namespace selm {\n"
            '  uri "https://www.selagraph.org/ns/selm#"\n'
            "  prefix selm\n"
            "}\n"
        )
        self.assertEqual(c.canonicalize(source), expected)

    def test_attribute_forms(self):
        source = (
            'lml "1.0"\n\n'
            "models Glaze {\n"
            "  class Glaze {\n"
            '    attribute color, String { default = "Clear" }\n'
            '    attribute level, String { values { "low", "medium" } }\n'
            "    attribute code, String {\n"
            "      cardinality 0..1\n"
            "      pattern /[A-Z]+/\n"
            "    }\n"
            "  }\n"
            "}\n"
        )
        canonical = c.canonicalize(source)
        self.assertIn(
            'attribute color {\n      type String\n      default = "Clear"\n    }',
            canonical,
        )
        self.assertIn("values { low, medium }", canonical)
        self.assertIn("attribute code {\n      type String\n      pattern /[A-Z]+/\n    }", canonical)
        self.assertNotIn("cardinality 0..1", canonical)


class ProfileManifestTest(unittest.TestCase):
    def setUp(self):
        self.models = {
            name: c.inspect_model((REGISTRY / name / "1.0" / "model.selm").read_text())
            for name in ("selm", "primmel")
        }
        self.manifests = {
            name: (REGISTRY / name / "1.0" / "manifest.lml").read_text()
            for name in ("selm", "primmel")
        }

    def test_profile_models_are_plain_canonical_lml(self):
        for name, reserved in c.RESERVED_PROFILES.items():
            text = (REGISTRY / name / "1.0" / "model.selm").read_text()
            self.assertTrue(c.is_canonical(text), name)
            model = self.models[name]
            self.assertEqual(model.namespace, reserved["namespace"])
            self.assertEqual(model.uri, reserved["uri"])
            self.assertEqual(model.version, reserved["version"])
            self.assertIn("Profile", model.classes)
            self.assertIn("ConstructKind", model.enums)
            profile_attrs = model.classes["Profile"]["attributes"]
            for field in c.PROFILE_REQUIRED_FIELDS:
                self.assertIn(field, profile_attrs)
            for field in ("name", "version", "namespace", "uri", "evaluator"):
                self.assertEqual(profile_attrs[field].cardinality, "1")
            self.assertEqual(profile_attrs["constructs"].cardinality, "0..n")

    def test_profile_models_declare_the_shared_interchange_contract(self):
        """The authoritative profile models declare exactly the classes and
        fields the shared interchange fixtures use (selagraph/testsuite
        fixtures/interchange/canonical/*.lml), extended with the Selagraph
        authoring-lens classes and fields the engine emits."""
        primmel = {
            "Profile": {"name", "version", "namespace", "uri", "evaluator", "constructs"},
            "Subject": {"name", "kind"},
            "Requirement": {"id", "statement", "obligation"},
            "Limit": {"id", "expression"},
            "ConformanceTest": {"id", "requirement", "method"},
            "Verdict": {"id", "test", "result"},
            "Evidence": {"id", "verdict", "artifact"},
            "Process": {"id", "state"},
            "StateMachine": {"id", "statement"},
            "Form": {"id", "title"},
            "Passport": {"id", "subject"},
        }
        documentation = {
            "description",
            "since",
            "deprecated_version",
            "deprecated_replacement",
        }
        selm = {
            "Profile": {"name", "version", "namespace", "uri", "evaluator", "constructs"},
            "ProfileBlock": {
                "name",
                "projection",
                "class",
                "function",
                "template_decl",
                "view",
                "assertion",
                "surface",
                "config",
                "meta",
                "shorthand",
            }
            | documentation,
            "Class": {
                "name",
                "parent",
                "role",
                "content",
                "kind",
                "nature",
                "layer",
                "attributes",
                "acyclic",
            }
            | documentation,
            "ContentModel": {"requires", "allows", "title"},
            "Param": {"name", "type_name", "default"},
            "Function": {"name", "body", "returns", "param"} | documentation,
            "Config": {"option"} | documentation,
            "ConfigOption": {"key", "value", "default"},
            "Meta": {"slot"} | documentation,
            "MetaSlot": {"name", "type_name"},
            "Shorthand": {"name", "value"} | documentation,
            "SurfaceMember": {"name", "value"},
            "Node": {"type", "id", "title", "locale", "role", "slots", "parent"},
            "Slot": {"name", "value"},
            "Region": {"name", "title", "locale", "titles"} | documentation,
            "Template": {"name", "target", "slots", "body", "returns", "param"}
            | documentation,
            "View": {"name", "show"} | documentation,
            "Rule": {"name", "expression"},
            "Assertion": {"expression", "message"} | documentation,
            "Surface": {"name", "parse", "render", "member"} | documentation,
            "Projection": {"name", "target"} | documentation,
            "Data": {"name", "format", "schema", "source"},
            "Security": {"classification", "algorithm"},
            "Evaluation": {"mode", "budget"},
            "Annotation": {"target", "kind", "text"},
        }
        self.assertEqual(set(self.models["primmel"].classes), set(primmel))
        self.assertEqual(set(self.models["selm"].classes), set(selm))
        for name, contract in (("primmel", primmel), ("selm", selm)):
            for class_name, fields in contract.items():
                declared = self.models[name].classes[class_name]["attributes"]
                self.assertEqual(
                    set(declared),
                    fields,
                    f"{name}::{class_name} attributes match the shared fixture fields",
                )
        self.assertEqual(
            set(self.models["primmel"].enums["ConstructKind"]),
            {
                "subject",
                "requirement",
                "limit",
                "conformance-test",
                "verdict",
                "evidence",
                "process",
                "state-machine",
                "form",
                "passport",
            },
        )
        self.assertEqual(
            set(self.models["selm"].enums["Role"]),
            {"section", "block", "inline", "list", "table", "row", "cell"},
        )
        self.assertEqual(
            set(self.models["selm"].enums["ConstructKind"]),
            {
                "document",
                "node",
                "slot",
                "region",
                "profile",
                "template",
                "view",
                "rule",
                "assertion",
                "surface",
                "projection",
                "data",
                "security",
                "evaluation",
                "annotation",
            },
        )

    def test_selm_profile_model_declares_the_authoring_lens_classes(self):
        """Every class and required field the engine's `.selm` authoring lens
        emits is declared by the authoritative selm profile model."""
        model = self.models["selm"]
        lens_classes = {
            "ProfileBlock",
            "Class",
            "ContentModel",
            "Param",
            "Function",
            "Config",
            "ConfigOption",
            "Meta",
            "MetaSlot",
            "Shorthand",
            "SurfaceMember",
            "Template",
            "View",
            "Assertion",
            "Surface",
            "Projection",
            "Region",
        }
        self.assertTrue(lens_classes <= set(model.classes))
        required = {
            "Profile": {"name", "version", "namespace", "uri", "evaluator"},
            "ProfileBlock": {"name"},
            "Class": {"name"},
            "Param": {"name"},
            "Function": {"name", "body"},
            "Node": {"type"},
            "Slot": {"name"},
            "Region": {"name"},
            "Template": {"name"},
            "View": {"name"},
            "Rule": {"name", "expression"},
            "Assertion": {"expression"},
            "Surface": {"name"},
            "SurfaceMember": {"name"},
            "Projection": {"name", "target"},
            "Data": {"name"},
            "ConfigOption": {"key"},
            "MetaSlot": {"name"},
            "Shorthand": {"name"},
        }
        for class_name, fields in required.items():
            declared = model.classes[class_name]["attributes"]
            actual = {name for name, attr in declared.items() if attr.cardinality == "1"}
            self.assertEqual(
                actual,
                fields,
                f"selm::{class_name} required fields match the model",
            )
        documented = {
            "ProfileBlock",
            "Class",
            "Function",
            "Template",
            "View",
            "Assertion",
            "Surface",
            "Projection",
            "Region",
            "Config",
            "Meta",
            "Shorthand",
        }
        for class_name in documented:
            for field_name in (
                "description",
                "since",
                "deprecated_version",
                "deprecated_replacement",
            ):
                self.assertIn(
                    field_name,
                    model.classes[class_name]["attributes"],
                    f"selm::{class_name} carries the documentation field {field_name}",
                )

    def test_selm_class_declares_the_acyclic_constraint(self):
        """Edition 1.0 resolves SG-Ref-002 through the acyclic attribute of
        selm::Class (Extension 12, Extension 1, *Constraints*)."""
        declared = self.models["selm"].classes["Class"]["attributes"]
        self.assertIn("acyclic", declared)
        self.assertEqual(declared["acyclic"].cardinality, "0..n")

    def test_valid_manifests_field_point_and_match_models(self):
        for name, reserved in c.RESERVED_PROFILES.items():
            text = self.manifests[name]
            self.assertTrue(c.is_canonical(text), name)
            info = c.parse_profile_manifest(text)
            self.assertEqual(info.name, reserved["name"])
            self.assertEqual(info.version, reserved["version"])
            self.assertEqual(info.namespace, reserved["namespace"])
            self.assertEqual(info.uri, reserved["uri"])
            self.assertEqual(info.evaluator, reserved["evaluator"])
            self.assertEqual(info.type, f"{name}::Profile")
            self.assertEqual(info.requires, [f"{name}/{reserved['version']}"])
            self.assertEqual(
                c.diagnose_manifest(
                    text, self.models[name], required=f"{name}/{reserved['version']}"
                ),
                [],
            )
            self.assertEqual(
                c.reserved_profile_errors(
                    info, self.models[name], expected_version=reserved["version"]
                ),
                [],
            )
            self.assertTrue(set(info.constructs) <= set(self.models[name].enums["ConstructKind"]))
            self.assertEqual(
                set(info.constructs),
                set(self.models[name].enums["ConstructKind"]),
                f"{name} manifest constructs cover every ConstructKind value",
            )

    def test_missing_field_is_malformed(self):
        text = """lml "1.0"

require "selm/1.0"

selm::Profile "selm" {
  name = "selm"

  namespace = "selm"

  uri = "https://www.selagraph.org/ns/selm#"

  evaluator = "selagraph"

  constructs = ["document"]
}
"""
        codes = [code for code, _ in c.diagnose_manifest(text, self.models["selm"], "selm/1.0")]
        self.assertIn("SG-Profile-001", codes)
        self.assertNotIn("SG-Profile-002", codes)

    def test_unknown_construct_is_malformed(self):
        text = self.manifests["selm"].replace('"document"', '"bogus"')
        codes = [code for code, _ in c.diagnose_manifest(text, self.models["selm"], "selm/1.0")]
        self.assertEqual(codes, ["SG-Profile-001"])

    def test_wrong_uri_is_malformed(self):
        text = self.manifests["selm"].replace(
            "https://www.selagraph.org/ns/selm#", "https://example.org/ns/selm#"
        )
        codes = [code for code, _ in c.diagnose_manifest(text, self.models["selm"], "selm/1.0")]
        self.assertEqual(codes, ["SG-Profile-001"])

    def test_version_mismatch_is_diagnosed(self):
        text = self.manifests["selm"].replace('"1.0"', '"2.0"')
        codes = [code for code, _ in c.diagnose_manifest(text, self.models["selm"], "selm/1.0")]
        self.assertEqual(codes, ["SG-Profile-002"])


class RegistryTest(unittest.TestCase):
    def test_registry_index_and_profile_packages_verify(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        for name in ("selm", "primmel"):
            self.assertIn(f"{name}@1.0", entries)
            entry = entries[f"{name}@1.0"]
            self.assertIn("license", entry)
            self.assertIn("provenance", entry)
            self.assertIn("profile", entry)
            self.assertTrue((ROOT / entry["profile"]["manifest"]).is_file())

    def test_canonical_lml_fixture_documents_verify(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        documents = verify_registry.verify_canonical_documents(entries, problems)
        self.assertEqual(problems, [])
        self.assertGreaterEqual(documents, 3)

    def test_tampered_profile_model_is_detected(self):
        with tempfile.TemporaryDirectory(prefix="selagraph-models-test-") as directory:
            temp = Path(directory)
            shutil.copytree(REGISTRY, temp / "registry")
            tampered = temp / "registry" / "selm" / "1.0" / "model.selm"
            tampered.write_text(tampered.read_text() + "\n// tampered\n")
            old_root = verify_registry.ROOT
            old_registry = verify_registry.REGISTRY
            old_index = verify_registry.INDEX
            try:
                verify_registry.ROOT = temp
                verify_registry.REGISTRY = temp / "registry"
                verify_registry.INDEX = temp / "registry" / "index.yaml"
                problems: list[str] = []
                verify_registry.verify_index(problems)
            finally:
                verify_registry.ROOT = old_root
                verify_registry.REGISTRY = old_registry
                verify_registry.INDEX = old_index
        self.assertTrue(any("checksum" in problem for problem in problems), problems)
        self.assertTrue(any("not canonical LML" in problem for problem in problems), problems)

    def test_every_r5_catalogue_row_is_published(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        rows = verify_registry.verify_catalogue(entries, problems)
        self.assertEqual(problems, [])
        self.assertEqual(rows, 27)
        catalogue = verify_registry.CATALOGUE
        data = verify_registry.yaml.safe_load(catalogue.read_text())
        for row in data["rows"]:
            for module in row["modules"]:
                self.assertTrue(
                    any(
                        entry["module"] == module and "profile" not in entry
                        for entry in entries.values()
                    ),
                    f"row {row['id']} names unindexed module {module}",
                )

    def test_compliance_kit_models_are_published_and_catalogued(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        data = verify_registry.yaml.safe_load(verify_registry.CATALOGUE.read_text())
        rows = data["compliance_kits"]["rows"]
        self.assertEqual({row["id"] for row in rows}, {"machinery", "dpp", "cra"})
        for row in rows:
            self.assertTrue(row["kit"].startswith("compliance-kits/"))
            for module in row["modules"]:
                entry = entries[f"{module}@1.0.0"]
                self.assertEqual(entry["kit"], row["kit"])
                self.assertEqual(
                    entry["namespace"], f"https://www.selagraph.org/ns/{module}#"
                )
                inspected = verify_registry.inspect_selm(
                    (verify_registry.ROOT / entry["path"]).read_text()
                )
                self.assertTrue(inspected["projections"])
                for class_name in row["root_classes"]:
                    self.assertIn(class_name, inspected["classes"])

    def test_registry_models_declare_their_root_classes_and_projections(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        for key, entry in entries.items():
            if "profile" in entry:
                continue
            inspected = verify_registry.inspect_selm(
                (verify_registry.ROOT / entry["path"]).read_text()
            )
            self.assertIn(entry["module"], key)
            for root_class in entry["root_classes"]:
                self.assertIn(root_class, inspected["classes"], f"{key} lacks {root_class}")
            self.assertTrue(inspected["projections"], f"{key} declares no projection")
            self.assertEqual(inspected["namespace_uri"], entry["namespace"], key)

    def test_alias_modules_are_byte_identical(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        for alias, canonical in (
            ("modspec", "requirement"),
            ("plurimath", "math"),
            ("unitsml", "units"),
        ):
            alias_entry = entries[f"{alias}@1.0.0"]
            canonical_entry = entries[f"{canonical}@1.0.0"]
            self.assertEqual(alias_entry["alias_of"], canonical)
            self.assertEqual(alias_entry["checksum"], canonical_entry["checksum"])
            self.assertEqual(
                (verify_registry.ROOT / alias_entry["path"]).read_bytes(),
                (verify_registry.ROOT / canonical_entry["path"]).read_bytes(),
            )

    def test_transparency_record_is_valid_and_tampering_is_detected(self):
        problems: list[str] = []
        entries = verify_registry.verify_index(problems)
        self.assertEqual(problems, [])
        count = verify_registry.verify_transparency(entries, problems)
        self.assertEqual(problems, [])
        self.assertEqual(count, len(entries))
        with tempfile.TemporaryDirectory(prefix="selagraph-transparency-") as directory:
            temp = Path(directory)
            shutil.copytree(REGISTRY, temp / "registry")
            record = temp / "registry" / "transparency.yaml"
            data = verify_registry.yaml.safe_load(record.read_text())
            data["entries"][0]["checksum"] = "sha3-256:" + "0" * 64
            record.write_text(verify_registry.yaml.safe_dump(data, sort_keys=False))
            old_transparency = verify_registry.TRANSPARENCY
            try:
                verify_registry.TRANSPARENCY = record
                tampered: list[str] = []
                verify_registry.verify_transparency(entries, tampered)
            finally:
                verify_registry.TRANSPARENCY = old_transparency
        self.assertTrue(any("hash" in problem for problem in tampered), tampered)
        self.assertTrue(any("checksum" in problem for problem in tampered), tampered)

    def test_missing_catalogue_row_is_reported(self):
        with tempfile.TemporaryDirectory(prefix="selagraph-catalogue-") as directory:
            temp = Path(directory)
            shutil.copytree(REGISTRY, temp / "registry")
            catalogue = temp / "registry" / "catalogue.yaml"
            data = verify_registry.yaml.safe_load(catalogue.read_text())
            data["rows"] = [row for row in data["rows"] if row["id"] != "chem"]
            catalogue.write_text(verify_registry.yaml.safe_dump(data, sort_keys=False))
            old_catalogue = verify_registry.CATALOGUE
            try:
                verify_registry.CATALOGUE = catalogue
                problems: list[str] = []
                entries = verify_registry.verify_index(problems)
                self.assertEqual(problems, [])
                verify_registry.verify_catalogue(entries, problems)
            finally:
                verify_registry.CATALOGUE = old_catalogue
        self.assertTrue(
            any("chem" in problem and "not referenced" in problem for problem in problems),
            problems,
        )
        self.assertTrue(any("26 rows" in problem for problem in problems), problems)


    def test_missing_compliance_kit_row_is_reported(self):
        with tempfile.TemporaryDirectory(prefix="selagraph-catalogue-") as directory:
            temp = Path(directory)
            shutil.copytree(REGISTRY, temp / "registry")
            catalogue = temp / "registry" / "catalogue.yaml"
            data = verify_registry.yaml.safe_load(catalogue.read_text())
            data["compliance_kits"]["rows"] = [
                row
                for row in data["compliance_kits"]["rows"]
                if row["id"] != "dpp"
            ]
            catalogue.write_text(verify_registry.yaml.safe_dump(data, sort_keys=False))
            old_catalogue = verify_registry.CATALOGUE
            try:
                verify_registry.CATALOGUE = catalogue
                problems: list[str] = []
                entries = verify_registry.verify_index(problems)
                self.assertEqual(problems, [])
                verify_registry.verify_catalogue(entries, problems)
            finally:
                verify_registry.CATALOGUE = old_catalogue
        self.assertTrue(
            any(
                "dpp" in problem and "not referenced" in problem
                for problem in problems
            ),
            problems,
        )

    def test_mismatched_compliance_kit_is_reported(self):
        with tempfile.TemporaryDirectory(prefix="selagraph-catalogue-") as directory:
            temp = Path(directory)
            shutil.copytree(REGISTRY, temp / "registry")
            catalogue = temp / "registry" / "catalogue.yaml"
            data = verify_registry.yaml.safe_load(catalogue.read_text())
            data["compliance_kits"]["rows"][0]["kit"] = "compliance-kits/other"
            catalogue.write_text(verify_registry.yaml.safe_dump(data, sort_keys=False))
            old_catalogue = verify_registry.CATALOGUE
            try:
                verify_registry.CATALOGUE = catalogue
                problems: list[str] = []
                entries = verify_registry.verify_index(problems)
                self.assertEqual(problems, [])
                verify_registry.verify_catalogue(entries, problems)
            finally:
                verify_registry.CATALOGUE = old_catalogue
        self.assertTrue(
            any(
                "compliance row" in problem and "does not match index entry" in problem
                for problem in problems
            ),
            problems,
        )


if __name__ == "__main__":
    unittest.main()
