"""Batch SMILES retrieval from CID files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..pubchem import PubChemClient
from ..utils import ensure_parent, read_cid_file

SMILES_COLUMNS = [
    "cid",
    "name",
    "smiles",
    "smiles_type",
    "status",
    "error",
]


def _load_existing_results(smiles_file: Path) -> pd.DataFrame:
    if not smiles_file.exists() or smiles_file.stat().st_size == 0:
        return pd.DataFrame(columns=SMILES_COLUMNS)

    try:
        old = pd.read_csv(smiles_file, dtype={"cid": str})
    except Exception:
        return pd.DataFrame(columns=SMILES_COLUMNS)

    for column in SMILES_COLUMNS:
        if column not in old.columns:
            old[column] = ""
    return old[SMILES_COLUMNS]


def fetch_smiles_from_cid_file(
    cid_file: str | Path,
    smiles_file: str | Path,
    *,
    timeout: int = 60,
) -> pd.DataFrame:
    """Fetch SMILES for all CIDs and write a mergeable CSV.

    Existing successful CIDs are skipped. Failed records are retained and can
    be retried on a later run.
    """
    cid_file = Path(cid_file)
    smiles_file = ensure_parent(smiles_file)
    records = read_cid_file(cid_file)
    old = _load_existing_results(smiles_file)

    successful = set(
        old.loc[old["status"].astype(str).str.lower().eq("success"), "cid"]
        .astype(str)
        .tolist()
    )

    client = PubChemClient(timeout=timeout)
    rows = old.to_dict(orient="records")
    processed: set[str] = set()

    for cid, name in records:
        if cid in processed:
            continue
        processed.add(cid)

        if cid in successful:
            continue

        row = {
            "cid": cid,
            "name": name,
            "smiles": "",
            "smiles_type": "",
            "status": "failed",
            "error": "",
        }
        try:
            smiles, smiles_type = client.get_smiles_with_type(cid)
            row.update(
                {
                    "smiles": smiles,
                    "smiles_type": smiles_type,
                    "status": "success",
                    "error": "",
                }
            )
        except Exception as exc:  # noqa: BLE001 - batch should continue
            row["error"] = str(exc)

        rows.append(row)

    result = pd.DataFrame(rows, columns=SMILES_COLUMNS)
    result = result.drop_duplicates(subset=["cid"], keep="last")
    result.to_csv(smiles_file, index=False, encoding="utf-8-sig")
    return result
