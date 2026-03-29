# generate_llmstxt.py
# Usage: python generate_llmstxt.py your_package 1.8.0 ./docs/output
# Requires: pip install griffe


import argparse
import json
import sys
from pathlib import Path

import griffe


def _clean_object(obj) -> dict | None:
    """
    Recursively extract only the fields an LLM agent actually needs.
    Strips source locations, decorators, and other griffe internals
    that add noise without adding value for API consumption.
    """
    # Skip private symbols and re-exported aliases from other packages
    if obj.name.startswith("_"):
        return None
    if obj.is_alias and not obj.is_exported:
        return None

    entry = {
        "name": obj.name,
        "path": obj.path,
        "kind": obj.kind.value,  # "function", "class", "module", "attribute"
        "docstring": obj.docstring.value.strip() if obj.docstring else None,
    }

    # Signature: only meaningful for functions
    if obj.is_function:
        try:
            params = []
            for param in obj.parameters:
                p = {"name": param.name}
                if param.annotation:
                    p["type"] = str(param.annotation)
                if param.default:
                    p["default"] = str(param.default)
                params.append(p)
            entry["parameters"] = params
        except Exception:
            entry["parameters"] = None

        entry["returns"] = str(obj.returns) if obj.returns else None

    # Recurse into classes and modules
    if hasattr(obj, "members") and obj.members:
        members = {}
        for name, member in obj.members.items():
            cleaned = _clean_object(member)
            if cleaned is not None:
                members[name] = cleaned
        if members:
            entry["members"] = members

    return entry


def cmd_generate(args):
    package_name = args.package
    out_root = Path(args.out)

    # Load via griffe — static AST analysis, no import needed
    print(f"Loading {package_name} via griffe...")
    try:
        loader = griffe.GriffeLoader()
        package = loader.load(package_name)
    except Exception as e:
        print(f"Error: could not load '{package_name}': {e}", file=sys.stderr)
        sys.exit(1)

    # Resolve version — prefer explicit flag, fall back to importlib
    version = args.version
    if not version:
        try:
            from importlib.metadata import PackageNotFoundError
            from importlib.metadata import version as pkg_version

            version = pkg_version(package_name)
        except PackageNotFoundError:
            print(
                f"Warning: could not detect installed version of '{package_name}'. "
                "Pass --version explicitly.",
                file=sys.stderr,
            )
            version = "unknown"

    print(f"Detected version: {version}")

    artifact = {
        "package": package_name,
        "version": version,
        "api": _clean_object(package),
    }

    # Write to {out}/{package}/{version}.json
    out_dir = out_root / package_name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{version}.json"
    out_file.write_text(json.dumps(artifact, indent=2))

    print(f"Written to {out_file}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llmscribe",
        description="Generate structured API reference artifacts for LLM agents.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Generate an artifact for a Python package.")
    gen.add_argument(
        "package", help="Package name to inscribe (must be installed in current env)."
    )
    gen.add_argument(
        "--out", default="./artifacts", help="Output directory (default: ./artifacts)."
    )
    gen.add_argument(
        "--version",
        default=None,
        help="Override version string (default: auto-detected).",
    )
    gen.set_defaults(func=cmd_generate)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)
