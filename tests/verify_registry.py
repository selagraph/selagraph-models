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
3. every fixture under `tests/fixtures/` that is a Selagraph document imports
   a model through the registry (`use <module>@<version>`), and the module
   version is indexed; every canonical LML document (`.lml`) under
   `tests/fixtures/` is a fixed point of the canonical form, requires the
   profile it declares and uses only classes and attributes its required
   profile models declare;
4. when a `selagraph` engine binary is available (`--cli <path>`,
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
FIXTURES = ROOT / "tests" / "fixtures"

USE_PATTERN = re.compile(r"^use\s+([A-Za-z0-9_.-]+)@([0-9][A-Za-z0-9_.-]*)\b", re.MULTILINE)


def checksum(path: Path) -> str:
    return "sha3-256:" + hashlib.sha3_256(path.read_bytes()).hexdigest()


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
        if "profile" in entry:
            verify_profile_entry(entry, indexed_manifests, problems)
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
    return engine_checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", help="the selagraph CLI binary (default: SELAGRAPH_BIN or PATH)")
    args = parser.parse_args()
    cli = args.cli or os.environ.get("SELAGRAPH_BIN") or shutil.which("selagraph")
    problems: list[str] = []
    entries = verify_index(problems)
    canonical_documents = verify_canonical_documents(entries, problems)
    engine_checks = verify_fixtures(entries, cli, problems)
    for problem in problems:
        print("FAIL", problem)
    if cli is None:
        print("note: no selagraph CLI found; only the registry index and fixtures were checked")
    profile_entries = sum(1 for entry in entries.values() if "profile" in entry)
    print(
        f"{len(entries)} registry entries ({profile_entries} profile models), "
        f"{len(list(FIXTURES.glob('*.sel')))} fixtures, {canonical_documents} canonical LML documents, "
        f"{engine_checks} engine checks, {len(problems)} problems"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
