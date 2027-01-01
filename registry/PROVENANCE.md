# Model registry — licence and provenance

This file records the licence and provenance of the model packages in this
registry. Every entry of `registry/index.yaml` for a profile model carries the
same facts in its `license`, `provenance` and `profile` fields; every standard
library entry carries `license` and `provenance` too. `tests/verify_registry.py`
verifies both.

## The standard model library — R5 catalogue models

The domain models of the standard model library are original Selagraph models
authored for `selagraph/selagraph-models` from the Selagraph R5 catalogue
(`selagraph/docs`, *Selagraph R5: Model library catalogue*) and the
specification documents of the series that R5 names for each row. They are
licensed MIT (Ribose Inc., this repository's `LICENSE`). The R5 catalogue
lock (`registry/catalogue.yaml`) records, for every row of R5, the model
names, the registry module(s) that publish it, the specification document,
the R5 root classes and the root classes the published model declares.

| Module | R5 row(s) | Provenance |
|---|---|---|
| `iso-standard`, `relaton`, `glossarist`, `pubid`, `units`, `unitsml`, `edoxen`, `cham` | existing standard library | original models of this repository; MIT |
| `requirement`, `modspec` (alias of `requirement`) | requirement, modspec | original model from R5 + Extension 9, *Requirements and conformance tests*; MIT |
| `genericode` | genericode | original model from R5 + Extension 9, *Code lists and symbol sort*; MIT |
| `math`, `plurimath` (alias of `math`) | math (plurimath), math | original model from R5 + Extension 6, *Formulas*, and Extension 9, *Mathematics*; MIT |
| `chem` | chem (asciichem, chemicalml, chemomer) | original model from R5 + Extension 9, *Chemistry*; MIT |
| `date`, `era`, `han` | date, era, han | original models from R5 + Extension 9, *Dates and calendars*, and Extension 6, *Dates, intervals and eras*; MIT |
| `version` | version (versionian) | original model from R5 + Extension 6, *Versions*, and Extension 9, *Versions*; MIT |
| `diagram`, `vector`, `raster`, `matrix`, `claricle` | visual models | original models from R5 + Extension 9, *Visual semantics*; MIT |
| `font`, `gml` | font (fontist, fontisan), gml (ogc-gml) | original models from R5 + Extension 9, *Fonts and geospatial features*, and Extension 3, *Fonts*; MIT |
| `annotation` | annotation | original base annotation model from R5 + Extension 8, *The base annotation model* (the `cham` model is its CHAM profile); MIT |
| `security`, `collection`, `language`, `namespace`, `surface` | security (enprot), collection, language, namespace, surface | original models from R5 + Extension 7, *Security*, Extension 11, *Collections*, Extension 6, *Transliteration*, Extension 1, *Namespace alignment*, Extension 2, *Surfaces and data*; MIT |

Family aliases (`modspec` -> `requirement`, `plurimath` -> `math`,
`unitsml` -> `units`) register the canonical model's bytes unchanged under
the family name; they are not separate models.

## Profile model libraries — licence and provenance

This section records the licence and provenance of the canonical LML profile
model packages in this registry.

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
