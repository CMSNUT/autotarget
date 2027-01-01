"""Command-line interface for autotarget."""

from __future__ import annotations

import argparse
from pathlib import Path

from autotarget.cid import (
    fetch_sdf_from_cid_file,
    fetch_smiles_from_cid_file,
)
from autotarget.pharm import PharmMapperClient
from autotarget.swiss import SwissClient
from autotarget.utils import read_cid_file


def build_parser() -> argparse.ArgumentParser:
    """构建 autotarget 命令行参数解析器。"""

    parser = argparse.ArgumentParser(
        prog="autotarget",
        description="Automate CID structure retrieval and target prediction.",
        epilog=(
            "Examples:\n"
            "  autotarget cid -i examples/data/cids.txt\n"
            "  autotarget smiles -i examples/data/cids.txt -o examples/data/cid_smiles.csv\n"
            "  autotarget sdf -i examples/data/cids.txt -d examples/data/sdfs\n"
            "  autotarget pharm -i examples/data/sdfs -o examples/data/results/pharm --job-csv examples/data/results/pharm/pharmmapper_job_ids.csv --email your_email@example.com\n"
            "  autotarget swiss -i examples/data/cid_smiles.csv -o examples/data/results/swiss --job-csv examples/data/results/swiss/swiss_job_ids.csv\n"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        title="available commands",
        metavar="command",
    )

    # --------------------------------------------------
    # cid
    # --------------------------------------------------
    cid_parser = subparsers.add_parser(
        "cid",
        help="Read and validate a CID file.",
        description=(
            "Read a CID file and print the parsed records.\n"
            "Supported formats:\n"
            "  6850\n"
            "  6850,ethanol\n"
            "  6850<TAB>ethanol\n"
            "  6850;ethanol"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    cid_parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="CID file path.",
    )

    # --------------------------------------------------
    # smiles
    # --------------------------------------------------
    smiles_parser = subparsers.add_parser(
        "smiles",
        help="Fetch SMILES from PubChem using CID.",
        description=(
            "Read CID records and fetch canonical SMILES from PubChem.\n"
            "The result is saved as a CSV file."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    smiles_parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="Input CID file.",
    )

    smiles_parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="Output SMILES CSV file.",
    )

    smiles_parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="PubChem request timeout in seconds. Default: 60.",
    )

    # --------------------------------------------------
    # sdf
    # --------------------------------------------------
    sdf_parser = subparsers.add_parser(
        "sdf",
        help="Fetch SDF files from PubChem using CID.",
        description=(
            "Read CID records and download SDF files from PubChem.\n"
            "Existing {cid}.sdf files are skipped."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    sdf_parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="Input CID file.",
    )

    sdf_parser.add_argument(
        "-d",
        "--sdf-dir",
        required=True,
        type=Path,
        help="Directory used to save {cid}.sdf files.",
    )

    sdf_parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="PubChem request timeout in seconds. Default: 60.",
    )

    # --------------------------------------------------
    # pharm
    # --------------------------------------------------
    pharm_parser = subparsers.add_parser(
        "pharm",
        help="Submit SDF files to PharmMapper and download results.",
        description=(
            "Submit SDF files to PharmMapper, wait for completion,\n"
            "and download the prediction results."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    pharm_parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        nargs="+",
        help="One or more SDF files, or a directory containing SDF files.",
    )

    pharm_parser.add_argument(
        "-o",
        "--output-dir",
        required=True,
        type=Path,
        help="Directory for PharmMapper result files.",
    )

    pharm_parser.add_argument(
        "--job-csv",
        required=True,
        type=Path,
        help="PharmMapper submission record CSV file.",
    )

    pharm_parser.add_argument(
        "--email",
        required=True,
        help="Email address used for PharmMapper submission.",
    )

    pharm_parser.add_argument(
        "--description",
        default="autotarget PharmMapper prediction",
        help="PharmMapper submission description.",
    )

    pharm_parser.add_argument(
        "--wait-seconds",
        type=int,
        default=10 * 60,
        help="Waiting time before downloading results. Default: 600.",
    )

    pharm_parser.add_argument(
        "--no-download",
        action="store_true",
        help="Do not download results after waiting.",
    )

    pharm_parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode.",
    )

    pharm_parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Browser operation timeout in seconds. Default: 30.",
    )

    # --------------------------------------------------
    # swiss
    # --------------------------------------------------
    swiss_parser = subparsers.add_parser(
        "swiss",
        help="Submit SMILES to SwissTargetPrediction and download results.",
        description=(
            "Read a SMILES CSV file, submit records to "
            "SwissTargetPrediction, and download results."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    swiss_parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="SMILES CSV file.",
    )

    swiss_parser.add_argument(
        "-o",
        "--output-dir",
        required=True,
        type=Path,
        help="Directory for Swiss result files.",
    )

    swiss_parser.add_argument(
        "--job-csv",
        required=True,
        type=Path,
        help="Swiss submission record CSV file.",
    )

    swiss_parser.add_argument(
        "--organism",
        default="Homo sapiens",
        help="Prediction organism. Default: Homo sapiens.",
    )

    swiss_parser.add_argument(
        "--wait-seconds",
        type=int,
        default=10 * 60,
        help="Waiting time before downloading results. Default: 600.",
    )

    swiss_parser.add_argument(
        "--no-download",
        action="store_true",
        help="Do not download results after waiting.",
    )

    swiss_parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode.",
    )

    swiss_parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Browser operation timeout in seconds. Default: 30.",
    )

    return parser


def resolve_sdf_files(inputs: list[Path]) -> list[Path]:
    """解析 PharmMapper 输入，支持文件和目录。"""

    sdf_files: list[Path] = []

    for item in inputs:
        if item.is_dir():
            sdf_files.extend(sorted(item.glob("*.sdf")))
        elif item.is_file():
            sdf_files.append(item)
        else:
            raise FileNotFoundError(f"输入路径不存在：{item}")

    if not sdf_files:
        raise FileNotFoundError("未找到任何 SDF 文件。")

    return sdf_files


def main(argv: list[str] | None = None) -> int:
    """命令行入口。"""

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "cid":
        records = read_cid_file(args.input)

        print(f"共读取 {len(records)} 条 CID 记录：")
        print("-" * 50)
        for index, (cid, name) in enumerate(records, start=1):
            print(f"{index:>2}. CID={cid:<10} name={name}")

        return 0

    if args.command == "smiles":
        smiles_df = fetch_smiles_from_cid_file(
            cid_file=args.input,
            smiles_file=args.output,
            timeout=args.timeout,
        )

        print(f"SMILES 已保存至：{args.output}")
        print(smiles_df)

        return 0

    if args.command == "sdf":
        sdf_files = fetch_sdf_from_cid_file(
            cid_file=args.input,
            sdf_dir=args.sdf_dir,
            timeout=args.timeout,
        )

        print("SDF 文件：")
        for sdf_file in sdf_files:
            print(f"  {sdf_file}")

        return 0

    if args.command == "pharm":
        sdf_files = resolve_sdf_files(args.input)

        client = PharmMapperClient(
            download_dir=args.output_dir,
            job_csv=args.job_csv,
            email=args.email,
            description=args.description,
            wait_seconds=args.wait_seconds,
            download_after_wait=not args.no_download,
            headless=args.headless,
            timeout=args.timeout,
        )

        result_files = client.run(sdf_files)

        print("PharmMapper 结果文件：")
        for result_file in result_files:
            print(f"  {result_file}")

        return 0

    if args.command == "swiss":
        import pandas as pd

        smiles_df = pd.read_csv(args.input)

        required_columns = {"cid", "name", "smiles"}
        missing = required_columns.difference(smiles_df.columns)

        if missing:
            raise ValueError(
                f"SMILES CSV 缺少必要字段：{', '.join(sorted(missing))}"
            )

        client = SwissClient(
            download_dir=args.output_dir,
            job_csv=args.job_csv,
            organism=args.organism,
            wait_seconds=args.wait_seconds,
            download_after_wait=not args.no_download,
            headless=args.headless,
            timeout=args.timeout,
        )

        result_files = client.run(
            smiles_df.to_dict(orient="records"),
            smiles_file=args.input,
        )

        print("Swiss 结果文件：")
        for result_file in result_files:
            print(f"  {result_file}")

        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
