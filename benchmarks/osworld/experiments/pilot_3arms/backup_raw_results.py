#!/usr/bin/env python3
"""Offline inventory and archive backup utility for raw OSWorld results.

Does not copy raw results into Git and requires an explicit --dest path
to create a compressed tar.gz archive and SHA256 checksum.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import tarfile

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
RESULTS_ROOT = REPO_ROOT / "benchmarks/osworld/results"


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_inventory(out_path: pathlib.Path, prefix: str = "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_") -> int:
    """Write TSV inventory (size_bytes, sha256, relative_path) for pilot/screening raw results."""
    count = 0
    with out_path.open("w", encoding="utf-8") as f:
        f.write("size_bytes\tsha256\trelative_path\n")
        for d in sorted(RESULTS_ROOT.iterdir()):
            if not d.is_dir() or not d.name.startswith(prefix):
                continue
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    rel = p.relative_to(REPO_ROOT)
                    f.write(f"{p.stat().st_size}\t{sha256_file(p)}\t{rel}\n")
                    count += 1
    return count


def create_backup(dest_dir: pathlib.Path, archive_name: str = "pkgfix3pilot_raw_results.tar.gz") -> pathlib.Path:
    """Archive pilot/screening raw result directories into dest_dir with SHA256 checksum."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    archive_path = dest_dir / archive_name
    with tarfile.open(archive_path, "w:gz") as tar:
        for d in sorted(RESULTS_ROOT.iterdir()):
            if d.is_dir() and d.name.startswith("agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_"):
                tar.add(d, arcname=d.name)
    digest = sha256_file(archive_path)
    (dest_dir / f"{archive_name}.sha256").write_text(f"{digest}  {archive_name}\n", encoding="utf-8")
    return archive_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Inventory or archive raw pilot/screening results.")
    parser.add_argument("--inventory-out", type=pathlib.Path, help="Write file size + SHA256 inventory TSV.")
    parser.add_argument("--dest", type=pathlib.Path, help="Destination directory for tar.gz backup (must be explicitly confirmed).")
    args = parser.parse_args()
    if args.inventory_out:
        n = write_inventory(args.inventory_out)
        print(f"Wrote inventory of {n} files to {args.inventory_out}")
    if args.dest:
        arc = create_backup(args.dest)
        print(f"Created backup archive at {arc}")


if __name__ == "__main__":
    main()
