#!/usr/bin/env python3
"""Verify the registry of the Selagraph standard model library.

Checks that:

1. every entry of `registry/index.yaml` names a model file whose SHA3-256
   checksum matches the entry, and every model file under `registry/` is
   indexed;
2. every fixture under `tests/fixtures/` imports a model through the registry
   (`use <module>@<version>`), and the module version is indexed;
3. when a `selagraph` engine binary is available (`--cli <path>`,
   `SELAGRAPH_BIN`, or `selagraph` on PATH): `selagraph check` accepts each
   fixture with `SELAGRAPH_REGISTRY` pointing at `registry/`, `selagraph lock`
   records the resolved version, location and checksum, the lockfile alone
   resolves the model, and a tampered model is `SG-Model-002` and is not
   loaded.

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

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry"
INDEX = REGISTRY / "index.yaml"
FIXTURES = ROOT / "tests" / "fixtures"

USE_PATTERN = re.compile(r"^use\s+([A-Za-z0-9_.-]+)@([0-9][A-Za-z0-9_.-]*)\b", re.MULTILINE)


def checksum(path: Path) -> str:
    return "sha3-256:" + hashlib.sha3_256(path.read_bytes()).hexdigest()


def verify_index(problems: list[str]) -> dict[str, dict]:
    index = yaml.safe_load(INDEX.read_text())
    if not isinstance(index, dict) or not isinstance(index.get("models"), list):
        problems.append("registry/index.yaml: expected a mapping with a `models` list")
        return {}
    entries: dict[str, dict] = {}
    indexed_files: set[Path] = set()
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
    for model_file in sorted(REGISTRY.glob("*/*/model.selm")):
        if model_file.resolve() not in indexed_files:
            problems.append(
                f"registry/{model_file.relative_to(REGISTRY)}: model file is not listed in registry/index.yaml"
            )
    return entries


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
        if not rows:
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
    engine_checks = verify_fixtures(entries, cli, problems)
    for problem in problems:
        print("FAIL", problem)
    if cli is None:
        print("note: no selagraph CLI found; only the registry index and fixtures were checked")
    print(
        f"{len(entries)} registry entries, {len(list(FIXTURES.glob('*.sel')))} fixtures, "
        f"{engine_checks} engine checks, {len(problems)} problems"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
