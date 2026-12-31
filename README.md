# selagraph-models

The Selagraph standard model library. It carries the domain models the
Selagraph specifications name — `iso-standard`, `relaton`, `glossarist`,
`pubid`, `units` (the `unitsml` family), `edoxen` and `cham` — as LML model
files with namespace IRIs (`https://www.selagraph.org/ns/<family>#`), classes,
attributes, enums, key-value mappings, regions (localized delegated titles),
document-profile class title bindings and projection profiles.

It also publishes the canonical LML profile model libraries of the canonical
LML interchange contract (selagraph/selagraph#38): `selm` (the Selagraph
profile, namespace `https://www.selagraph.org/ns/selm#`) and `primmel` (the
Primmel profile, namespace `urn:primmel:vocab:`), each with its canonical LML
`Profile` manifest.

The specifications are in [selagraph/docs](https://github.com/selagraph/docs);
the model library catalogue is Selagraph R5. The models are imported with
`use <module>` (Extension 1).

## Registry layout

The registry layout is the one the engine's registry resolution reads:

```
<registry>/<module>/<version>/model.selm
```

In this repository `<registry>` is [`registry/`](registry/):

```
registry/
  index.yaml
  PROVENANCE.md
  iso-standard/1.0.0/model.selm
  relaton/1.0.0/model.selm
  glossarist/1.0.0/model.selm
  pubid/1.0.0/model.selm
  units/1.0.0/model.selm
  unitsml/1.0.0/model.selm
  edoxen/1.0.0/model.selm
  cham/1.0.0/model.selm
  selm/1.0/model.selm
  selm/1.0/manifest.lml
  primmel/1.0/model.selm
  primmel/1.0/manifest.lml
```

`registry/index.yaml` is the registry index: for each module version it records
the module, the version, the SHA3-256 checksum of the model file (`sha3-256:`
and lowercase hex, the checksum the engine's lockfile uses), the path, the
namespace IRI and a description.

A profile model entry also records `license` and `provenance` and a `profile`
block: the profile `name`, `version`, `namespace` prefix, `uri`, `evaluator`,
the canonical LML `manifest` path, its SHA3-256 `checksum` and the
`constructs` the manifest declares. `registry/PROVENANCE.md` records the
licence and provenance of the profile packages.

The `units` and `unitsml` entries carry the same model bytes. `units` is the
module name the specifications and the sample corpus use (`use units`,
`units.quantity`); `unitsml` registers the same unitsml/unitsdb model under the
family name (`use unitsml`, `unitsml.quantity`). Both models declare the
namespace `unitsml` (`https://www.selagraph.org/ns/unitsml#`).

## Using the registry

Point the engine at the registry directory:

```sh
export SELAGRAPH_REGISTRY=/path/to/selagraph-models/registry
```

A document then imports a model by name and version constraint:

```sel
use relaton@1.0.0

{
type: relaton.bibliographic-item
id: iso712
identifier { docnumber: 712, edition: 2009 }
title: Cereals and cereal products — Determination of moisture content
}
```

`@1` admits every `1.x` version, `@1.0` every `1.0.x` version, and `@1.0.0` is
exact; a `use` with no version resolves the latest version (Extension 1, *The
model registry and the lockfile*). `selagraph lock <document.sel>` writes
`selagraph.lock` next to the document with each model's resolved version,
location and checksum; a later `selagraph check` verifies the checksum before
loading the model (`SG-Model-002` when it differs).

```sh
selagraph check tests/fixtures/relaton.sel
selagraph lock tests/fixtures/relaton.sel
selagraph matrix tests/fixtures/unitsml.sel
```

A document may also import a model file by path, without the registry:

```sel
use relaton from "../registry/relaton/1.0.0/model.selm"
```

## The models

| Model | Namespace | Scope |
|---|---|---|
| iso-standard | `https://www.selagraph.org/ns/iso-standard#` | document, sections, clauses, annexes, terms, requirements; localized regions for delegated titles |
| relaton | `https://www.selagraph.org/ns/relaton#` | bibliographic items, citations, document identifiers, contributors |
| glossarist | `https://www.selagraph.org/ns/glossarist#` | concepts, designations, definitions, sources, relations |
| pubid | `https://www.selagraph.org/ns/pubid#` | identifiers and their flavours (ISO, ISBN) |
| units / unitsml | `https://www.selagraph.org/ns/unitsml#` | quantities, units, dimensions, prefixes, quantity kinds |
| edoxen | `https://www.selagraph.org/ns/edoxen#` | meetings, agendas, minutes, motions, voting, decisions |
| cham | `https://www.selagraph.org/ns/cham#` | Classical Han texts: books, pieces, parts, annotation sections, annotations, references, registries |
| selm | `https://www.selagraph.org/ns/selm#` | the Selagraph canonical LML profile: `Profile` manifest, the Selagraph authoring-lens classes (`ProfileBlock`, `Class`, `ContentModel`, `Param`, `Function`, `Config`, `ConfigOption`, `Meta`, `MetaSlot`, `Shorthand`, `SurfaceMember`) and the shared extension classes (node, slot, region, template, view, rule, assertion, surface, projection, data, security, evaluation, annotation) |
| primmel | `urn:primmel:vocab:` | the Primmel canonical LML profile: `Profile` manifest and the Primmel executable-standard constructs (subject, requirement, limit, conformance-test, verdict, evidence, process, state-machine, form, passport) |

## Canonical LML profile model libraries

Canonical LML (RS 3001 / RS 3010) is the interchange interface between
Selagraph and Primmel. Language-specific constructs are versioned canonical LML
profile models in reserved namespaces — `selm` -> `https://www.selagraph.org/ns/selm#`
and `primmel` -> `urn:primmel:vocab:` — built from standard LML constructs
only; LML core has no language keywords. A profile manifest is a canonical LML
instance of `<prefix>::Profile` with `name`, `version`, `namespace`, `uri`,
`evaluator` and `constructs`:

```lml
lml "1.0"

require "selm/1.0"

selm::Profile "selm" {
  name = "selm"

  version = "1.0"

  namespace = "selm"

  uri = "https://www.selagraph.org/ns/selm#"

  evaluator = "selagraph"

  constructs = ["document", "node", "slot", "region", "profile", "template", "view", "rule", "assertion", "surface", "projection", "data", "security", "evaluation", "annotation"]
}
```

A document declares the profile namespace and requires the profile as
`require "<profile>/<version>"`. `selm` 1.0 and `primmel` 1.0 are the profile
contract version (`1.0`); they are not release version numbers — release
version numbers and the upstream publication of the Primmel package are the
owner's decision. Both packages are immutable per version: their model bytes,
manifest bytes and checksums are pinned in `registry/index.yaml`. The registry
model files are the authoritative canonical LML profile model definitions:
the conformance suite mirrors the same model bytes under `models/selm/1.0/`
and `models/primmel/1.0/`, and the Selagraph engine embeds the same models for
its built-in `use selm` and `use primmel` modules, so the shared interchange
fixtures (`fixtures/interchange/` in selagraph/testsuite) load against the
same classes, fields and enums everywhere.

Every model declares a document profile with projection declarations, so the
projection matrix of a document that imports it (`selagraph matrix`) is
generated from the model's own declarations. `model.describe(<type>)` reports
the classes, slots, constraints and mappings of a model.

Title delegation is data in the model: `iso-standard` declares regions
(`iso-standard.foreword`, `iso-standard.scope`, …) with English and French
titles and binds the section classes to their regions in its profile; a
heading of `iso-standard.section.foreword` with no literal title takes the
title of its region in the document's locale, and `title-from` names a region
explicitly.

## Tests and fixtures

`tests/fixtures/*.sel` are documents that import each model through the
registry with `use <module>@<version>` and fill or validate a sample of the
domain; `tests/fixtures/selm.sel` and `tests/fixtures/primmel.sel` are the
examples for the two profile models. `tests/fixtures/*.lml` are canonical LML
profile documents (the `selm`, `primmel`, `selm-extensions` and mixed-profile
examples), mirroring the shared interchange fixtures of the conformance suite.
`tests/verify_registry.py` verifies:

* every index entry matches the SHA3-256 checksum of its model file, and
  every model file is indexed;
* every profile entry carries `license`, `provenance` and a `profile` block,
  its model and manifest are canonical LML fixed points, the manifest checksum
  matches, the manifest is a `<prefix>::Profile` instance whose name, version,
  namespace, uri, evaluator and constructs agree with the reserved namespace
  table and the model's `ConstructKind` enum, and every `manifest.lml` under
  `registry/` is indexed;
* every fixture imports an indexed module version; every canonical LML
  document under `tests/fixtures/` is a canonical fixed point, declares the
  namespace and requires the profile it uses, and uses only classes and
  attributes its profile models declare;
* with a `selagraph` engine binary: `selagraph check` accepts each fixture
  with `SELAGRAPH_REGISTRY` set; `selagraph matrix` reports the model's
  projection declarations (a profile model declares no projections of its
  own, so its matrix may be empty); `selagraph lock` records the resolved
  version, location and checksum; the lockfile alone resolves the model
  without the registry; and a tampered model is reported as `SG-Model-002`
  and is not loaded.

```sh
pip install pyyaml
python3 tests/verify_registry.py --cli /path/to/selagraph
python3 -m unittest discover -s tests -p "test_*.py"
```

`tests/canonical_lml.py` implements the canonical LML parser, renderer and
profile manifest checks (the same implementation as the testsuite gate) and
`tests/test_canonical_lml.py` exercises the canonical form, the profile
manifest diagnostics (`SG-Profile-001` malformed manifest, `SG-Profile-002`
version mismatch), the profile model packages and the registry integrity
(including tamper detection). Continuous integration runs both.

## Adding a model or profile model package

1. Add a new version directory `<module>/<version>/model.selm`; never edit a
   published version in place — a published model version is immutable.
2. A profile model package uses standard LML constructs only, in a reserved
   namespace (`selm` -> `https://www.selagraph.org/ns/selm#`, `primmel` ->
   `urn:primmel:vocab:`), declaring the `Profile` class with `name`, `version`,
   `namespace`, `uri`, `evaluator` and `constructs` attributes and a
   `ConstructKind` enum, and publishes `<module>/<version>/manifest.lml`, a
   canonical LML instance of `<prefix>::Profile`.
3. Add the entry to `registry/index.yaml` with `license`, `provenance` and the
   `profile` block (`manifest` path, checksum, constructs); compute the
   SHA3-256 checksums from the final file bytes.
4. Add an example document under `tests/fixtures/` and run
   `python3 tests/verify_registry.py` and the unit tests.
5. Profile contract versions (`1.0`) and namespace reservations are fixed by
   the canonical LML profile interchange contract; release version numbers,
   edition changes and upstream Primmel publication are the owner's decision.

The conformance suite ([selagraph/testsuite](https://github.com/selagraph/testsuite))
mirrors this registry under `models/` and carries conformance cases that
import the models by path and validate and fill samples of each domain.
