# Profile model libraries — licence and provenance

This file records the licence and provenance of the canonical LML profile
model packages in this registry. Every entry of `registry/index.yaml` for a
profile model carries the same facts in its `license`, `provenance` and
`profile` fields; `tests/verify_registry.py` verifies them.

## `selm` 1.0 — the Selagraph profile

- **Package**: `registry/selm/1.0/model.selm` and
  `registry/selm/1.0/manifest.lml` (canonical LML).
- **Namespace**: `selm` -> `https://www.selagraph.org/ns/selm#`.
- **Evaluator**: `selagraph`.
- **Constructs**: document, node, slot, region, profile, template, view, rule,
  assertion, surface, projection, data, security, evaluation, annotation.
- **Classes**: the `Profile` manifest, the Selagraph authoring-lens classes
  (`ProfileBlock`, `Class`, `ContentModel`, `Param`, `Function`, `Config`,
  `ConfigOption`, `Meta`, `MetaSlot`, `Shorthand`, `SurfaceMember`) and the
  shared extension classes (`Node`, `Slot`, `Region`, `Template`, `View`,
  `Rule`, `Assertion`, `Surface`, `Projection`, `Data`, `Security`,
  `Evaluation`, `Annotation`).
- **Provenance**: original model of the Selagraph project, written for the
  canonical LML interchange contract (selagraph/selagraph#38,
  selagraph/selagraph-models#5); it uses standard LML constructs only and
  declares `Profile` plus the Selagraph extension classes.
- **Licence**: MIT (Ribose Inc., this repository's `LICENSE`).

## `primmel` 1.0 — the Primmel profile

- **Package**: `registry/primmel/1.0/model.selm` and
  `registry/primmel/1.0/manifest.lml` (canonical LML).
- **Namespace**: `primmel` -> `urn:primmel:vocab:`.
- **Evaluator**: `primmel`.
- **Constructs**: subject, requirement, limit, conformance-test, verdict,
  evidence, process, state-machine, form, passport.
- **Provenance**: a pinned canonical LML transcription of the Primmel
  construct registry (Annex A of the Primmel specification, `primmel/spec`,
  language generation v3) — Copyright Primmel project contributors, MIT
  License. This package is the registry pin for profile `1.0`; the Primmel
  project may publish its own canonical LML profile package upstream, in
  which case this entry is replaced by a pinned reference to that package.
  The owner decides the upstream publication and the release version numbers.
- **Licence**: MIT (this repository, and the Primmel specification whose
  construct registry is transcribed).

## Versioning and immutability

`1.0` is the profile contract version required by the canonical LML profile
interchange contract (documents `require "selm/1.0"` and
`require "primmel/1.0"`). It is not a release number: release version numbers
are the owner's decision. A published model version is immutable — its bytes
and SHA3-256 checksum are pinned by `registry/index.yaml` and its manifest by
`profile.checksum`; a change is a new version directory, never an edit in
place.
