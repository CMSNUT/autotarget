"""
PharmMapper 提交、等待 10 分钟、下载示例。
"""

from pathlib import Path

from autotarget import AutoTargetConfig, PharmMapperPredictor

BASE_DIR = Path(__file__).resolve().parent
SDF_DIR = BASE_DIR / "data" / "sdfs"
OUTPUT_DIR = BASE_DIR / "output" / "pharm"

config = AutoTargetConfig(
    sdf_dir=SDF_DIR,
    output_dir=OUTPUT_DIR,
    email="302360211@qq.com",
    batch_size=10,
    batch_sleep=120,
    download_sleep=60,
    fixed_wait_seconds=10 * 60,
    headless=False,
)

pharm = PharmMapperPredictor(config)

# 提交完成后固定等待 10 分钟，然后下载
pharm.run(
    wait_seconds=10 * 60,
    download_after_wait=True,
)
