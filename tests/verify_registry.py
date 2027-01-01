#!/usr/bin/env python3
"""Verify the registry of the Selagraph standard model library.

Checks that:

1. every entry of `registry/index.yaml` names a model file whose SHA3-256
   checksum matches the entry, and every model file under `registry/` is
   indexed;
2. a profile model entry (a canonical LML profile package: `selm`, `primmel`)
   also declares its licence and provenance, carries a `profile` metadata
   block, and has a canonical LML `manifest.lml` — a `<prefix>::Profile`
   instance with name, version, namespace, uri, evaluator and constructs —
   whose checksum, reserved namespace, constructs and evaluator agree with the
   canonical LML model file;
3. the R5 catalogue lock (`registry/catalogue.yaml`) has all 27 rows of R5 and
   the compliance-kit rows of `compliance_kits`; every row names indexed
   modules and declared root classes, and every published domain module is
   referenced by a row;
4. the transparency record (`registry/transparency.yaml`) is a valid SHA3-256
   hash chain that matches the index exactly;
5. every fixture under `tests/fixtures/` that is a Selagraph document imports
   a model through the registry (`use <module>@<version>`), and the module
   version is indexed; every canonical LML document (`.lml`) under
   `tests/fixtures/` is a fixed point of the canonical form, requires the
   profile it declares and uses only classes and attributes its required
   profile models declare;
6. when a `selagraph` engine binary is available (`--cli <path>`,
   `SELAGRAPH_BIN`, or `selagraph` on PATH): `selagraph check` accepts each
   fixture with `SELAGRAPH_REGISTRY` pointing at `registry/`, `selagraph lock`
   records the resolved version, location and checksum, the lockfile alone
   resolves the model, and a tampered model is `SG-Model-002` and is not
   loaded. A profile model declares no projection profile of its own, so the
   matrix may be empty for a profile fixture.

Run `pip install pyyaml` first. Exit status is 0 when every check passes and
1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canonical_lml  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry"
INDEX = REGISTRY / "index.yaml"
CATALOGUE = REGISTRY / "catalogue.yaml"
TRANSPARENCY = REGISTRY / "transparency.yaml"
FIXTURES = ROOT / "tests" / "fixtures"

USE_PATTERN = re.compile(r"^use\s+([A-Za-z0-9_.-]+)@([0-9][A-Za-z0-9_.-]*)\b", re.MULTILINE)
MODULE_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")
VERSION_PATTERN = re.compile(r"^[0-9]+\.[0-9]+(\.[0-9]+)?$")
NAMESPACE_PATTERN = re.compile(r"^https?://[^\s]+#$")


class ModelParseError(Exception):
    """A `.selm` model file could not be inspected."""


def inspect_selm(text: str) -> dict:
    """Inspect a Selagraph `.selm` model file.

    The `.selm` surface is LML plus the Selagraph model extension: a namespace
    block, a `models` block with classes and enums, and a `profile` block with
    projection declarations. The canonical LML parser of the profiles does not
    accept the extension blocks, so this lightweight inspector reads the
    declarations the registry validates: namespace prefix and URI, model name,
    class names, enum names and projection names.
    """
    namespace_prefix = None
    namespace_uri = None
    model_name = None
    classes: set[str] = set()
    enums: set[str] = set()
    projections: set[str] = set()
    depth = 0
    section: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        if depth == 0:
            section = None
            if line.startswith("namespace "):
                section = "namespace"
            elif line.startswith("models "):
                section = "models"
                match = re.match(r"^models\s+([A-Za-z0-9_.-]+)", line)
                if match:
                    model_name = match.group(1)
            elif line.startswith("profile "):
                section = "profile"
            elif line.startswith("region "):
                section = "region"
            elif line in ("lml \"1.0\"", 'lml "1.0"'):
                section = None
        if section == "namespace":
            match = re.match(r"^prefix\s+([A-Za-z0-9_.-]+)", line)
            if match:
                namespace_prefix = match.group(1)
            match = re.match(r'^uri\s+"([^"]+)"', line)
            if match:
                namespace_uri = match.group(1)
        elif section == "models":
            match = re.match(r"^class\s+([A-Za-z0-9_.-]+)", line)
            if match:
                classes.add(match.group(1))
            match = re.match(r"^enum\s+([A-Za-z0-9_.-]+)", line)
            if match:
                enums.add(match.group(1))
        elif section == "profile":
            match = re.match(r"^projection\s+([A-Za-z0-9_.-]+)", line)
            if match:
                projections.add(match.group(1))
        depth += line.count("{") - line.count("}")
        if depth < 0:
            raise ModelParseError(f"unbalanced closing brace in model file")
        if depth == 0:
            section = None
    if depth != 0:
        raise ModelParseError("unbalanced braces in model file")
    if not namespace_prefix or not namespace_uri:
        raise ModelParseError("model file declares no namespace prefix and uri")
    if not model_name:
        raise ModelParseError("model file declares no models block")
    if not classes:
        raise ModelParseError("model file declares no classes")
    return {
        "namespace_prefix": namespace_prefix,
        "namespace_uri": namespace_uri,
        "model": model_name,
        "classes": classes,
        "enums": enums,
        "projections": projections,
    }


def checksum(path: Path) -> str:
    return "sha3-256:" + hashlib.sha3_256(path.read_bytes()).hexdigest()


def canonical_record(fields: dict) -> str:
    """The canonical JSON text hashed by the transparency chain."""
    return json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def transparency_record_hash(record: dict) -> str:
    fields = {
        key: record[key]
        for key in ("seq", "module", "version", "checksum", "path", "prev")
    }
    return "sha3-256:" + hashlib.sha3_256(canonical_record(fields).encode()).hexdigest()


def verify_transparency(entries: dict[str, dict], problems: list[str]) -> int:
    """Verify the transparency record: a SHA3-256 hash chain over the index.

    The record is the append-only ledger of published model versions: each
    record names a module version, its checksum and path, and the hash of the
    previous record; its own hash covers those fields. The chain must match
    `registry/index.yaml` exactly; a tampered or stale record fails.
    """
    label = "registry/transparency.yaml"
    if not TRANSPARENCY.is_file():
        problems.append(f"{label}: the transparency record is missing")
        return 0
    data = yaml.safe_load(TRANSPARENCY.read_text()) or {}
    if data.get("schema") != 1:
        problems.append(f"{label}: expected `schema: 1`")
    if data.get("hash") != "sha3-256":
        problems.append(f"{label}: expected `hash: sha3-256`")
    records = data.get("entries")
    if not isinstance(records, list) or not records:
        problems.append(f"{label}: expected a non-empty `entries` list")
        return 0
    genesis = data.get("genesis")
    if not isinstance(genesis, str) or not re.fullmatch(r"sha3-256:[0-9a-f]{64}", genesis):
        problems.append(f"{label}: `genesis` is not a sha3-256 digest")
        genesis = None
    previous = genesis
    indexed = list(entries.values())
    if len(records) != len(indexed):
        problems.append(
            f"{label}: {len(records)} records for {len(indexed)} indexed model versions"
        )
    for position, record in enumerate(records, 1):
        if not isinstance(record, dict):
            problems.append(f"{label}: record {position} is not a mapping")
            continue
        fields = ("seq", "module", "version", "checksum", "path", "prev", "record_hash")
        missing = [field for field in fields if field not in record]
        if missing:
            problems.append(
                f"{label}: record {position} is missing {', '.join(missing)}"
            )
            continue
        if record["seq"] != position:
            problems.append(
                f"{label}: record seq {record['seq']!r} is not {position}"
            )
        if previous is not None and record["prev"] != previous:
            problems.append(
                f"{label}: record {position} prev {record['prev']!r} is not the previous hash {previous!r}"
            )
        expected_hash = transparency_record_hash(record)
        if record["record_hash"] != expected_hash:
            problems.append(
                f"{label}: record {position} hash {record['record_hash']!r} is not {expected_hash!r}"
            )
        previous = record["record_hash"]
        index_entry = entries.get(f"{record['module']}@{record['version']}")
        if index_entry is None:
            problems.append(
                f"{label}: record {position} names unindexed `{record['module']}@{record['version']}`"
            )
            continue
        for field in ("module", "version", "checksum", "path"):
            if record[field] != index_entry.get(field):
                problems.append(
                    f"{label}: record {position} {field} {record[field]!r} does not match index {index_entry.get(field)!r}"
                )
    if data.get("head") != previous:
        problems.append(
            f"{label}: head {data.get('head')!r} is not the last record hash {previous!r}"
        )
    return len(records)


def model_declarations(entry: dict, problems: list[str]) -> dict | None:
    """Inspect a domain model's `.selm` file and check its index metadata."""
    module = entry.get("module", "")
    version = entry.get("version", "")
    key = f"{module}@{version}"
    label = f"registry/index.yaml: `{key}`"
    path = ROOT / entry.get("path", "")
    try:
        inspected = inspect_selm(path.read_text())
    except (OSError, ModelParseError) as error:
        problems.append(f"{label} model file does not parse as a Selagraph model: {error}")
        return None
    if inspected["namespace_uri"] != entry.get("namespace"):
        problems.append(
            f"{label} model namespace {inspected['namespace_uri']!r} does not match entry namespace {entry.get('namespace')!r}"
        )
    declared = inspected["classes"]
    for root_class in entry.get("root_classes", []):
        if root_class not in declared:
            problems.append(
                f"{label} names root class {root_class!r}, which the model does not declare"
            )
    if not inspected["projections"]:
        problems.append(f"{label} declares no projection in its profile block")
    return inspected


def verify_model_entry(entry: dict, problems: list[str], entries: dict[str, dict]) -> None:
    """Validate one domain model entry (not a canonical LML profile entry)."""
    module = entry.get("module", "")
    version = entry.get("version", "")
    key = f"{module}@{version}"
    label = f"registry/index.yaml: `{key}`"
    for field in ("module", "version", "namespace", "description", "path", "license", "provenance"):
        if not isinstance(entry.get(field), str) or not entry[field]:
            problems.append(f"{label} has no `{field}`")
    if not MODULE_PATTERN.match(str(module)):
        problems.append(f"{label} module name {module!r} is not lowercase kebab-case")
    if not VERSION_PATTERN.match(str(version)):
        problems.append(f"{label} version {version!r} is not a numeric version")
    namespace = entry.get("namespace")
    if not isinstance(namespace, str) or not NAMESPACE_PATTERN.match(namespace):
        problems.append(f"{label} namespace {namespace!r} is not an IRI ending in #")
    roots = entry.get("root_classes")
    if not isinstance(roots, list) or not roots or not all(
        isinstance(item, str) and item for item in roots
    ):
        problems.append(f"{label} has no `root_classes` list")
    alias_of = entry.get("alias_of")
    if alias_of is not None:
        target = entries.get(f"{alias_of}@{version}")
        if target is None:
            problems.append(f"{label} aliases {alias_of!r}, which is not indexed at {version}")
        else:
            if target.get("alias_of"):
                problems.append(f"{label} aliases another alias {alias_of!r}")
            if target.get("checksum") != entry.get("checksum"):
                problems.append(
                    f"{label} alias checksum differs from {alias_of}@{version}"
                )
            target_path = ROOT / target.get("path", "")
            path = ROOT / entry.get("path", "")
            if target_path.is_file() and path.is_file() and target_path.read_bytes() != path.read_bytes():
                problems.append(
                    f"{label} alias bytes differ from {alias_of}@{version}"
                )
            if target.get("namespace") != entry.get("namespace"):
                problems.append(
                    f"{label} alias namespace differs from {alias_of}@{version}"
                )
        return
    model_declarations(entry, problems)


def _domain_entry(entries: dict[str, dict], module: str) -> dict | None:
    """The indexed domain entry (not a profile model) of a module."""
    return next(
        (
            candidate
            for candidate in entries.values()
            if candidate.get("module") == module and "profile" not in candidate
        ),
        None,
    )


def verify_catalogue(entries: dict[str, dict], problems: list[str]) -> int:
    """Verify the R5 catalogue lock and the compliance-kit rows."""
    label = "registry/catalogue.yaml"
    if not CATALOGUE.is_file():
        problems.append(f"{label}: the R5 catalogue lock is missing")
        return 0
    data = yaml.safe_load(CATALOGUE.read_text()) or {}
    if data.get("catalogue") != "selagraph-r5":
        problems.append(f"{label}: expected `catalogue: selagraph-r5`")
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        problems.append(f"{label}: expected a non-empty `rows` list")
        return 0
    if len(rows) != 27:
        problems.append(f"{label}: {len(rows)} rows for the 27 rows of R5")
    seen_rows: set[str] = set()
    referenced_modules: set[str] = set()
    for row in rows:
        row_id = row.get("id", "")
        if row_id in seen_rows:
            problems.append(f"{label}: duplicate row id {row_id!r}")
        seen_rows.add(row_id)
        if not isinstance(row.get("r5_models"), str) or not row["r5_models"]:
            problems.append(f"{label}: row {row_id!r} names no R5 model")
        if not isinstance(row.get("r5_root_classes"), list) or not row["r5_root_classes"]:
            problems.append(f"{label}: row {row_id!r} names no R5 root classes")
        modules = row.get("modules")
        if not isinstance(modules, list) or not modules:
            problems.append(f"{label}: row {row_id!r} has no published module")
            continue
        declared: set[str] = set()
        for module in modules:
            referenced_modules.add(module)
            entry = _domain_entry(entries, module)
            if entry is None:
                problems.append(
                    f"{label}: row {row_id!r} names unindexed module {module!r}"
                )
                continue
            inspected = model_declarations(entry, problems)
            if inspected:
                declared |= inspected["classes"]
        listed = row.get("declared_root_classes", [])
        if not isinstance(listed, list):
            problems.append(f"{label}: row {row_id!r} `declared_root_classes` is not a list")
            listed = []
        for class_name in listed:
            if class_name not in declared:
                problems.append(
                    f"{label}: row {row_id!r} lists root class {class_name!r}, no module declares it"
                )
        aliases = row.get("root_class_aliases") or {}
        notes = row.get("root_class_notes") or {}
        for root_class in row.get("r5_root_classes", []):
            if root_class in declared or root_class in notes:
                continue
            alias = aliases.get(root_class)
            if alias and alias in declared:
                continue
            problems.append(
                f"{label}: row {row_id!r} R5 root class {root_class!r} is not declared, aliased or noted"
            )
    # The 2027 compliance-kit models are domain models published outside the
    # 27 rows of R5: each row names the kit in selagraph/selagraph, its
    # registry module and the root classes the published model declares.
    compliance = data.get("compliance_kits")
    if not isinstance(compliance, dict):
        problems.append(
            f"{label}: expected a `compliance_kits` mapping with the compliance-kit rows"
        )
    else:
        if not isinstance(compliance.get("source"), str) or not compliance["source"]:
            problems.append(f"{label}: `compliance_kits` names no source")
        kit_rows = compliance.get("rows")
        if not isinstance(kit_rows, list) or not kit_rows:
            problems.append(f"{label}: expected a non-empty `compliance_kits.rows` list")
        else:
            for row in kit_rows:
                row_id = row.get("id", "")
                if row_id in seen_rows:
                    problems.append(f"{label}: duplicate row id {row_id!r}")
                seen_rows.add(row_id)
                for field in ("kit", "instrument", "scope"):
                    if not isinstance(row.get(field), str) or not row[field]:
                        problems.append(
                            f"{label}: compliance row {row_id!r} has no `{field}`"
                        )
                modules = row.get("modules")
                if not isinstance(modules, list) or not modules:
                    problems.append(
                        f"{label}: compliance row {row_id!r} has no published module"
                    )
                    continue
                declared = set()
                for module in modules:
                    referenced_modules.add(module)
                    entry = _domain_entry(entries, module)
                    if entry is None:
                        problems.append(
                            f"{label}: compliance row {row_id!r} names unindexed module {module!r}"
                        )
                        continue
                    if entry.get("kit") != row.get("kit"):
                        problems.append(
                            f"{label}: compliance row {row_id!r} kit {row.get('kit')!r} does not match index entry `{module}` kit {entry.get('kit')!r}"
                        )
                    inspected = model_declarations(entry, problems)
                    if inspected:
                        declared |= inspected["classes"]
                roots = row.get("root_classes")
                if not isinstance(roots, list) or not roots:
                    problems.append(
                        f"{label}: compliance row {row_id!r} names no root classes"
                    )
                    roots = []
                for class_name in roots:
                    if class_name not in declared:
                        problems.append(
                            f"{label}: compliance row {row_id!r} lists root class {class_name!r}, no module declares it"
                        )
    domain_modules = {
        entry["module"]
        for entry in entries.values()
        if "profile" not in entry
    }
    for module in sorted(domain_modules - referenced_modules):
        problems.append(
            f"{label}: registry module {module!r} is not referenced by any catalogue row"
        )
    return len(rows)


def verify_profile_entry(entry: dict, indexed_manifests: set[Path], problems: list[str]) -> None:
    """Validate one profile model entry and its manifest."""
    module = entry.get("module", "")
    version = entry.get("version", "")
    key = f"{module}@{version}"
    label = f"registry/index.yaml: `{key}`"
    profile = entry.get("profile")
    if not isinstance(profile, dict):
        problems.append(f"{label} has no `profile` metadata block")
        return
    for field in ("license", "provenance"):
        if not isinstance(entry.get(field), str) or not entry[field]:
            problems.append(f"{label} has no `{field}` metadata")
    for field in ("name", "version", "namespace", "uri", "evaluator", "manifest", "checksum"):
        if not isinstance(profile.get(field), str) or not profile[field]:
            problems.append(f"{label} profile metadata has no `{field}`")
    reserved = canonical_lml.RESERVED_PROFILES.get(module)
    if reserved is None:
        problems.append(f"{label} is a profile model but not in the reserved profile table")
    else:
        for field in ("name", "version", "namespace", "uri", "evaluator"):
            if profile.get(field) != reserved[field]:
                problems.append(
                    f"{label} profile {field} {profile.get(field)!r} is reserved as {reserved[field]!r}"
                )
    manifest_path = profile.get("manifest", "")
    expected_manifest = f"registry/{module}/{version}/manifest.lml"
    if manifest_path != expected_manifest:
        problems.append(
            f"{label} manifest {manifest_path!r} is not {expected_manifest!r}"
        )
    manifest_file = ROOT / manifest_path
    if not manifest_file.is_file():
        problems.append(f"{label} names missing manifest {manifest_path!r}")
        return
    indexed_manifests.add(manifest_file.resolve())
    actual_manifest = checksum(manifest_file)
    if profile.get("checksum") != actual_manifest:
        problems.append(
            f"{label} manifest checksum is {profile.get('checksum')!r}, file has {actual_manifest!r}"
        )
    model_path = ROOT / entry.get("path", "")
    try:
        model_text = model_path.read_text()
        model = canonical_lml.inspect_model(model_text)
        if not canonical_lml.is_canonical(model_text):
            problems.append(f"{label} model file is not canonical LML")
    except (OSError, canonical_lml.LmlError) as error:
        problems.append(f"{label} model file does not parse as canonical LML: {error}")
        return
    try:
        manifest_text = manifest_file.read_text()
        info = canonical_lml.parse_profile_manifest(manifest_text)
        if not canonical_lml.is_canonical(manifest_text):
            problems.append(f"{label} manifest is not canonical LML")
    except canonical_lml.LmlError as error:
        problems.append(f"{label} manifest is not a canonical LML Profile instance: {error}")
        return
    for code, message in canonical_lml.reserved_profile_errors(
        info, model, expected_version=profile.get("version")
    ):
        problems.append(f"{label} {code}: {message}")
    for field in ("name", "version", "namespace", "uri", "evaluator"):
        expected_value = profile.get(field)
        actual_value = getattr(info, field)
        if expected_value != actual_value:
            problems.append(
                f"{label} profile {field} {expected_value!r} does not match manifest {actual_value!r}"
            )
    if profile.get("constructs") != info.constructs:
        problems.append(f"{label} profile constructs do not match the manifest")
    if model.uri != entry.get("namespace"):
        problems.append(
            f"{label} model namespace {model.uri!r} does not match entry namespace {entry.get('namespace')!r}"
        )


def verify_index(problems: list[str]) -> dict[str, dict]:
    index = yaml.safe_load(INDEX.read_text())
    if not isinstance(index, dict) or not isinstance(index.get("models"), list):
        problems.append("registry/index.yaml: expected a mapping with a `models` list")
        return {}
    entries: dict[str, dict] = {}
    indexed_files: set[Path] = set()
    indexed_manifests: set[Path] = set()
    for entry in index["models"]:
        for field in ("module", "version", "checksum", "description", "path"):
            if not isinstance(entry.get(field), str) or not entry[field]:
                problems.append(f"registry/index.yaml: an entry has no `{field}`: {entry!r}")
        module = entry.get("module", "")
        version = entry.get("version", "")
        key = f"{module}@{version}"
        if key in entries:
            problems.append(f"registry/index.yaml: duplicate entry `{key}`")
        entries[key] = entry
        expected_path = REGISTRY / module / version / "model.selm"
        path = ROOT / entry.get("path", "")
        if path != expected_path:
            problems.append(
                f"registry/index.yaml: `{key}` path {entry.get('path')!r} is not registry/{module}/{version}/model.selm"
            )
        if not path.is_file():
            problems.append(f"registry/index.yaml: `{key}` names missing file {entry.get('path')!r}")
            continue
        indexed_files.add(path.resolve())
        actual = checksum(path)
        if entry.get("checksum") != actual:
            problems.append(
                f"registry/index.yaml: `{key}` checksum is {entry.get('checksum')!r}, file has {actual!r}"
            )
    for entry in entries.values():
        if "profile" in entry:
            verify_profile_entry(entry, indexed_manifests, problems)
        else:
            verify_model_entry(entry, problems, entries)
    for model_file in sorted(REGISTRY.glob("*/*/model.selm")):
        if model_file.resolve() not in indexed_files:
            problems.append(
                f"registry/{model_file.relative_to(REGISTRY)}: model file is not listed in registry/index.yaml"
            )
    for manifest_file in sorted(REGISTRY.glob("*/*/manifest.lml")):
        if manifest_file.resolve() not in indexed_manifests:
            problems.append(
                f"registry/{manifest_file.relative_to(REGISTRY)}: profile manifest is not listed in registry/index.yaml"
            )
    return entries


def verify_canonical_documents(entries: dict[str, dict], problems: list[str]) -> int:
    """Every canonical LML fixture document is a fixed point, requires the
    profile it declares, and uses only classes its profile models declare."""
    documents = sorted(FIXTURES.glob("*.lml"))
    for document in documents:
        relative = document.relative_to(ROOT)
        try:
            text = document.read_text()
            if canonical_lml.canonicalize(text) != text:
                problems.append(f"{relative}: the LML fixture is not canonical")
            doc = canonical_lml.parse_document(text)
        except canonical_lml.LmlError as error:
            problems.append(f"{relative}: the LML fixture does not parse: {error}")
            continue
        required_profiles: dict[str, str] = {}
        for path in doc.requires:
            name, _, version = path.partition("/")
            if not version:
                problems.append(f"{relative}: require {path!r} is not `<profile>/<version>`")
                continue
            required_profiles[name] = version
            entry = entries.get(f"{name}@{version}")
            if entry is None:
                problems.append(f"{relative}: required profile {path!r} is not indexed")
                continue
            manifest_file = ROOT / entry.get("profile", {}).get("manifest", "")
            if not manifest_file.is_file():
                problems.append(f"{relative}: profile {name} has no indexed manifest")
                continue
            try:
                model = canonical_lml.inspect_model(
                    (ROOT / entry["path"]).read_text()
                )
                info = canonical_lml.parse_profile_manifest(manifest_file.read_text())
            except (OSError, canonical_lml.LmlError) as error:
                problems.append(f"{relative}: profile {name} does not parse: {error}")
                continue
            for code, message in canonical_lml.diagnose_manifest(
                manifest_file.read_text(), model, required=path
            ):
                problems.append(f"{relative}: {code}: {message}")
        declared = {ns.prefix or ns.name: ns.uri for ns in doc.namespaces}
        for name, version in required_profiles.items():
            entry = entries.get(f"{name}@{version}")
            if entry is None:
                continue
            reserved = canonical_lml.RESERVED_PROFILES.get(name)
            uri = reserved["uri"] if reserved else entry.get("namespace")
            if declared.get(name) != uri:
                problems.append(
                    f"{relative}: the document does not declare namespace {name} with uri {uri!r}"
                )
        # Every instance typed with a profile class must name a required profile
        # and a class its model declares.
        instances = list(doc.instances.instances if doc.instances else [])
        if doc.instance is not None:
            instances.append(doc.instance)
        for instance in instances:
            if not instance.type or "::" not in instance.type:
                continue
            prefix, _, class_name = instance.type.partition("::")
            if prefix not in required_profiles:
                problems.append(
                    f"{relative}: instance {instance.name!r} type {instance.type!r} is not in a required profile"
                )
                continue
            entry = entries.get(f"{prefix}@{required_profiles[prefix]}")
            if entry is None:
                continue
            try:
                model = canonical_lml.inspect_model((ROOT / entry["path"]).read_text())
            except (OSError, canonical_lml.LmlError):
                continue
            if class_name not in model.classes:
                problems.append(
                    f"{relative}: instance {instance.name!r} type {instance.type!r} names no class of profile {prefix}"
                )
                continue
            declared = model.classes[class_name]["attributes"]
            for attribute in instance.attributes:
                if attribute.name and attribute.name not in declared:
                    problems.append(
                        f"{relative}: instance {instance.name!r} sets {attribute.name!r}, which is not an attribute of {prefix}::{class_name}"
                    )
    return len(documents)


def run_cli(cli: str, args: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [cli, *args], cwd=cwd, env=env, capture_output=True, text=True, check=False
    )


def verify_fixtures(entries: dict[str, dict], cli: str | None, problems: list[str]) -> int:
    fixtures = sorted(FIXTURES.glob("*.sel"))
    if not fixtures:
        problems.append("tests/fixtures/: no fixture documents")
        return 0
    engine_checks = 0
    used_entries: set[str] = set()
    for fixture in fixtures:
        text = fixture.read_text()
        uses = USE_PATTERN.findall(text)
        if not uses:
            problems.append(f"{fixture.relative_to(ROOT)}: no `use <module>@<version>` registry import")
            continue
        for module, version in uses:
            if f"{module}@{version}" not in entries:
                problems.append(
                    f"{fixture.relative_to(ROOT)}: `{module}@{version}` is not in registry/index.yaml"
                )
            else:
                used_entries.add(f"{module}@{version}")
        if cli is None:
            continue
        env = dict(os.environ)
        env["SELAGRAPH_REGISTRY"] = str(REGISTRY)
        result = run_cli(cli, ["check", str(fixture)], ROOT, env)
        if result.returncode != 0:
            problems.append(
                f"{fixture.relative_to(ROOT)}: `selagraph check` failed: "
                f"{(result.stdout or result.stderr).strip()}"
            )
            continue
        engine_checks += 1
        result = run_cli(cli, ["matrix", str(fixture)], ROOT, env)
        if result.returncode != 0:
            problems.append(
                f"{fixture.relative_to(ROOT)}: `selagraph matrix` failed: "
                f"{(result.stdout or result.stderr).strip()}"
            )
            continue
        try:
            rows = json.loads(result.stdout)
        except json.JSONDecodeError as error:
            problems.append(f"{fixture.relative_to(ROOT)}: `selagraph matrix` output does not parse: {error}")
            continue
        models = {row.get("model") for row in rows} if isinstance(rows, list) else set()
        expected_models = {module for module, _ in uses}
        profile_only = all(
            "profile" in entries.get(f"{module}@{version}", {})
            for module, version in uses
        )
        if not rows:
            if profile_only:
                engine_checks += 1
            else:
                problems.append(f"{fixture.relative_to(ROOT)}: the model declares no projection rows")
        elif models != expected_models:
            problems.append(
                f"{fixture.relative_to(ROOT)}: matrix models are {sorted(str(m) for m in models)}, expected {sorted(expected_models)}"
            )
        else:
            engine_checks += 1
        # The lockfile is written in a copy of the registry and the fixture so
        # the repository is never mutated.
        with tempfile.TemporaryDirectory(prefix="selagraph-models-") as directory:
            temp = Path(directory)
            shutil.copytree(REGISTRY, temp / "registry")
            temp_fixture = temp / fixture.name
            shutil.copy(fixture, temp_fixture)
            lock_env = dict(env)
            lock_env["SELAGRAPH_REGISTRY"] = str(temp / "registry")
            result = run_cli(cli, ["lock", str(temp_fixture)], temp, lock_env)
            if result.returncode != 0:
                problems.append(
                    f"{fixture.relative_to(ROOT)}: `selagraph lock` failed: "
                    f"{(result.stdout or result.stderr).strip()}"
                )
                continue
            lock_path = temp / "selagraph.lock"
            if not lock_path.is_file():
                problems.append(f"{fixture.relative_to(ROOT)}: `selagraph lock` wrote no selagraph.lock")
                continue
            lock = yaml.safe_load(lock_path.read_text()) or {}
            for module, version in uses:
                recorded = lock.get(module)
                if not isinstance(recorded, dict):
                    problems.append(f"{fixture.relative_to(ROOT)}: selagraph.lock has no entry for `{module}`")
                    continue
                entry = entries[f"{module}@{version}"]
                if recorded.get("version") != version:
                    problems.append(
                        f"{fixture.relative_to(ROOT)}: lock version is {recorded.get('version')!r}, expected {version!r}"
                    )
                if not str(recorded.get("location", "")).endswith(f"registry/{module}/{version}/model.selm"):
                    problems.append(
                        f"{fixture.relative_to(ROOT)}: lock location {recorded.get('location')!r} is not the registry model"
                    )
                if recorded.get("checksum") != entry["checksum"]:
                    problems.append(
                        f"{fixture.relative_to(ROOT)}: lock checksum {recorded.get('checksum')!r} differs from the index {entry['checksum']!r}"
                    )
            # The lockfile alone resolves the models when the registry is gone.
            locked_env = dict(os.environ)
            locked_env.pop("SELAGRAPH_REGISTRY", None)
            result = run_cli(cli, ["check", str(temp_fixture)], temp, locked_env)
            if result.returncode != 0:
                problems.append(
                    f"{fixture.relative_to(ROOT)}: the lockfile alone does not resolve the models: "
                    f"{(result.stdout or result.stderr).strip()}"
                )
                continue
            if fixture.name == "relaton.sel":
                tampered = temp / "registry" / "relaton" / "1.0.0" / "model.selm"
                tampered.write_text(tampered.read_text() + "\n// tampered\n")
                result = run_cli(cli, ["check", str(temp_fixture)], temp, locked_env)
                output = (result.stdout or result.stderr).strip()
                if result.returncode == 0 or "SG-Model-002" not in output:
                    problems.append(
                        f"{fixture.relative_to(ROOT)}: a tampered locked model is not SG-Model-002: {output}"
                    )
                else:
                    engine_checks += 1
    for key in sorted(set(entries) - used_entries):
        problems.append(
            f"registry/index.yaml: `{key}` is not exercised by any fixture under tests/fixtures/"
        )
    return engine_checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", help="the selagraph CLI binary (default: SELAGRAPH_BIN or PATH)")
    args = parser.parse_args()
    cli = args.cli or os.environ.get("SELAGRAPH_BIN") or shutil.which("selagraph")
    problems: list[str] = []
    entries = verify_index(problems)
    canonical_documents = verify_canonical_documents(entries, problems)
    catalogue_rows = verify_catalogue(entries, problems)
    transparency_records = verify_transparency(entries, problems)
    engine_checks = verify_fixtures(entries, cli, problems)
    for problem in problems:
        print("FAIL", problem)
    if cli is None:
        print("note: no selagraph CLI found; only the registry index and fixtures were checked")
    profile_entries = sum(1 for entry in entries.values() if "profile" in entry)
    catalogue_data = yaml.safe_load(CATALOGUE.read_text()) if CATALOGUE.is_file() else {}
    compliance_rows = len(
        ((catalogue_data or {}).get("compliance_kits") or {}).get("rows") or []
    )
    print(
        f"{len(entries)} registry entries ({profile_entries} profile models), "
        f"{catalogue_rows} R5 catalogue rows, {compliance_rows} compliance-kit rows, "
        f"{transparency_records} transparency records, "
        f"{len(list(FIXTURES.glob('*.sel')))} fixtures, {canonical_documents} canonical LML documents, "
        f"{engine_checks} engine checks, {len(problems)} problems"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
