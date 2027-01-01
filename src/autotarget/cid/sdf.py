"""Batch SDF retrieval from CID files."""

from __future__ import annotations

from pathlib import Path

from ..pubchem import PubChemClient
from ..utils import read_cid_file


def fetch_sdf_from_cid_file(
    cid_file: str | Path,
    sdf_dir: str | Path,
    *,
    timeout: int = 60,
) -> list[Path]:
    """Download SDF files for CIDs.

    Existing non-empty ``{cid}.sdf`` files are skipped. The returned list
    includes both newly downloaded and already existing files.
    """
    cid_file = Path(cid_file)
    sdf_dir = Path(sdf_dir)
    sdf_dir.mkdir(parents=True, exist_ok=True)

    records = read_cid_file(cid_file)
    client = PubChemClient(timeout=timeout)
    result: list[Path] = []

    for cid, _name in records:
        target = sdf_dir / f"{cid}.sdf"
        if target.exists() and target.stat().st_size > 0:
            result.append(target)
            continue

        downloaded = client.download_sdf(cid, sdf_dir, filename=cid)
        result.append(downloaded)

    return result
