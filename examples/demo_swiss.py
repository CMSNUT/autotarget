"""Submit SMILES records to SwissTargetPrediction and download results."""

from __future__ import annotations

from pathlib import Path

from autotarget.cid import fetch_smiles_from_cid_file
from autotarget.swiss import SwissClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CID_FILE = PROJECT_ROOT / "examples" / "data" / "cids.txt"
SMILES_FILE = PROJECT_ROOT / "examples" / "data" / "cid_smiles.csv"
RESULT_DIR = PROJECT_ROOT / "examples" / "data" / "results" / "swiss"
JOB_CSV = RESULT_DIR / "swiss_job_ids.csv"


def main() -> None:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    smiles_df = fetch_smiles_from_cid_file(
        cid_file=CID_FILE,
        smiles_file=SMILES_FILE,
        timeout=60,
    )

    client = SwissClient(
        download_dir=RESULT_DIR,
        job_csv=JOB_CSV,
        organism="Homo sapiens",
        wait_seconds=10 * 60,
        download_after_wait=True,
        headless=False,
        timeout=30,
    )

    result_files = client.run(
        smiles_df.to_dict(orient="records"),
        smiles_file=SMILES_FILE,
    )
    for result_file in result_files:
        print(result_file)


if __name__ == "__main__":
    main()
