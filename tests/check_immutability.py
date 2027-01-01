#!/usr/bin/env python3
"""Check that published registry versions are immutable.

A published model version is immutable: its directory
`registry/<module>/<version>/` and the identity fields of its index entry
(module, version, checksum, path, namespace) never change. A change to a model
is a new version directory and a new index entry. This check compares the
working tree against a base git revision (a pull request's base commit, or
`HEAD` locally):

* an index entry present in the base must remain, with the same identity
  fields;
* every file under a base version directory must remain with identical bytes;
* no file may be added to or removed from a published version directory.

Adding new module versions and updating metadata (description, license,
provenance, root_classes, aliases for a new module) is allowed.

The one contract package is `registry/selm/1.0`: the `selm` profile model is
pinned to the canonical LML interchange contract version (`1.0`, Extension 12),
not to a release version. While the contract version is `1.0`, the profile
model is corrected in place when the contract specifies an attribute the
published model lacks (the `acyclic` constraint of `selm::Class`, Edition 1.0);
its model bytes, checksum and transparency record follow. Every other
published version directory and identity field stays immutable.

Usage:

    python3 tests/check_immutability.py --base origin/main
    python3 tests/check_immutability.py --base <pull-request-base-sha>
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PREFIX = "registry/"
IDENTITY_FIELDS = ("module", "version", "checksum", "path", "namespace")
# The canonical LML profile contract package pinned to the interchange
# contract version (Extension 12, `selm/1.0`): a contract document, not a
# release version, corrected in place while the contract version is 1.0.
CONTRACT_PROFILE_PACKAGES = {"registry/selm/1.0"}


class ImmutabilityError(Exception):
    """The base revision could not be inspected."""


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ImmutabilityError(
            f"git {' '.join(args)}: {(result.stderr or result.stdout).strip()}"
        )
    return result.stdout


def base_files(base: str) -> dict[str, bytes]:
    """Every file under registry/ in the base revision, by relative path."""
    names = git("ls-tree", "-r", "--name-only", base, "--", "registry/").splitlines()
    files: dict[str, bytes] = {}
    for name in names:
        name = name.strip()
        if not name:
            continue
        result = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{base}:{name}"],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise ImmutabilityError(f"cannot read {name} at {base}")
        files[name] = result.stdout
    return files


def version_directories(files: dict[str, bytes]) -> set[str]:
    directories: set[str] = set()
    for name in files:
        if not name.startswith(REGISTRY_PREFIX):
            continue
        parts = name.split("/")
        if len(parts) >= 4 and parts[2] and parts[3]:
            directories.add("/".join(parts[:3]))
    return directories


def check(base: str) -> list[str]:
    problems: list[str] = []
    base_registry = base_files(base)
    base_index_text = base_registry.get("registry/index.yaml")
    if base_index_text is None:
        return [f"{base}: registry/index.yaml does not exist"]
    base_index = yaml.safe_load(base_index_text.decode()) or {}
    working_index = yaml.safe_load((ROOT / "registry" / "index.yaml").read_text()) or {}
    base_entries = {
        f"{entry.get('module')}@{entry.get('version')}": entry
        for entry in base_index.get("models", [])
    }
    working_entries = {
        f"{entry.get('module')}@{entry.get('version')}": entry
        for entry in working_index.get("models", [])
    }
    for key, base_entry in sorted(base_entries.items()):
        working = working_entries.get(key)
        if working is None:
            problems.append(
                f"{key}: published in {base} but removed from the working index"
            )
            continue
        module = str(base_entry.get("module"))
        version = str(base_entry.get("version"))
        directory = f"registry/{module}/{version}"
        contract = directory in CONTRACT_PROFILE_PACKAGES
        for field in IDENTITY_FIELDS:
            if working.get(field) != base_entry.get(field):
                if field == "checksum" and contract:
                    continue
                problems.append(
                    f"{key}: identity field {field} changed from "
                    f"{base_entry.get(field)!r} to {working.get(field)!r}; "
                    "a published model version is immutable — publish a new version"
                )
        base_in_directory = {
            name: content
            for name, content in base_registry.items()
            if name.startswith(directory + "/")
        }
        if not base_in_directory:
            continue
        working_directory = ROOT / directory
        working_names = (
            {
                f"{directory}/{file.name}"
                for file in working_directory.iterdir()
                if file.is_file()
            }
            if working_directory.is_dir()
            else set()
        )
        for name, content in sorted(base_in_directory.items()):
            file = ROOT / name
            if not file.is_file():
                problems.append(
                    f"{name}: published in {base} but missing; a published version is immutable"
                )
                continue
            if file.read_bytes() != content and not contract:
                base_hash = hashlib.sha3_256(content).hexdigest()
                working_hash = hashlib.sha3_256(file.read_bytes()).hexdigest()
                problems.append(
                    f"{name}: published bytes changed (sha3-256 {base_hash[:16]}… -> "
                    f"{working_hash[:16]}…); publish a new version directory instead"
                )
        if not contract:
            for name in sorted(working_names - set(base_in_directory)):
                problems.append(
                    f"{name}: added to a published version directory; "
                    "publish a new version directory instead"
                )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base",
        default="HEAD",
        help="the base git revision to compare against (default: HEAD)",
    )
    args = parser.parse_args(argv)
    try:
        problems = check(args.base)
    except ImmutabilityError as error:
        print(f"immutability: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print("FAIL", problem)
    if problems:
        print(
            "published registry versions are immutable; add a new version "
            "directory instead of editing a published one"
        )
        return 1
    print(f"published registry versions are immutable against {args.base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
