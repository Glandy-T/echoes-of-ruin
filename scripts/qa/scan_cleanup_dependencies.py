#!/usr/bin/env python3
"""Read-only dependency audit for the Room 1 cleanup.

It deliberately does not delete, move, or rewrite project content.  The
scanner follows literal ``res://`` references in Godot scenes, scripts and
shaders; records constructed resource prefixes separately; and marks a file a
deletion *candidate* only when it is tracked, clean in the worktree, and not
reachable from the supplied roots.  Dynamic prefixes and external references
are reported as review gates, never treated as proof that a file is unused.

Example:
  python scripts/qa/scan_cleanup_dependencies.py --json .cleanup-audit.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import defaultdict, deque
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
RESOURCE = re.compile(r"res://[^\"'\s)\]}]+")
QUOTED_RES_PREFIX = re.compile(r"[\"'](res://[^\"']+?)[\"']")
TEXT_EXTENSIONS = {".gd", ".gdshader", ".gdshaderinc", ".tscn", ".tres", ".res", ".json", ".cfg", ".txt"}
PLAY_ROOTS = (
    "project.godot",
    "scenes/core/title_screen.tscn",
    "scenes/areas/military_facility/cryo_room_4f_01_3d.tscn",
)
REVIEW_ROOTS = (
    "scenes/dev/cryo_4f_camera_compare_v6.tscn",
    "scenes/dev/cryo_handrail_age_v2.tscn",
    "scenes/dev/cryo_building_review_v1.tscn",
)
SCOPES = ("scenes/dev", "scripts/dev", "assets")


def git_bytes(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=REPO)


def git_paths(*args: str) -> set[str]:
    return {x.decode("utf-8", "surrogateescape") for x in git_bytes(*args).split(b"\0") if x}


def dirty_paths() -> set[str]:
    raw = git_bytes("status", "--porcelain=v1", "-z")
    fields = [x.decode("utf-8", "surrogateescape") for x in raw.split(b"\0") if x]
    result: set[str] = set()
    index = 0
    while index < len(fields):
        entry = fields[index]
        # Rename/copy porcelain has the destination in the following field.
        result.add(entry[3:])
        if entry[:1] in {"R", "C"} and index + 1 < len(fields):
            index += 1
            result.add(fields[index])
        index += 1
    return result


def is_text(path: Path) -> bool:
    return path.suffix.lower() in TEXT_EXTENSIONS or path.name == "project.godot"


def resource_to_rel(value: str) -> str:
    return value.removeprefix("res://").replace("/", "\\")


def literal_references(path: Path) -> tuple[set[str], set[str]]:
    """Return existing literal resource paths and non-file/dynamic prefixes."""
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="utf-8", errors="replace")
    literal: set[str] = set()
    unresolved: set[str] = set()
    for match in RESOURCE.finditer(text):
        value = match.group(0).rstrip(".,;\"")
        rel = resource_to_rel(value)
        if (REPO / rel).is_file():
            literal.add(rel.replace("\\", "/"))
        else:
            unresolved.add(value)
    # A quoted resource string with interpolation/concatenation cannot be
    # proven statically. Keep it as a mandatory review prefix.
    for match in QUOTED_RES_PREFIX.finditer(text):
        value = match.group(1)
        if (REPO / resource_to_rel(value)).is_dir() or value.endswith("/"):
            unresolved.add(value)
    return literal, unresolved


def walk_roots(roots: list[str]) -> tuple[set[str], dict[str, list[str]], dict[str, list[str]]]:
    queue = deque(roots)
    visited: set[str] = set()
    edges: dict[str, list[str]] = defaultdict(list)
    unresolved: dict[str, list[str]] = defaultdict(list)
    while queue:
        rel = queue.popleft().replace("\\", "/")
        if rel in visited:
            continue
        visited.add(rel)
        absolute = REPO / rel
        if not absolute.is_file() or not is_text(absolute):
            continue
        refs, dynamic = literal_references(absolute)
        edges[rel] = sorted(refs)
        unresolved[rel] = sorted(dynamic)
        queue.extend(refs - visited)
    return visited, dict(edges), dict(unresolved)


def size_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) if path.is_dir() else path.stat().st_size


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Optional report path; omitted prints JSON only.")
    parser.add_argument("--root", action="append", default=[], help="Extra relative root, repeatable.")
    args = parser.parse_args()

    formal_scenes = [
        path.relative_to(REPO).as_posix()
        for path in (REPO / "scenes").rglob("*.tscn")
        if not path.is_relative_to(REPO / "scenes/dev")
    ]
    roots = list(dict.fromkeys([*PLAY_ROOTS, *formal_scenes, *REVIEW_ROOTS, *args.root]))
    reachable, edges, unresolved = walk_roots(roots)
    tracked = git_paths("ls-files", "-z")
    dirty = dirty_paths()

    # A directory prefix built with string concatenation (for example
    # ``ROOT + \"textures/\" + name``) is not a literal incoming edge for
    # every child.  It is nevertheless a hard protection boundary: none of its
    # descendants may be auto-nominated for deletion.
    dynamic_prefixes = {
        resource_to_rel(value).replace("\\", "/").rstrip("/")
        for values in unresolved.values()
        for value in values
        if value.startswith("res://")
    }

    candidates: list[dict[str, object]] = []
    protected_dirty: list[str] = []
    for scope in SCOPES:
        root = REPO / scope
        if not root.exists():
            continue
        for file in root.rglob("*"):
            # Import metadata and stable UIDs follow their source, not a
            # separate res:// reference. The deletion plan reviews them with
            # their source files.
            if not file.is_file() or file.suffix in {".import", ".uid"}:
                continue
            rel = file.relative_to(REPO).as_posix()
            if rel in reachable:
                continue
            if any(rel == prefix or rel.startswith(prefix + "/") for prefix in dynamic_prefixes):
                protected_dirty.append(rel)
                continue
            if rel not in tracked or rel in dirty:
                protected_dirty.append(rel)
                continue
            candidates.append({"path": rel, "bytes": file.stat().st_size})

    play_files, _, play_unresolved = walk_roots(list(PLAY_ROOTS))
    external_docs = {
        owner: refs for owner, refs in play_unresolved.items()
        if any(ref.startswith("res://docs/") for ref in refs)
    }
    report = {
        "mode": "read-only; no delete or move operation exists in this script",
        "roots": roots,
        "reachable_literal_files": sorted(reachable),
        "literal_edges": edges,
        "dynamic_or_missing_resource_prefixes": {k: v for k, v in unresolved.items() if v},
        "dynamic_protection_prefixes": sorted(dynamic_prefixes),
        "f5_docs_files": sorted(p for p in play_files if p.startswith("docs/")),
        "f5_docs_prefixes": external_docs,
        "candidate_rules": "tracked + clean + outside literal closure; dynamic prefixes require manual approval",
        "zero_literal_ref_candidates": sorted(candidates, key=lambda x: str(x["path"])),
        "protected_dirty_or_untracked_outside_closure": sorted(protected_dirty),
        "candidate_bytes": sum(int(x["bytes"]) for x in candidates),
        "reachable_bytes": sum((REPO / p).stat().st_size for p in reachable if (REPO / p).is_file()),
    }
    encoded = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json:
        args.json.write_text(encoded + "\n", encoding="utf-8")
        print(args.json)
    else:
        print(encoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
