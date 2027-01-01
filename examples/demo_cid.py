"""Read and print CID records without network access."""

from __future__ import annotations

from pathlib import Path

from autotarget.utils import read_cid_file

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CID_FILE = PROJECT_ROOT / "examples" / "data" / "cids.txt"


def main() -> None:
    records = read_cid_file(CID_FILE)
    print(f"共读取 {len(records)} 条 CID 记录：")
    for index, (cid, name) in enumerate(records, start=1):
        print(f"{index}. CID={cid}, name={name}")


if __name__ == "__main__":
    main()
