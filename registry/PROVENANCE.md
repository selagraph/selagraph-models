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

## 2027 compliance-kit models

The 2027 compliance-kit models of `selagraph/selagraph` (`compliance-kits/`)
are published as domain packages at version `1.0.0`:

| Module | Kit | Provenance |
|---|---|---|
| `machinery` | `compliance-kits/machinery-2023-1230` | original Selagraph model for the EU Machinery Regulation (EU) 2023/1230 — digital instructions and technical documentation; MIT |
| `dpp` | `compliance-kits/battery-passport-2023-1542` | original Selagraph model for the EU Batteries Regulation (EU) 2023/1542 — the battery passport (DPP), model and individual battery data and dismantling information; MIT |
| `cra` | `compliance-kits/cra-2024-2847` | original Selagraph model for the EU Cyber Resilience Act (EU) 2024/2847 — user information and instructions; MIT |

The model bytes are the kit's `model.selm`. Each index entry records its
`kit` directory and declares the namespace
`https://www.selagraph.org/ns/<module>#`. The models are locked in
`registry/catalogue.yaml` under `compliance_kits.rows`, outside the 27 rows
of R5.

## Metanorma document-profile models

The Metanorma document-profile packages publish the document vocabulary of
the Metanorma flavour scheme as domain models at version `1.0.0`, generated
deterministically by `tools/generate_metanorma_models.py`:

| Module | Namespace | Provenance |
|---|---|---|
| `metanorma` | `https://www.selagraph.org/ns/metanorma#` | the canonical Metanorma document profile — document root, sections and boilerplate subclasses, blocks, inline roles, metadata/bibdata, enums, localized title regions and profile class title bindings; original Selagraph model derived from the Metanorma document models (`metanorma/metanorma`, MIT) |
| `metanorma-iso` | `https://www.selagraph.org/ns/metanorma-iso#` | the Metanorma ISO flavour profile sharing the core vocabulary with ISO namespace, module name and title regions; MIT |
| `metanorma-iho` | `https://www.selagraph.org/ns/metanorma-iho#` | the Metanorma IHO flavour profile sharing the core vocabulary with IHO namespace, module name and title regions; MIT |
| `metanorma-bipm` | `https://www.selagraph.org/ns/metanorma-bipm#` | the Metanorma BIPM flavour profile sharing the core vocabulary with BIPM namespace, module name and title regions; MIT |
| `metanorma-pdfa` | `https://www.selagraph.org/ns/metanorma-pdfa#` | the Metanorma PDF/A flavour profile sharing the core vocabulary with PDF/A namespace, module name and title regions; MIT |
| `metanorma-generic` | `https://www.selagraph.org/ns/metanorma-generic#` | the Metanorma generic flavour profile sharing the core vocabulary with generic namespace, module name and title regions; MIT |

Each model declares the localized title regions for the boilerplate clauses
(foreword, introduction, scope, normative references, terms and definitions,
annex and bibliography) with English and French titles, binds the section
classes to their title regions in its `profile` block, and declares the
projection profile of the Metanorma flavour. The models are original
Selagraph models of the Metanorma document profile vocabulary; the flavour
modules share the core vocabulary with flavour-specific namespaces, module
names and title regions.

## MXG configuration and projection model

The `mxg` package is the Selagraph-importable model of the MXG configuration
and projection language, version `1.0.0`:

- **Package**: `registry/mxg/1.0.0/model.selm`.
- **Namespace**: `mxg` -> `https://www.selagraph.org/ns/mxg#`.
- **Root class**: `Config.File` (type value `mxg.config.file`), with the
  nested `Config.DataSource`, `Config.Component`, `Config.Expansion`,
  `Config.Model`, `Config.Process`, `Config.Output`, `Config.View`,
  `Config.Layout`, `Config.Profile`, `Config.Site` and `Config.Redirect`
  classes and the `Projection.Definition`, `Projection.Query`,
  `Projection.Compose`, `Projection.TransformDeclaration`,
  `Projection.Parameter`, `Projection.Predicate`,
  `Projection.ProfileBinding`, `Projection.Emit` and `Projection.Fidelity`
  classes, their attributes, defaults, patterns and `key_value` mappings.
- **Source**: the `NextGraph::Config::*` and `NextGraph::Projection::*` LML
  models generated by the NextGraph LML schema generator
  (`metanorma/next-graph`, `generated/schema/lml/config/*.lml` and
  `generated/schema/lml/projection/*.lml`; MIT).
- **Generation**: `tools/generate_mxg_model.py`; the generator is
  deterministic, reads the LML source files with the standard library only,
  and writes byte-identical output (`--check` verifies the checked-in model).
  The LML class paths are spelled with a dot in the Selagraph model
  (`Config::File` -> `Config.File`, type value `mxg.config.file`).
- **Licence**: MIT.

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
- **Acyclic constraint**: `Class` declares `acyclic` (`String`, cardinality
  `0..n`) — the reference slots whose chains the class forbids to cycle
  (Edition 1.0; Extension 1, *Constraints*; Extension 12, *The Selagraph
  profile model*). The native declaration is `acyclic: [<slot>, …]` in a
  profile class block.
- **Provenance**: original model of the Selagraph project, written for the
  canonical LML interchange contract (selagraph/selagraph#38,
  selagraph/selagraph-models#5); it uses standard LML constructs only and
  declares `Profile` plus the Selagraph extension classes. The 1.0 model was
  corrected in place for the `acyclic` attribute; its checksum and the
  transparency record follow (the contract version is `1.0`, not a release
  version).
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
place. The one contract correction is `registry/selm/1.0`: while the contract
version is `1.0`, the Selagraph-owned profile model is corrected in place when
the Edition 1.0 contract specifies an attribute the published model lacks
(the `acyclic` attribute of `selm::Class`), and its checksum and transparency
record follow; `tests/check_immutability.py` permits this only for that
package.
