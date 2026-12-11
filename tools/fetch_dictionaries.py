#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download third-party Turkish Hunspell baseline dictionaries on demand.

Fetches open-source competitor dictionaries directly from their official upstream
GitHub repositories into `external_dictionaries/` (which is gitignored) along
with each project's upstream LICENSE file.
"""
import argparse
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).parent.parent.resolve()
EXTERNAL_DICTS_DIR = BASE_DIR / "external_dictionaries"

DICTIONARIES: Dict[str, dict] = {
    "harunzafer": {
        "display_name": "harunzafer",
        "repo": "https://github.com/harunzafer/hunspell-tr",
        "license": "MIT",
        "notes": "Prebuilt tr_TR.aff/.dic mirrored from wooorm/dictionaries (OpenOffice Turkish extension)",
        "files": {
            "tr_TR.aff": "https://raw.githubusercontent.com/wooorm/dictionaries/main/dictionaries/tr/index.aff",
            "tr_TR.dic": "https://raw.githubusercontent.com/wooorm/dictionaries/main/dictionaries/tr/index.dic",
            "LICENSE": "https://raw.githubusercontent.com/wooorm/dictionaries/main/dictionaries/tr/license",
        },
    },
    "selimsum": {
        "display_name": "hunspell-tr-moz",
        "repo": "https://github.com/selimsum/hunspell-tr-moz",
        "license": "MPL-2.0",
        "notes": "Mozilla-derived Turkish Hunspell dictionary",
        "files": {
            "tr.aff": "https://raw.githubusercontent.com/selimsum/hunspell-tr-moz/main/tr.aff",
            "tr.dic": "https://raw.githubusercontent.com/selimsum/hunspell-tr-moz/main/tr.dic",
            "LICENSE": "https://raw.githubusercontent.com/selimsum/hunspell-tr-moz/main/LICENSE",
        },
    },
    "tdd-ai": {
        "display_name": "tdd-ai",
        "repo": "https://github.com/tdd-ai/hunspell-tr",
        "license": "MPL-2.0",
        "notes": "Turkish Data Depository Hunspell dictionary",
        "files": {
            "tr_TR.aff": "https://raw.githubusercontent.com/tdd-ai/hunspell-tr/main/tr_TR.aff",
            "tr_TR.dic": "https://raw.githubusercontent.com/tdd-ai/hunspell-tr/main/tr_TR.dic",
            "LICENSE": "https://raw.githubusercontent.com/tdd-ai/hunspell-tr/main/LICENSE",
        },
    },
    "vdemir": {
        "display_name": "vdemir",
        "repo": "https://github.com/vdemir/hunspell-tr",
        "license": "CC-BY-NC-ND-4.0",
        "notes": "Non-commercial / NoDerivatives license upstream (check LICENSE before redistribution)",
        "files": {
            "tr_TR.aff": "https://raw.githubusercontent.com/vdemir/hunspell-tr/master/tr_TR.aff",
            "tr_TR.dic": "https://raw.githubusercontent.com/vdemir/hunspell-tr/master/tr_TR.dic",
            "LICENSE": "https://raw.githubusercontent.com/vdemir/hunspell-tr/master/LICENSE",
        },
    },
}


def download_file(url: str, dest: Path, timeout: int = 60) -> int:
    """Download URL atomically to dest and return byte count."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_dest = dest.with_suffix(dest.suffix + ".tmp")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "turkspell-benchmarks/3.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp_dest, "wb") as out:
        shutil.copyfileobj(resp, out)
    tmp_dest.replace(dest)
    return dest.stat().st_size


def fetch_dictionary(key: str, dest_root: Path = EXTERNAL_DICTS_DIR, force: bool = False) -> None:
    """Fetch all files (.aff, .dic, LICENSE) for a registered dictionary key."""
    spec = DICTIONARIES[key]
    target_dir = dest_root / key
    target_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[{key}] {spec['display_name']} ({spec['license']}) -> {spec['repo']}")
    for filename, url in spec["files"].items():
        dest = target_dir / filename
        if dest.exists() and dest.stat().st_size > 0 and not force:
            print(f"  - {filename}: already exists ({dest.stat().st_size:,} bytes), skipping (use --force to overwrite)")
            continue
        print(f"  - Downloading {filename}...")
        nbytes = download_file(url, dest)
        print(f"    saved {nbytes:,} bytes -> {dest}")


def list_dictionaries() -> None:
    """Print available baseline dictionaries, upstream repos, and licenses."""
    print("Available baseline dictionaries:")
    for key, spec in DICTIONARIES.items():
        print(f"  - {key:<12} | {spec['license']:<14} | {spec['repo']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download third-party Turkish Hunspell baseline dictionaries into external_dictionaries/.",
    )
    parser.add_argument(
        "targets",
        nargs="*",
        metavar="DICT",
        help=f"Dictionary keys to download ({', '.join(DICTIONARIES.keys())}). Defaults to all.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List supported dictionaries, upstream URLs, and licenses without downloading.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download and overwrite existing files.",
    )
    return parser


def main(argv: List[str] = None) -> int:
    if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list:
        list_dictionaries()
        return 0

    targets = args.targets or list(DICTIONARIES.keys())
    invalid = [t for t in targets if t not in DICTIONARIES]
    if invalid:
        parser.error(
            f"invalid choice: {', '.join(repr(x) for x in invalid)} "
            f"(choose from {', '.join(repr(k) for k in DICTIONARIES)})"
        )
    try:
        for key in targets:
            fetch_dictionary(key, force=args.force)
    except (urllib.error.URLError, OSError) as exc:
        print(f"\nError downloading dictionary: {exc}", file=sys.stderr)
        return 1

    print("\nDone. You can now run benchmarks with e.g. `python run.py --suite v3 --dict competitors`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
