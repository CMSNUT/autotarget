from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


def clean_id(value: Any) -> str:
    """
    将化合物名称、Job ID 等转换为安全字符串。

    保留中文、英文、数字、下划线、连字符和点号。
    """
    if value is None:
        return "unknown"

    text = str(value).strip()

    if not text:
        return "unknown"

    text = re.sub(r"[^\w\u4e00-\u9fff.\-]+", "_", text)
    text = re.sub(r"_+", "_", text)
    text = text.strip("._")

    return text or "unknown"


def safe_filename(value: Any, suffix: str = "") -> str:
    """生成安全的文件名。"""
    name = clean_id(value)

    if suffix:
        if not suffix.startswith("."):
            suffix = f".{suffix}"
        name = f"{name}{suffix}"

    return name


def ensure_dir(path: str | Path) -> Path:
    """确保目录存在。"""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_json(path: str | Path, default: Any = None) -> Any:
    """读取 JSON 文件，文件不存在时返回默认值。"""
    file_path = Path(path)

    if not file_path.exists():
        return default

    with file_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str | Path, data: Any) -> None:
    """保存 JSON 文件。"""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with file_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def now_iso() -> str:
    """返回当前 ISO 格式时间。"""
    return datetime.now().isoformat(timespec="seconds")


def find_sdf_files(sdf_dir: str | Path) -> list[Path]:
    """
    扫描目录中的 SDF 文件。

    支持：
    - .sdf
    - .sd
    """
    directory = Path(sdf_dir)

    if not directory.exists():
        raise FileNotFoundError(f"SDF 目录不存在：{directory}")

    files = sorted(
        [
            p
            for p in directory.rglob("*")
            if p.is_file() and p.suffix.lower() in {".sdf", ".sd"}
        ]
    )

    return files


def extract_compound_name_from_sdf(sdf_path: str | Path) -> str:
    """
    从 SDF 文件中提取化合物名称。

    优先读取第一行，否则使用文件名。
    """
    path = Path(sdf_path)

    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            first_line = f.readline().strip()

        if first_line:
            return clean_id(first_line)

    except Exception:
        pass

    return clean_id(path.stem)
