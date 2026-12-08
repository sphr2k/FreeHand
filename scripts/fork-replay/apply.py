"""Replay the complete fork onto a checkout, refusing ambiguous or changed anchors."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import sys


class ReplayError(Exception):
    pass


def boundaries(source: str) -> set[int]:
    """Return source offsets of module statements and direct class members, including decorators."""
    lines = source.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    nodes = ast.parse(source).body
    result = {0, len(source)}
    for node in nodes:
        for item in [node, *(node.body if isinstance(node, ast.ClassDef) else [])]:
            line = min([d.lineno for d in getattr(item, "decorator_list", [])] + [item.lineno])
            result.add(offsets[line - 1])
    return result


def apply_python(source: str, operations: list[dict], path: str) -> str:
    for number, operation in enumerate(operations, 1):
        before, after = operation["before"], operation["after"]
        allowed = boundaries(source)
        candidates = []
        pos = source.find(before)
        while pos >= 0:
            if pos in allowed and pos + len(before) in allowed:
                candidates.append(pos)
            pos = source.find(before, pos + 1)
        if len(candidates) != 1:
            raise ReplayError(f"{path}: AST anchor {number} matched {len(candidates)} times; no files written")
        pos = candidates[0]
        source = source[:pos] + after + source[pos + len(before):]
        try:
            ast.parse(source, filename=path)
        except SyntaxError as exc:
            raise ReplayError(f"{path}: AST anchor {number} produces invalid Python: {exc}; no files written") from exc
    return source


def apply(root: Path, manifest: dict, *, check: bool = False) -> list[str]:
    root = root.resolve()
    staged = []
    for entry in manifest["files"]:
        path = (root / entry["path"]).resolve()
        if not path.is_relative_to(root):
            raise ReplayError("A patch path escapes the checkout; no files written")
        try:
            old = path.read_text(encoding="utf-8") if path.exists() else None
            if entry["kind"] == "python":
                if old is None:
                    raise ReplayError(f"{entry['path']}: file not found; no files written")
                new = apply_python(old, entry["operations"], entry["path"])
            else:
                if old != entry["before"]:
                    raise ReplayError(f"{entry['path']}: file differs from baseline; no files written")
                new = entry["after"]
                if path.suffix == ".py":
                    ast.parse(new, filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as exc:
            raise ReplayError(f"{entry['path']}: {exc}; no files written") from exc
        staged.append((path, new))
    if not check:
        for path, new in staged:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new, encoding="utf-8")
    return [str(path.relative_to(root)) for path, _ in staged]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="upstream checkout to patch")
    parser.add_argument("--check", action="store_true", help="validate without writing")
    args = parser.parse_args()
    manifest = json.loads(Path(__file__).with_name("fork-patches.json").read_text(encoding="utf-8"))
    try:
        paths = apply(args.checkout, manifest, check=args.check)
    except ReplayError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"{'Validated' if args.check else 'Patched'} {len(paths)} files (base {manifest['base'][:12]}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
