# selagraph-models

The Selagraph standard model library. It carries the domain models the
Selagraph specifications name — `iso-standard`, `relaton`, `glossarist`,
`pubid`, `units` (the `unitsml` family), `edoxen` and `cham` — as LML model
files with namespace IRIs (`https://www.selagraph.org/ns/<family>#`), classes,
attributes, enums, key-value mappings, regions (localized delegated titles),
document-profile class title bindings and projection profiles.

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
  iso-standard/1.0.0/model.selm
  relaton/1.0.0/model.selm
  glossarist/1.0.0/model.selm
  pubid/1.0.0/model.selm
  units/1.0.0/model.selm
  unitsml/1.0.0/model.selm
  edoxen/1.0.0/model.selm
  cham/1.0.0/model.selm
```

`registry/index.yaml` is the registry index: for each module version it records
the module, the version, the SHA3-256 checksum of the model file (`sha3-256:`
and lowercase hex, the checksum the engine's lockfile uses), the path, the
namespace IRI and a description.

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
domain. `tests/verify_registry.py` verifies:

* every index entry matches the SHA3-256 checksum of its model file, and
  every model file is indexed;
* every fixture imports an indexed module version;
* with a `selagraph` engine binary: `selagraph check` accepts each fixture
  with `SELAGRAPH_REGISTRY` set; `selagraph matrix` reports the model's
  projection declarations; `selagraph lock` records the resolved version,
  location and checksum; the lockfile alone resolves the model without the
  registry; and a tampered model is reported as `SG-Model-002` and is not
  loaded.

```sh
pip install pyyaml
python3 tests/verify_registry.py --cli /path/to/selagraph
```

The conformance suite ([selagraph/testsuite](https://github.com/selagraph/testsuite))
mirrors this registry under `models/` and carries conformance cases that
import the models by path and validate and fill samples of each domain.
