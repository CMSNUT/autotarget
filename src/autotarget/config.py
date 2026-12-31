from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class AutoTargetConfig:
    sdf_dir: str | Path | None = None
    output_dir: str | Path = "output"
    email: str = ""

    batch_size: int = 10
    batch_sleep: int = 120
    download_sleep: int = 60

    fixed_wait_seconds: int = 10 * 60

    headless: bool = False
    page_timeout: int = 30

    edge_driver_path: str | Path | None = None
    edge_binary_path: str | Path | None = None

    def __post_init__(self) -> None:
        if self.sdf_dir is not None:
            self.sdf_dir = Path(self.sdf_dir)

        self.output_dir = Path(self.output_dir)

        if self.edge_driver_path is not None:
            self.edge_driver_path = Path(self.edge_driver_path)

        if self.edge_binary_path is not None:
            self.edge_binary_path = Path(self.edge_binary_path)
