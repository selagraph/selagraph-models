# selagraph-models

The Selagraph standard model library. It carries the domain models the
Selagraph specifications name — the 27 rows of Selagraph R5: `iso-standard`,
`requirement`/`modspec`, `relaton`, `glossarist`, `pubid`, `genericode`,
`math`/`plurimath`, `units`/`unitsml`, `chem`, `date`, `era`, `han`,
`version`, `diagram`, `vector`, `raster`, `matrix`, `claricle`, `font`, `gml`,
`edoxen`, `annotation`, `cham`, `security`, `collection`, `language`,
`namespace` and `surface` — as LML model files with namespace IRIs
(`https://www.selagraph.org/ns/<family>#`), classes, attributes, enums,
key-value mappings, regions (localized delegated titles), document-profile
class title bindings and projection profiles.

It also publishes the canonical LML profile model libraries of the canonical
LML interchange contract (selagraph/selagraph#38): `selm` (the Selagraph
profile, namespace `https://www.selagraph.org/ns/selm#`) and `primmel` (the
Primmel profile, namespace `urn:primmel:vocab:`), each with its canonical LML
`Profile` manifest.

The 2027 compliance kits of [selagraph/selagraph](https://github.com/selagraph/selagraph)
(`compliance-kits/`) contribute three domain models published outside the 27
rows of R5: `machinery` (EU Machinery Regulation (EU) 2023/1230), `dpp` (EU
Batteries Regulation (EU) 2023/1542 battery passport) and `cra` (EU Cyber
Resilience Act (EU) 2024/2847). They are published as registry packages at
`1.0.0` with the namespace `https://www.selagraph.org/ns/<module>#` and the
kit's projection profile (`html`, `pdf`, `json`, `jsonld`).

`registry/catalogue.yaml` is the catalogue lock: the 27 rows of Selagraph R5
(`rows`) and the 2027 compliance-kit rows (`compliance_kits.rows`), with the
module(s) that publish each row and the root classes they declare.
`registry/transparency.yaml` is the SHA3-256 hash-chained transparency record
of every published model version. The gates are `tests/verify_registry.py`,
`tests/check_immutability.py` and `tools/transparency.py`; see
[`CONTRIBUTING.md`](CONTRIBUTING.md) and [`RELEASING.md`](RELEASING.md).

The specifications are in [selagraph/docs](https://github.com/selagraph/docs);
the model library catalogue is Selagraph R5. The models are imported with
`use <module>` (Extension 1). The local/default/remote registry lookup design
is in [`docs/registry-lookup.md`](docs/registry-lookup.md).

## Registry layout

The registry layout is the one the engine's registry resolution reads:

```
<registry>/<module>/<version>/model.selm
```

In this repository `<registry>` is [`registry/`](registry/):

```
registry/
  index.yaml            the registry index (checksums, namespaces, roots, licence, provenance)
  catalogue.yaml        the catalogue lock (27 R5 rows + 3 compliance-kit rows)
  transparency.yaml     the hash-chained transparency record
  PROVENANCE.md
  iso-standard/1.0.0/model.selm
  metanorma/1.0.0/model.selm        (Metanorma document profile)
  metanorma-iso/1.0.0/model.selm    (Metanorma ISO flavour)
  metanorma-iho/1.0.0/model.selm    (Metanorma IHO flavour)
  metanorma-bipm/1.0.0/model.selm   (Metanorma BIPM flavour)
  metanorma-pdfa/1.0.0/model.selm   (Metanorma PDF/A flavour)
  metanorma-generic/1.0.0/model.selm (Metanorma generic flavour)
  mxg/1.0.0/model.selm              (MXG configuration and projection model)
  requirement/1.0.0/model.selm
  modspec/1.0.0/model.selm            (alias of requirement)
  relaton/1.0.0/model.selm
  glossarist/1.0.0/model.selm
  pubid/1.0.0/model.selm
  genericode/1.0.0/model.selm
  math/1.0.0/model.selm
  plurimath/1.0.0/model.selm          (alias of math)
  units/1.0.0/model.selm
  unitsml/1.0.0/model.selm            (alias of units)
  chem/1.0.0/model.selm
  date/1.0.0/model.selm
  era/1.0.0/model.selm
  han/1.0.0/model.selm
  version/1.0.0/model.selm
  diagram/1.0.0/model.selm
  vector/1.0.0/model.selm
  raster/1.0.0/model.selm
  matrix/1.0.0/model.selm
  claricle/1.0.0/model.selm
  font/1.0.0/model.selm
  gml/1.0.0/model.selm
  edoxen/1.0.0/model.selm
  annotation/1.0.0/model.selm
  cham/1.0.0/model.selm
  security/1.0.0/model.selm
  collection/1.0.0/model.selm
  language/1.0.0/model.selm
  namespace/1.0.0/model.selm
  surface/1.0.0/model.selm
  selm/1.0/model.selm
  selm/1.0/manifest.lml
  primmel/1.0/model.selm
  primmel/1.0/manifest.lml
  machinery/1.0.0/model.selm       (2027 compliance kit)
  dpp/1.0.0/model.selm             (2027 compliance kit)
  cra/1.0.0/model.selm             (2027 compliance kit)
```

`registry/index.yaml` is the registry index: for each module version it records
the module, the version, the SHA3-256 checksum of the model file (`sha3-256:`
and lowercase hex, the checksum the engine's lockfile uses), the path, the
namespace IRI, a description, `root_classes`, `license`, `provenance` and,
for a family alias, `alias_of`. A compliance-kit entry also records the `kit`
directory of `selagraph/selagraph` it was published from.

A profile model entry also records a `profile` block: the profile `name`,
`version`, `namespace` prefix, `uri`, `evaluator`, the canonical LML
`manifest` path, its SHA3-256 `checksum` and the `constructs` the manifest
declares. `registry/PROVENANCE.md` records the licence and provenance of every
package.

A family alias (`modspec` -> `requirement`, `plurimath` -> `math`, `unitsml`
-> `units`) registers the canonical model's bytes unchanged under the family
name: the alias entry and the canonical entry have the same checksum and
namespace. `units` is the module name the specifications and the sample corpus
use (`use units`, `units.quantity`); `unitsml` registers the same unitsml/unitsdb
model under the family name (`use unitsml`, `unitsml.quantity`). Both declare
the namespace `unitsml` (`https://www.selagraph.org/ns/unitsml#`).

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
| metanorma | `https://www.selagraph.org/ns/metanorma#` | the canonical Metanorma document profile: document, section and boilerplate subclasses, blocks, inline roles, metadata/bibdata, enums, localized title regions and profile class title bindings |
| metanorma-iso, metanorma-iho, metanorma-bipm, metanorma-pdfa, metanorma-generic | `https://www.selagraph.org/ns/<flavour>#` | the Metanorma flavour document profiles: the core Metanorma document vocabulary with flavour-specific namespace, module name and localized title regions |
| mxg | `https://www.selagraph.org/ns/mxg#` | the MXG configuration and projection model: `Config.File` root and the nested data source, component, expansion, model, process, output, view, layout, profile, site, redirect and projection classes, attributes and key mappings (generated from the NextGraph LML schemas) |
| requirement / modspec | `https://www.selagraph.org/ns/requirement#` | requirements, obligations, verifications and conformance tests |
| relaton | `https://www.selagraph.org/ns/relaton#` | bibliographic items, citations, document identifiers, contributors |
| glossarist | `https://www.selagraph.org/ns/glossarist#` | concepts, designations, definitions, sources, relations |
| pubid | `https://www.selagraph.org/ns/pubid#` | identifiers and their flavours (ISO, ISBN) |
| genericode | `https://www.selagraph.org/ns/genericode#` | code lists, entries and columns |
| math / plurimath | `https://www.selagraph.org/ns/math#` | formulas, their surfaces and targets, formula trees |
| units / unitsml | `https://www.selagraph.org/ns/unitsml#` | quantities, units, dimensions, prefixes, quantity kinds |
| chem | `https://www.selagraph.org/ns/chem#` | substances, formulas and reactions (asciichem, chemicalml, chemomer) |
| date / era / han | `https://www.selagraph.org/ns/{date,era,han}#` | ISO 8601 dates, eras and Han-era dates |
| version | `https://www.selagraph.org/ns/version#` | versions and declarative version schemes |
| diagram | `https://www.selagraph.org/ns/diagram#` | diagrams, nodes and edges (Mermaid, PlantUML) |
| vector | `https://www.selagraph.org/ns/vector#` | vector graphics, shapes and paths |
| raster | `https://www.selagraph.org/ns/raster#` | raster images |
| matrix | `https://www.selagraph.org/ns/matrix#` | matrix symbols and QR codes |
| claricle | `https://www.selagraph.org/ns/claricle#` | the visual hub: visual values and lenses |
| font | `https://www.selagraph.org/ns/font#` | fonts, font formulas and metrics as output directives |
| gml | `https://www.selagraph.org/ns/gml#` | geospatial features and geometries |
| edoxen | `https://www.selagraph.org/ns/edoxen#` | meetings, agendas, minutes, motions, voting, decisions |
| annotation | `https://www.selagraph.org/ns/annotation#` | the base annotation model: annotations, texts, markers, entries, registries, hierarchies |
| cham | `https://www.selagraph.org/ns/cham#` | Classical Han texts: books, pieces, parts, annotation sections, annotations, references, registries |
| security | `https://www.selagraph.org/ns/security#` | classification, protected and stored content, chain anchors, policy, escrow |
| collection | `https://www.selagraph.org/ns/collection#` | multi-document collections, members and cross-document references |
| language | `https://www.selagraph.org/ns/language#` | language and script codes, conversion systems, localized strings |
| namespace | `https://www.selagraph.org/ns/namespace#` | namespaces, prefixes, terms and alignments |
| surface | `https://www.selagraph.org/ns/surface#` | surfaces (parse/render) and data blocks |
| machinery | `https://www.selagraph.org/ns/machinery#` | 2027 compliance kit, EU Machinery Regulation (EU) 2023/1230: digital instruction sets, instruction items and technical documentation |
| dpp | `https://www.selagraph.org/ns/dpp#` | 2027 compliance kit, EU Batteries Regulation (EU) 2023/1542: the battery passport, model and individual battery data, dismantling information |
| cra | `https://www.selagraph.org/ns/cra#` | 2027 compliance kit, EU Cyber Resilience Act (EU) 2024/2847: user information and instructions |
| selm | `https://www.selagraph.org/ns/selm#` | the Selagraph canonical LML profile: `Profile` manifest, the Selagraph authoring-lens classes (`ProfileBlock`, `Class` — with the `acyclic` reference-slot constraint —, `ContentModel`, `Param`, `Function`, `Config`, `ConfigOption`, `Meta`, `MetaSlot`, `Shorthand`, `SurfaceMember`) and the shared extension classes (node, slot, region, template, view, rule, assertion, surface, projection, data, security, evaluation, annotation) |
| primmel | `urn:primmel:vocab:` | the Primmel canonical LML profile: `Profile` manifest and the Primmel executable-standard constructs (subject, requirement, limit, conformance-test, verdict, evidence, process, state-machine, form, passport) |

Every model declares its namespace and prefix, its classes with their slots and
constraints, its key-value mappings and a `profile` block of projection
declarations (Selagraph R4). `registry/catalogue.yaml` maps each of the 27 R5
rows to its module(s) and root classes; the domains follow the specification
rows cited there (Extension 9 for the domain models, Extension 6 for formulas
and versions, Extension 8 for annotation, Extension 7 for security, Extension
11 for collection, Extension 2 for surfaces, Extension 3 for fonts, Extension 1
for namespaces). The three 2027 compliance-kit models are not R5 rows: they
are locked in `compliance_kits.rows`, one row per kit, naming the kit in
`selagraph/selagraph`, the instrument, the registry module and its root
classes.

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
owner's decision. Model bytes, manifest bytes and checksums are pinned in
`registry/index.yaml`. `primmel` 1.0 is published as pinned and stays
immutable per version. `selm` 1.0 is the profile contract package: while the
contract version is `1.0`, the model is corrected in place when the Edition
1.0 contract specifies an attribute the published model lacks (its model
bytes and checksum follow, and the transparency record is regenerated);
`tests/check_immutability.py` allows this only for `registry/selm/1.0`, and
every other published version remains immutable. The registry model files are
the authoritative canonical LML profile model definitions: the conformance
suite mirrors the same model bytes under `models/selm/1.0/` and
`models/primmel/1.0/`, and the Selagraph engine embeds the same models for its
built-in `use selm` and `use primmel` modules, so the shared interchange
fixtures (`fixtures/interchange/` in selagraph/testsuite) load against the
same classes, fields and enums everywhere.

The `selm` profile model declares the `acyclic` attribute of `Class` (Edition
1.0; Extension 1, *Constraints*; Extension 12, *The Selagraph profile model*):
the reference slots whose chains the class forbids to cycle. Its native
declaration is `acyclic: [<slot>, …]` in a profile class block; a name that is
not a slot of the class is `SG-Model-004`, and a reference chain that revisits
a node by following an acyclic slot is `SG-Ref-002`. `tests/fixtures/selm.sel`
fills a `selm.class` with `acyclic: [broader]`.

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
examples for the two profile models. `machinery.sel`, `dpp.sel` and `cra.sel`
exercise the 2027 compliance-kit models. `primmel.sel` fills the manifest
(`primmel.profile`) and the preserved `primmel.subject` class: an executable
Primmel construct (`requirement`, `limit`, `conformance-test`, …) is preserved
and delegated with `SG-Profile-004`, so `selagraph check` reports it and exits
non-zero by design (Extension 12). `cham.sel` declares the kinds its
annotations use in its `cham.registry` node. `tests/fixtures/*.lml` are
canonical LML profile documents (the `selm`, `primmel`, `selm-extensions` and
mixed-profile examples), mirroring the shared interchange fixtures of the
conformance suite.
`tests/verify_registry.py` verifies:

* every index entry matches the SHA3-256 checksum of its model file, and
  every model file is indexed;
* every domain entry carries `license`, `provenance` and `root_classes`, its
  `.selm` model declares the namespace URI the index gives it, every root
  class it lists and at least one projection declaration; an alias entry
  (`alias_of`) carries the same checksum, bytes and namespace as its canonical
  entry;
* every profile entry carries `license`, `provenance` and a `profile` block,
  its model and manifest are canonical LML fixed points, the manifest checksum
  matches, the manifest is a `<prefix>::Profile` instance whose name, version,
  namespace, uri, evaluator and constructs agree with the reserved namespace
  table and the model's `ConstructKind` enum, and every `manifest.lml` under
  `registry/` is indexed;
* the catalogue lock (`registry/catalogue.yaml`) has all 27 rows of R5 and the
  compliance-kit rows of `compliance_kits` (3 rows; 34 published domain
  modules in all), each row names indexed module(s) and declares its root
  classes, every R5 root class is declared, aliased or noted, every
  compliance row names its `kit`, `instrument` and `scope` and matches the
  index `kit` of its module, and every published domain module is referenced
  by a row;
* the transparency record (`registry/transparency.yaml`) is a valid SHA3-256
  hash chain (genesis, `prev`, `record_hash`, `head`) that matches the index
  exactly;
* every fixture imports an indexed module version and every registry entry is
  exercised by a fixture; every canonical LML document under `tests/fixtures/`
  is a canonical fixed point, declares the namespace and requires the profile
  it uses, and uses only classes and attributes its profile models declare;
* with a `selagraph` engine binary: `selagraph check` accepts each fixture
  with `SELAGRAPH_REGISTRY` set; `selagraph matrix` reports the model's
  projection declarations (a profile model declares no projections of its
  own, so its matrix may be empty); `selagraph lock` records the resolved
  version, location and checksum; the lockfile alone resolves the model
  without the registry; and a tampered model is reported as `SG-Model-002`
  and is not loaded. The suite has been run against engine 0.0.21 (36
  fixtures, 73 engine checks, 0 problems).

```sh
pip install pyyaml
python3 tests/verify_registry.py --cli /path/to/selagraph
python3 tools/transparency.py verify
python3 -m unittest discover -s tests -p "test_*.py"
python3 tests/check_immutability.py --base origin/main
```

`tests/canonical_lml.py` implements the canonical LML parser, renderer and
profile manifest checks (the same implementation as the testsuite gate) and
`tests/test_canonical_lml.py` exercises the canonical form, the profile
manifest diagnostics (`SG-Profile-001` malformed manifest, `SG-Profile-002`
version mismatch), the profile model packages (including the `acyclic`
attribute of `selm::Class`), the R5 catalogue lock and the compliance-kit
rows, the compliance-kit models, the alias packages, the transparency chain
and the registry integrity (including tamper detection).
`tests/check_immutability.py` enforces the immutable published-version policy
against the pull request base commit; the `registry/selm/1.0` profile contract
package is the one documented exception (the contract model is corrected in
place while the contract version is 1.0, and its checksum follows).
`tools/transparency.py` generates and verifies the transparency record and
can verify an optional OpenSSL signature over it. Continuous integration runs
all of these on every pull request; `.github/workflows/tag.yml` re-verifies a
`registry-v*` release tag.

## Adding a model or profile model package

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the contribution process and
[`RELEASING.md`](RELEASING.md) for the immutable-version and tag-release
policy. In short: never edit a published version (the `selm` 1.0 profile
contract model is the one documented contract correction); add
`<module>/<version>/model.selm`, a fixture under `tests/fixtures/`, the index
entry with checksum/licence/provenance/root classes, the R5 catalogue row if
it is an R5 domain model or a `compliance_kits.rows` row if it is a
compliance-kit model, and regenerate `registry/transparency.yaml`.

The conformance suite ([selagraph/testsuite](https://github.com/selagraph/testsuite))
mirrors this registry under `models/` and carries conformance cases that
import the models by path and validate and fill samples of each domain.
