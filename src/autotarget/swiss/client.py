from __future__ import annotations

from pathlib import Path
from typing import Any

from ..browser import create_edge_driver, safe_quit
from ..config import AutoTargetConfig
from ..utils import ensure_dir, safe_filename


class SwissTargetPredictor:
    """SwissTargetPrediction 自动预测器。"""

    def __init__(
        self,
        config: AutoTargetConfig | None = None,
        **kwargs: Any,
    ) -> None:
        self.config = config or AutoTargetConfig(**kwargs)

        if not self.config.output_dir:
            raise ValueError("output_dir 不能为空。")

        self.output_dir = ensure_dir(self.config.output_dir)
        self.download_dir = ensure_dir(self.output_dir / "downloads")

    def read_smiles_file(
        self,
        smiles_file: str | Path,
    ) -> list[tuple[str, str]]:
        """
        读取 SMILES 文件。

        支持：
        1. 每行只有 SMILES。
        2. 每行使用逗号分隔：名称,SMILES。
        """
        path = Path(smiles_file)

        if not path.exists():
            raise FileNotFoundError(f"SMILES 文件不存在：{path}")

        records: list[tuple[str, str]] = []

        with path.open("r", encoding="utf-8-sig") as f:
            for line_number, raw_line in enumerate(f, start=1):
                line = raw_line.strip()

                if not line or line.startswith("#"):
                    continue

                if "," in line:
                    name, smiles = line.split(",", 1)
                    name = name.strip()
                    smiles = smiles.strip()
                else:
                    name = f"compound_{line_number:04d}"
                    smiles = line

                if smiles:
                    records.append((name, smiles))

        return records

    def _submit_single_smiles(
        self,
        driver,
        name: str,
        smiles: str,
    ) -> bool:
        """
        提交单个 SMILES 到 SwissTargetPrediction。

        请根据 SwissTargetPrediction 当前网页实际元素实现：
        1. 打开页面。
        2. 输入 SMILES。
        3. 选择物种。
        4. 点击提交。
        5. 等待结果页面。
        6. 下载或保存结果。
        """
        raise NotImplementedError(
            "请在 SwissTargetPredictor._submit_single_smiles() 中填入网页操作。"
        )

    def predict(
        self,
        smiles: str,
        name: str = "compound",
    ) -> bool:
        """预测单个 SMILES。"""
        driver = None

        try:
            driver = create_edge_driver(
                download_dir=self.download_dir,
                headless=self.config.headless,
                page_timeout=self.config.page_timeout,
                implicit_wait=self.config.implicit_wait,
                driver_path=self.config.edge_driver_path,
                binary_path=self.config.edge_binary_path,
            )

            return self._submit_single_smiles(
                driver=driver,
                name=name,
                smiles=smiles,
            )

        finally:
            safe_quit(driver)

    def predict_from_smiles_file(
        self,
        smiles_file: str | Path,
    ) -> bool:
        """批量读取并预测 SMILES 文件中的化合物。"""
        records = self.read_smiles_file(smiles_file)

        if not records:
            raise ValueError(f"SMILES 文件中没有有效记录：{smiles_file}")

        success_count = 0

        for name, smiles in records:
            print(f"正在预测：{name}，SMILES：{smiles}")

            try:
                if self.predict(smiles=smiles, name=name):
                    success_count += 1
                    print(f"预测成功：{name}")
                else:
                    print(f"预测失败：{name}")

            except Exception as exc:
                print(f"预测异常：{name}，原因：{exc}")

        return success_count > 0
