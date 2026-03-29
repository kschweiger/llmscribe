# llmscribe

> Generate structured API reference artifacts for LLM agents — in one command.

`llmscribe` is a minimal CI tool that extracts API documentation from a Python package and writes it as structured JSON. These artifacts are consumed by [`agentome`](https://github.com/kschweiger/agentome), a self-hosted MCP server that serves them to LLM agents — so your agent always has accurate, version-matched documentation for your internal libraries.

```bash
pip install llmscribe
llmscribe generate your-internal-lib --out ./artifacts
```

---

## Why

LLM agents hallucinate when working with internal or private Python libraries because they have no training data on them. The standard fix — dumping docs into context — breaks down quickly: docs go stale, versions diverge across projects, and context windows fill up.

`llmscribe` solves the **generation** side of this:

- Runs in CI alongside your package release
- Extracts signatures, type annotations, and docstrings via static AST analysis (no import required)
- Outputs a clean, versioned JSON artifact per release
- Has exactly one non-stdlib dependency: [`griffe`](https://github.com/mkdocstrings/griffe)

The serving side is handled by [`agentome`](https://github.com/kschweiger/agentome).

---

## Installation

Install into the same environment as the package you want to inscribe:

```bash
pip install llmscribe
```

`griffe` is the only non-stdlib dependency. This is intentional — `llmscribe` is designed to be installed alongside any package without risking dependency conflicts.

---

## Usage

### Basic

```bash
# Version is auto-detected from importlib.metadata
llmscribe generate your-package --out ./artifacts
```

### Override version

```bash
# Useful in monorepos where packages are not formally installed
llmscribe generate your-package --out ./artifacts --version 1.8.0
```

### Output structure

```
artifacts/
└── your-package/
    ├── 1.7.0.json
    ├── 1.8.0.json
    └── 2.0.0.json
```

---

## CI Integration

TODO: Add section

---

## Artifact Format

Each `.json` file contains a cleaned, structured representation of your package's public API — noise from griffe's internals (source positions, decorators, etc.) is stripped. Only what an LLM agent actually needs is kept:

```json
{
  "package": "your-package",
  "version": "1.8.0",
  "api": {
    "name": "your_package",
    "path": "your_package",
    "kind": "module",
    "docstring": "Your internal data pipeline library.",
    "members": {
      "NormalizationPipeline": {
        "name": "NormalizationPipeline",
        "path": "your_package.NormalizationPipeline",
        "kind": "class",
        "docstring": "Chains normalization transformations over a dataset.",
        "members": {
          "run": {
            "name": "run",
            "path": "your_package.NormalizationPipeline.run",
            "kind": "function",
            "docstring": "Execute the pipeline.",
            "parameters": [
              { "name": "data", "type": "pd.DataFrame" },
              { "name": "strict", "type": "bool", "default": "True" }
            ],
            "returns": "pd.DataFrame"
          }
        }
      }
    }
  }
}
```

---

## What Gets Included

| Included | Excluded |
|---|---|
| Public classes and functions | `_private` and `__dunder__` symbols |
| Full docstrings | Source file locations |
| Parameter names, types, defaults | Decorators |
| Return type annotations | Re-exported aliases from other packages |
| Nested class members | Inherited members from external libs |

---

## Limitations

- **C extensions:** griffe can fall back to import-time introspection but coverage may be partial
- **Dynamic APIs:** classes or functions generated at runtime will not be captured by static analysis
- **No prose docs:** `llmscribe` is an API reference tool, not a documentation site generator. For guides and tutorials, see [llms.txt](https://llmstxt.org)

---

## Relation to agentome

```
your CI pipeline                    developer machine
─────────────────────               ──────────────────────────────
llmscribe generate mylib            agentome --artifacts ./artifacts
  └── artifacts/                      └── MCP server
      └── mylib/                          ├── list_packages()
          └── 1.8.0.json                  ├── list_versions("mylib")
                                          ├── get_api("mylib", "1.8.0")
                                          └── get_symbol("mylib", "1.8.0", "MyClass")
```

`llmscribe` and `agentome` are intentionally decoupled — you can generate artifacts with `llmscribe` and serve them with any tool, or point `agentome` at artifacts from a different generator.

---

## Contributing

Issues and PRs welcome. The entire tool is a single script with one dependency — contributions should aim to keep it that way.

## License

MIT
