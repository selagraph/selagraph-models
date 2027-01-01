# Contributing to the standard model library

This repository is the registry of the Selagraph standard model library: the
domain models the Selagraph specifications name, in the registry layout the
engine reads (`<module>/<version>/model.selm`), the canonical LML profile model
packages (`selm`, `primmel`), the R5 catalogue lock, the fixtures and the
gates.

## Ground rules

- **A published model version is immutable.** Never edit a file under an
  existing `registry/<module>/<version>/` directory or change the identity
  fields of its `registry/index.yaml` entry (module, version, checksum, path,
  namespace). To change a model, publish a new version directory (normally a
  new `1.x.y` for a domain model) and a new index entry. Description, licence,
  provenance, root classes and other additive metadata may be corrected. The
  one exception is the `registry/selm/1.0` profile contract package: while the
  interchange contract version is `1.0`, the Selagraph-owned profile model may
  be corrected in place when the contract specifies an attribute the published
  model lacks (its checksum, index entry and transparency record follow);
  `tests/check_immutability.py` allows only that package.
- **No side effects.** This is a data repository: the registry does not write
  to itself at runtime. Every generated file is checked in and verified by CI.
- **Licence and provenance.** Every entry carries `license` and `provenance`.
  A model contributed from another source states its origin and licence; do
  not copy text or data whose licence does not allow redistribution under this
  repository's MIT licence.
- **Aliases register identical bytes.** A family name (`unitsml` for `units`,
  `modspec` for `requirement`, `plurimath` for `math`) is an entry with
  `alias_of: <canonical module>` and byte-for-byte the same `model.selm`; it
  never diverges from the canonical model.
- **R5 is the catalogue.** Every row of Selagraph R5 has a row in
  `registry/catalogue.yaml` naming the registry module(s) that publish it and
  the root classes they declare. A new catalogue model adds its row there. A
  domain model published outside R5 — the 2027 compliance-kit models
  (`machinery`, `dpp`, `cra`) — adds a row to `compliance_kits.rows` naming
  its `kit`, `instrument`, `scope`, module(s) and root classes, and its index
  entry carries the same `kit`.
- No commit trailers or co-author attribution; conventional commit messages.

## Adding or changing a model

1. Create `registry/<module>/<version>/model.selm`: the LML `lml "1.0"`
   prologue, a `namespace` block with the family `uri`
   (`https://www.selagraph.org/ns/<family>#`), a `models` block with the
   classes and enums, and a `profile <module>` block with the projection
   declarations the model contributes to the R4 projection matrix. Classes
   that R5 lists as root classes must be declared; attributes that need a key
   mapping declare a `mapping key_value` block.
2. Add a fixture `tests/fixtures/<module>.sel` that imports the module through
   the registry (`use <module>@<version>`) and fills a sample of the domain.
   Every registry entry must be exercised by a fixture.
3. Add the entry to `registry/index.yaml` with `module`, `version`,
   `checksum` (`sha3-256:<hex>` of the final `model.selm` bytes), `path`,
   `namespace`, `description`, `root_classes`, `license`, `provenance`, and
   `alias_of` when it is a family alias (and `kit` for a compliance-kit
   model). Add or update its row in `registry/catalogue.yaml` (root-class
   aliases or notes when an R5 root name maps to a differently named class;
   a `compliance_kits.rows` row for a model published outside R5).
4. Regenerate the transparency record:

   ```sh
   python3 tools/transparency.py generate
   ```

5. Run every gate:

   ```sh
   pip install pyyaml
   python3 tests/verify_registry.py
   python3 tools/transparency.py verify
   python3 -m unittest discover -s tests -p "test_*.py"
   python3 tests/check_immutability.py --base origin/main
   ```

   With an engine binary (optional, exercised in CI when available):

   ```sh
   python3 tests/verify_registry.py --cli /path/to/selagraph
   ```

   `verify_registry.py` checks the checksums, the `.selm` declarations, the
   root classes, the aliases, the R5 catalogue lock and the compliance-kit
   rows, the transparency chain, the fixtures and (with the CLI) the registry
   resolution, lockfile, tamper detection (`SG-Model-002`) and projection
   matrix of every fixture.

## Adding a canonical LML profile model package

Profile packages are the reserved-namespace models of the canonical LML
interchange contract (see the README). They are canonical LML (no Selagraph
extension blocks), carry `manifest.lml` (a canonical LML `<prefix>::Profile`
instance) and a `profile` block in the index entry with `license`,
`provenance`, `manifest`, `checksum` and `constructs`. The profile contract
version (`1.0`) is fixed by the interchange contract; release version numbers
are the owner's decision. While the contract version is `1.0`, the
Selagraph-owned `registry/selm/1.0` model is corrected in place when the
contract specifies an attribute it lacks (as for `selm::Class.acyclic`); the
external `primmel` package is pinned as published.

## Registry contribution terms

A contribution is accepted under the MIT licence of this repository. The
owner reviews every registry change; the gates never bypass the owner's
release decision.
