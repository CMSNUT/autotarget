"""
SwissTargetPrediction 批量预测示例。

运行：

    conda activate autotarget
    python examples/demo_swiss.py
"""

from __future__ import annotations

from pathlib import Path

from autotarget import AutoTargetConfig, SwissTargetPredictor

BASE_DIR = Path(__file__).resolve().parent
SMILES_FILE = BASE_DIR / "data" / "smiles.txt"
OUTPUT_DIR = BASE_DIR / "output" / "swiss"

config = AutoTargetConfig(
    output_dir=OUTPUT_DIR,
    email="your.email@example.com",
    headless=False,
)

swiss = SwissTargetPredictor(config)

success = swiss.predict_from_smiles_file(SMILES_FILE)

if success:
    print("Swiss 预测流程完成。")
else:
    print("Swiss 预测未成功完成。")
