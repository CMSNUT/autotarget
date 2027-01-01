"""PubChem REST API client."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import requests

from .utils import ensure_parent, safe_filename

PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
SMILES_PROPERTIES = ["CanonicalSMILES", "IsomericSMILES", "ConnectivitySMILES"]


class PubChemClient:
    """Small synchronous PubChem client with retries."""

    def __init__(
        self,
        timeout: int = 60,
        max_retries: int = 3,
        retry_backoff: float = 1.5,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "autotarget/0.1.0 (+https://github.com/local/autotarget)",
                "Accept": "application/json",
            }
        )

    def _get_json(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(self.retry_backoff * attempt)
        raise RuntimeError(f"PubChem request failed: {url}") from last_error

    def _get_text(self, url: str, params: dict[str, Any] | None = None) -> str:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                return response.text
            except requests.RequestException as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(self.retry_backoff * attempt)
        raise RuntimeError(f"PubChem request failed: {url}") from last_error

    def get_smiles_with_type(self, cid: str) -> tuple[str, str]:
        """Return ``(smiles, smiles_type)`` using a stable priority order."""
        properties = ",".join(SMILES_PROPERTIES)
        url = f"{PUBCHEM_BASE}/compound/cid/{cid}/property/{properties}/JSON"
        data = self._get_json(url)
        properties_list = data.get("PropertyTable", {}).get("Properties", [])
        if not properties_list:
            raise ValueError(f"PubChem returned no properties for CID {cid}")

        row = properties_list[0]
        for key in SMILES_PROPERTIES:
            value = row.get(key)
            if value:
                return str(value), key
        raise ValueError(f"No SMILES property found for CID {cid}")

    def get_smiles(self, cid: str) -> str:
        """Return the preferred SMILES for a CID."""
        smiles, _ = self.get_smiles_with_type(cid)
        return smiles

    def get_iupac_name(self, cid: str) -> str:
        """Return the first IUPAC name for a CID."""
        url = f"{PUBCHEM_BASE}/compound/cid/{cid}/property/IUPACName/JSON"
        data = self._get_json(url)
        rows = data.get("PropertyTable", {}).get("Properties", [])
        if not rows or not rows[0].get("IUPACName"):
            raise ValueError(f"No IUPAC name found for CID {cid}")
        return str(rows[0]["IUPACName"])

    def download_sdf(
        self,
        cid: str,
        output_dir: str | Path,
        filename: str | None = None,
    ) -> Path:
        """Download a 3D SDF and fall back to 2D when 3D is unavailable."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        stem = safe_filename(filename or cid)
        target = output_dir / f"{stem}.sdf"

        if target.exists() and target.stat().st_size > 0:
            return target

        last_error: Exception | None = None
        for record_type in ("3d", "2d"):
            url = f"{PUBCHEM_BASE}/compound/cid/{cid}/SDF?record_type={record_type}"
            try:
                content = self._get_text(url)
                if not content or "PUGREST.NotFound" in content:
                    raise RuntimeError(f"PubChem {record_type} SDF not found")
                ensure_parent(target)
                target.write_text(content, encoding="utf-8")
                return target
            except Exception as exc:  # noqa: BLE001 - try fallback next
                last_error = exc

        raise RuntimeError(f"Failed to download SDF for CID {cid}") from last_error
