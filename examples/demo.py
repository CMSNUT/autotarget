from pathlib import Path

from autotarget.cid import (
    fetch_sdf_from_cid_file,
    fetch_smiles_from_cid_file,
)
from autotarget.pharm import PharmMapperClient
from autotarget.swiss import SwissClient

cid_file = Path("examples/data/cids.txt")
sdf_dir = Path("examples/data/sdfs")
smiles_file = Path("examples/data/cid_smiles.csv")
result_dir = Path("examples/data/results")

# 独立获取 SMILES
smiles_df = fetch_smiles_from_cid_file(
    cid_file=cid_file,
    smiles_file=smiles_file,
)

# 独立获取 SDF
sdf_files = fetch_sdf_from_cid_file(
    cid_file=cid_file,
    sdf_dir=sdf_dir,
)

# PharmMapper 提交和下载
pharm_client = PharmMapperClient(
    download_dir=result_dir / "pharm",
    job_csv=result_dir / "pharm" / "pharmmapper_job_ids.csv",
    email="your_email@example.com",
    wait_seconds=10 * 60,
    download_after_wait=True,
)

pharm_results = pharm_client.run(sdf_files)

# Swiss 提交和下载
swiss_client = SwissClient(
    download_dir=result_dir / "swiss",
    job_csv=result_dir / "swiss" / "swiss_job_ids.csv",
    organism="Homo sapiens",
    wait_seconds=10 * 60,
    download_after_wait=True,
)

swiss_results = swiss_client.run(
    smiles_df.to_dict(orient="records"),
    smiles_file=smiles_file,
)

print("PharmMapper：", pharm_results)
print("Swiss：", swiss_results)
