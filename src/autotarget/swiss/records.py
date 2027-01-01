"""SwissTargetPrediction submission record management."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from ..utils import ensure_parent

SWISS_COLUMNS = [
    "cid",
    "name",
    "smiles",
    "job_id",
    "status",
    "result_file",
    "created_at",
    "updated_at",
]


class SwissRecordManager:
    """Read, append and update Swiss job records."""

    def __init__(self, job_csv: str | Path) -> None:
        self.job_csv = ensure_parent(job_csv)
        self.df = self._load()

    def _load(self) -> pd.DataFrame:
        if not self.job_csv.exists() or self.job_csv.stat().st_size == 0:
            return pd.DataFrame(columns=SWISS_COLUMNS)
        df = pd.read_csv(self.job_csv, dtype=str).fillna("")
        for column in SWISS_COLUMNS:
            if column not in df.columns:
                df[column] = ""
        return df[SWISS_COLUMNS]

    def save(self) -> None:
        self.job_csv.parent.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(self.job_csv, index=False, encoding="utf-8-sig")

    @staticmethod
    def now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def existing_job(self, cid: str) -> dict[str, Any] | None:
        matches = self.df[self.df["cid"].astype(str) == str(cid)]
        if matches.empty:
            return None
        return matches.iloc[-1].to_dict()

    def upsert(
        self,
        cid: str,
        name: str = "",
        smiles: str = "",
        job_id: str = "",
        status: str = "submitted",
        result_file: str | Path = "",
    ) -> dict[str, Any]:
        cid = str(cid)
        now = self.now()
        mask = self.df["cid"].astype(str) == cid

        if mask.any():
            index = self.df.index[mask][-1]
            if name:
                self.df.at[index, "name"] = name
            if smiles:
                self.df.at[index, "smiles"] = smiles
            if job_id:
                self.df.at[index, "job_id"] = job_id
            if status:
                self.df.at[index, "status"] = status
            if result_file:
                self.df.at[index, "result_file"] = str(result_file)
            self.df.at[index, "updated_at"] = now
            row = self.df.loc[index].to_dict()
        else:
            row = {
                "cid": cid,
                "name": name,
                "smiles": smiles,
                "job_id": job_id,
                "status": status,
                "result_file": str(result_file),
                "created_at": now,
                "updated_at": now,
            }
            self.df = pd.concat([self.df, pd.DataFrame([row])], ignore_index=True)

        self.save()
        return row
