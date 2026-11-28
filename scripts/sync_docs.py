"""Mirror committed docs/ text from the project into its documentation repository.

Run: python scripts/sync_docs.py
Review a snapshot locally: python scripts/sync_docs.py --export <new-directory>

Requires Python 3.10+, Git, and write access to the private mirror when pushing.
The default source is the local main commit. Synchronize main before running.
The mirror is generated; make edits in the project repository. Prose is kept
throughout docs/. Structured files are limited to small project data outside
experiment, evidence, QA, export, and local archive directories.
"""

import argparse
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

MIRROR = "https://github.com/Glandy-T/echoes-of-ruin-docs.git"
MIRROR_REF = "refs/heads/main"
BYTE_LIMIT = 10_000_000
PROSE_EXTENSIONS = {".md", ".markdown", ".txt", ".rst", ".adoc"}
DATA_EXTENSIONS = {".json", ".jsonl", ".yaml", ".yml", ".toml", ".csv", ".tsv"}
DATA_LIMIT = 64 * 1024
GENERATED_DATA_DIRS = {"experiments", "evidence", "qa", "exports"}
BINARY_CONTROLS = re.compile(rb"[\x00-\x08\x0b\x0e-\x1f]")


def git(binary, directory, *args, data=None):
    return subprocess.run(
        [binary, "-C", str(directory), *args],
        input=data,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout


def snapshot(binary, repository, commit):
    listing = git(binary, repository, "ls-tree", "-rlz", commit, "--", "docs/")
    entries = []
    expected_bytes = 0
    for record in listing.split(b"\0"):
        if not record:
            continue
        metadata, name = record.split(b"\t", 1)
        mode, kind, oid, size = metadata.split()
        path = PurePosixPath(name.decode("utf-8"))
        if (kind != b"blob" or mode not in (b"100644", b"100755")
                or any(part.startswith(".") for part in path.parts)):
            continue
        suffix = path.suffix.lower()
        size = int(size)
        if suffix in DATA_EXTENSIONS:
            if size > DATA_LIMIT or any(
                part in GENERATED_DATA_DIRS or part.startswith("archive_local_")
                for part in path.parts[:-1]
            ):
                continue
        elif suffix not in PROSE_EXTENSIONS:
            continue
        entries.append((name, oid, size))
        expected_bytes += size
    if not entries or expected_bytes > BYTE_LIMIT:
        raise ValueError(f"Expected 1–{BYTE_LIMIT:,} eligible source bytes, got {expected_bytes:,}")

    requests = b"".join(oid + b"\n" for _, oid, _ in entries)
    response = git(binary, repository, "cat-file", "--batch", data=requests)
    files = {}
    skipped = []
    offset = 0
    for name, oid, size in entries:
        boundary = response.index(b"\n", offset)
        if response[offset:boundary].split() != [oid, b"blob", str(size).encode()]:
            raise ValueError(f"Unexpected Git object for {name!r}")
        end = boundary + 1 + size
        if response[end:end + 1] != b"\n":
            raise ValueError(f"Truncated Git object for {name!r}")
        content = response[boundary + 1:end]
        offset = end + 1
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            skipped.append(name)
            continue
        if BINARY_CONTROLS.search(content) or content.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
            skipped.append(name)
            continue
        files[name] = content
    if not files:
        raise ValueError("No UTF-8 text documents passed validation")
    for name in skipped:
        print(f"Skipped non-text or LFS entry: {name.decode('utf-8')}", file=sys.stderr)
    return files


def export_snapshot(files, destination):
    destination.mkdir()
    for name, content in files.items():
        path = destination.joinpath(*PurePosixPath(name.decode("utf-8")).parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(content)


def push_snapshot(binary, files, remote, source_commit):
    with TemporaryDirectory(prefix="echoes-docs-") as temporary:
        workspace = Path(temporary)
        git(binary, workspace, "clone", "--quiet", "--depth=1", "--no-checkout",
            "--branch", "main", "--", remote, "mirror")
        clone = workspace / "mirror"
        parent = git(binary, clone, "rev-parse", "HEAD").strip().decode()
        git(binary, clone, "read-tree", "--empty")
        index = []
        for name, content in files.items():
            oid = git(binary, clone, "hash-object", "-w", "--stdin", data=content).strip()
            index.append(b"100644 " + oid + b"\t" + name + b"\0")
        git(binary, clone, "update-index", "-z", "--index-info", data=b"".join(index))
        tree = git(binary, clone, "write-tree").strip()
        if tree == git(binary, clone, "rev-parse", "HEAD^{tree}").strip():
            print(f"Mirror already matches {source_commit[:12]}.")
            return
        commit = git(
            binary, clone, "-c", "user.name=Echoes Docs Mirror",
            "-c", "user.email=257086869+Glandy-T@users.noreply.github.com",
            "commit-tree", tree.decode(), "-p", parent, "-m",
            f"Mirror text documentation from {source_commit}",
        ).strip().decode()
        git(binary, clone, "push", "origin", f"{commit}:{MIRROR_REF}")
        remote_tip = git(binary, clone, "ls-remote", "origin", MIRROR_REF).split()
        if remote_tip != [commit.encode(), MIRROR_REF.encode()]:
            raise ValueError("Mirror main changed before verification")
        print(f"Verified mirror commit {commit}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="write to a new local directory instead of pushing")
    parser.add_argument("--git", default=os.environ.get("ECHOES_DOCS_GIT", "git"))
    parser.add_argument("--remote", default=MIRROR)
    parser.add_argument("--ref", default="refs/heads/main")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    commit = git(args.git, args.source, "rev-parse", "--verify", "--end-of-options",
                 f"{args.ref}^{{commit}}").strip().decode()
    files = snapshot(args.git, args.source, commit)
    print(f"{len(files)} UTF-8 documents, {sum(map(len, files.values())):,} bytes from {commit[:12]}.")
    if args.export is not None:
        export_snapshot(files, args.export)
    else:
        push_snapshot(args.git, files, args.remote, commit)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Documentation sync failed: {error}", file=sys.stderr)
        sys.exit(1)
