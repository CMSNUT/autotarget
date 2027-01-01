"""Shared file and data utilities."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

CID_PATTERN = re.compile(r"^\s*(\d+)\s*$")


def normalize_name(name: str | None, cid: str) -> str:
    """Return a safe compound name, generating one when absent."""
    if name is None:
        return f"CID_{cid}"
    cleaned = str(name).strip()
    if not cleaned:
        return f"CID_{cid}"
    cleaned = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", cleaned)
    return cleaned


def parse_cid_line(line: str) -> tuple[str, str] | None:
    """Parse one CID file line.

    Supported separators are comma, semicolon and tab. A line may contain only
    a CID or ``CID,name``.
    """
    raw = line.strip()
    if not raw or raw.startswith("#"):
        return None

    # Remove an inline comment after whitespace when it is not part of a name.
    if " #" in raw:
        raw = raw.split(" #", 1)[0].strip()

    parts = re.split(r"[,\t;]", raw, maxsplit=1)
    cid = parts[0].strip()
    if not CID_PATTERN.match(cid):
        return None

    name = parts[1].strip() if len(parts) > 1 else ""
    return cid, normalize_name(name, cid)


def read_cid_file(cid_file: str | Path) -> list[tuple[str, str]]:
    """Read and validate a CID file.

    Returns a deduplicated list of ``(cid, name)`` tuples.
    """
    path = Path(cid_file)
    if not path.exists():
        raise FileNotFoundError(f"CID file does not exist: {path}")

    records: list[tuple[str, str]] = []
    seen: set[str] = set()

    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, start=1):
            parsed = parse_cid_line(line)
            if parsed is None:
                continue
            cid, name = parsed
            if cid in seen:
                continue
            seen.add(cid)
            records.append((cid, name))

    if not records:
        raise ValueError(f"No valid CID records were found in {path}")
    return records


def ensure_parent(path: str | Path) -> Path:
    """Create the parent directory of ``path`` and return it as Path."""
    result = Path(path)
    result.parent.mkdir(parents=True, exist_ok=True)
    return result


def safe_filename(value: str | Path, max_length: int = 120) -> str:
    """Convert a value into a filesystem-safe file stem."""
    text = str(value).strip()
    text = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", text)
    text = re.sub(r"\s+", "_", text)
    text = text.strip("._")
    if not text:
        text = "unnamed"
    return text[:max_length]


def unique_path(path: str | Path) -> Path:
    """Return a non-existing path by appending ``_1``, ``_2``, etc."""
    candidate = Path(path)
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    parent = candidate.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def chunked(items: Iterable[str], size: int) -> list[list[str]]:
    """Split an iterable into fixed-size lists."""
    if size <= 0:
        raise ValueError("chunk size must be positive")
    result: list[list[str]] = []
    current: list[str] = []
    for item in items:
        current.append(item)
        if len(current) == size:
            result.append(current)
            current = []
    if current:
        result.append(current)
    return result
