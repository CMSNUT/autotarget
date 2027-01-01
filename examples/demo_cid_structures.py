"""Fetch SMILES and SDF files from PubChem."""

from __future__ import annotations

from pathlib import Path

from autotarget.cid import fetch_sdf_from_cid_file, fetch_smiles_from_cid_file

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CID_FILE = PROJECT_ROOT / "examples" / "data" / "cids.txt"
SMILES_FILE = PROJECT_ROOT / "examples" / "data" / "cid_smiles.csv"
SDF_DIR = PROJECT_ROOT / "examples" / "data" / "sdfs"


def main() -> None:
    smiles_df = fetch_smiles_from_cid_file(
        cid_file=CID_FILE,
        smiles_file=SMILES_FILE,
        timeout=60,
    )
    print(smiles_df)

    sdf_files = fetch_sdf_from_cid_file(
        cid_file=CID_FILE,
        sdf_dir=SDF_DIR,
        timeout=60,
    )
    print("SDF files:")
    for path in sdf_files:
        print(f"  {path}")


if __name__ == "__main__":
    main()
