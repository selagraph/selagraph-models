# Registry lookup: local, default and remote design

## Today

The engine (`selagraph/selagraph-rs`) resolves a registry-style
`use <module>@<constraint>` against a local directory:

```sh
export SELAGRAPH_REGISTRY=/path/to/selagraph-models/registry
selagraph check document.sel
```

and against `selagraph.lock` (module -> resolved version, location, checksum)
when present. `use <module> from "relative/path/model.selm"` bypasses the
registry. Every resolved model's SHA3-256 checksum is verified before it is
loaded; a mismatch is `SG-Model-002`. The layout is
`<registry>/<module>/<version>/model.selm` and the index is
`<registry>/index.yaml`.

## Default and remote lookup (design)

The registry is a static, content-addressed tree, so it can be served over
HTTPS unchanged. The agreed lookup order for an engine that gains remote and
default lookup is:

1. an explicit `from "<path>"` in `use`: a local path, no registry involved;
2. an explicit `--registry <dir>` option or `SELAGRAPH_REGISTRY` directory;
3. the project-local `registry/` directory beside the document, if present;
4. the lockfile: a locked entry resolves its recorded location and checksum
   without any network or directory (locked builds stay offline);
5. the default remote registry: `SELAGRAPH_REGISTRY_URL` if set, otherwise the
   published default base URL of this repository (the registry tree served
   statically, for example the GitHub Pages URL of `selagraph-models`; the
   owner decides and pins the canonical base URL before enabling the default).
   The remote lookup fetches `<base>/index.yaml` (verified against its own
   digest in the fetch metadata or against the lockfile), resolves the version
   constraint, fetches `<base>/<module>/<version>/model.selm`, checks the
   SHA3-256 against the index (and lockfile) and caches it by content address
   (`sha3-256:<hex>`) under the user cache directory.

Rules for the remote path:

- the checksum is always verified before a model is loaded; an index or model
  that does not match is `SG-Model-002`, and the fetch fails closed;
- the lockfile records the resolved version, location and checksum so a later
  build and `selagraph check` need neither network nor registry;
- the transparency record (`registry/transparency.yaml`) is the publication
  ledger a release signs; a remote client MAY verify it when the base serves
  it, but the per-model checksum is the load gate;
- built-in modules continue to resolve before any registry (the engine's
  built-in `use selm`, `use primmel` and registered modules).

## Engine follow-up

The current engine only implements steps 1, 2 and 4 (local directory and
lockfile); its registry resolver reads `SELAGRAPH_REGISTRY` and has no
default or remote fetch. Implementing steps 3 and 5 is an engine change in
`selagraph/selagraph-rs`: add `--registry-url` / `SELAGRAPH_REGISTRY_URL` and
the documented default, fetch the index and model over HTTPS, verify SHA3-256
before load, cache by content address, and keep the lockfile the offline
resolution path. `selagraph lock` already records the fields the remote
lookup needs (`version`, `location`, `checksum`). This repository's
`tests/verify_registry.py` and `registry/index.yaml` are the contract that
engine change resolves against; no model change is required.
