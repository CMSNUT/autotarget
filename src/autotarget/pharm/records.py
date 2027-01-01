"""PharmMapper submission record management."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from ..utils import ensure_parent

PHARM_COLUMNS = [
    "sdf_file",
    "job_id",
    "email",
    "status",
    "result_file",
    "created_at",
    "updated_at",
]


class PharmRecordManager:
    """Read, append and update PharmMapper job records."""

    def __init__(self, job_csv: str | Path) -> None:
        self.job_csv = ensure_parent(job_csv)
        self.df = self._load()

    def _load(self) -> pd.DataFrame:
        if not self.job_csv.exists() or self.job_csv.stat().st_size == 0:
            return pd.DataFrame(columns=PHARM_COLUMNS)
        df = pd.read_csv(self.job_csv, dtype=str).fillna("")
        for column in PHARM_COLUMNS:
            if column not in df.columns:
                df[column] = ""
        return df[PHARM_COLUMNS]

    def save(self) -> None:
        self.job_csv.parent.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(self.job_csv, index=False, encoding="utf-8-sig")

    @staticmethod
    def now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def existing_job(self, sdf_file: str | Path) -> dict[str, Any] | None:
        path = str(Path(sdf_file).resolve())
        matches = self.df[self.df["sdf_file"].astype(str).map(lambda x: str(Path(x).resolve()) == path)]
        if matches.empty:
            return None
        row = matches.iloc[-1]
        return row.to_dict()

    def upsert(
        self,
        sdf_file: str | Path,
        job_id: str = "",
        email: str = "",
        status: str = "submitted",
        result_file: str | Path = "",
    ) -> dict[str, Any]:
        path = str(Path(sdf_file).resolve())
        now = self.now()
        mask = self.df["sdf_file"].astype(str).map(lambda x: str(Path(x).resolve()) == path)

        if mask.any():
            index = self.df.index[mask][-1]
            if job_id:
                self.df.at[index, "job_id"] = job_id
            if email:
                self.df.at[index, "email"] = email
            if status:
                self.df.at[index, "status"] = status
            if result_file:
                self.df.at[index, "result_file"] = str(result_file)
            self.df.at[index, "updated_at"] = now
            row = self.df.loc[index].to_dict()
        else:
            row = {
                "sdf_file": path,
                "job_id": job_id,
                "email": email,
                "status": status,
                "result_file": str(result_file),
                "created_at": now,
                "updated_at": now,
            }
            self.df = pd.concat([self.df, pd.DataFrame([row])], ignore_index=True)

        self.save()
        return row
