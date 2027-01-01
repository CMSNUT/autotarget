"""High-level SwissTargetPrediction workflow."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import pandas as pd

from .download import SwissDownloader
from .records import SwissRecordManager
from .submission import SwissSubmission


class SwissClient:
    """Coordinate Swiss submission, record keeping and result download."""

    def __init__(
        self,
        download_dir: str | Path,
        job_csv: str | Path,
        *,
        organism: str = "Homo sapiens",
        wait_seconds: int = 10 * 60,
        download_after_wait: bool = True,
        headless: bool = False,
        timeout: int = 30,
        browser: str = "chrome",
    ) -> None:
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.job_csv = Path(job_csv)
        self.organism = organism
        self.wait_seconds = wait_seconds
        self.download_after_wait = download_after_wait
        self.headless = headless
        self.timeout = timeout
        self.browser = browser.lower()
        self.records = SwissRecordManager(self.job_csv)

    def _create_driver(self):
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options as ChromeOptions
            from selenium.webdriver.edge.options import Options as EdgeOptions
        except ImportError as exc:
            raise ImportError(
                "SwissTargetPrediction automation requires selenium. Install it "
                "with `python -m pip install selenium`."
            ) from exc

        download_path = str(self.download_dir.resolve())

        # The Swiss page contains asynchronous scripts and embedded resources.
        # Eager loading prevents Selenium from waiting for every request before
        # the SMILES form becomes interactive.
        def configure(options):
            options.page_load_strategy = "eager"
            if self.headless:
                options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-extensions")
            options.add_argument("--disable-background-networking")
            options.add_argument("--disable-sync")
            options.add_argument("--no-first-run")
            options.add_experimental_option(
                "prefs",
                {
                    "download.default_directory": download_path,
                    "download.prompt_for_download": False,
                    "download.directory_upgrade": True,
                    "safebrowsing.enabled": True,
                },
            )
            return options

        if self.browser == "edge":
            options = configure(EdgeOptions())
            driver = webdriver.Edge(options=options)
        else:
            options = configure(ChromeOptions())
            driver = webdriver.Chrome(options=options)

        # SwissTargetPrediction sends anonymous usage statistics to Plausible.
        # Blocking this request avoids noisy connection errors and prevents the
        # analytics endpoint from delaying page interaction.
        try:
            driver.execute_cdp_cmd(
                "Network.enable",
                {},
            )
            driver.execute_cdp_cmd(
                "Network.setBlockedURLs",
                {
                    "urls": [
                        "*plausible.io/api/event*",
                        "*plausible.io/js/*",
                        "*plausible.io*",
                    ]
                },
            )
        except Exception:
            # Older WebDriver versions may not expose CDP commands. The page
            # itself should still continue after the failed analytics request.
            pass

        return driver

    @staticmethod
    def _record_values(record: dict[str, Any]) -> tuple[str, str, str]:
        cid = str(record.get("cid", "")).strip()
        name = str(record.get("name", "") or f"CID_{cid}").strip()
        smiles = str(record.get("smiles", "")).strip()
        if not cid:
            raise ValueError("Swiss record is missing cid")
        if not smiles:
            raise ValueError(f"Swiss record {cid} is missing smiles")
        return cid, name, smiles

    def run(
        self,
        records: Sequence[dict[str, Any]],
        *,
        smiles_file: str | Path | None = None,
    ) -> list[Path]:
        """Submit SMILES records and optionally download results."""
        if not records:
            raise ValueError("No Swiss records were provided")

        driver = self._create_driver()
        result_files: list[Path] = []
        try:
            submission = SwissSubmission(driver, timeout=self.timeout)
            downloader = SwissDownloader(
                driver, self.download_dir, timeout=self.timeout
            )

            for record in records:
                cid, name, smiles = self._record_values(record)
                existing = self.records.existing_job(cid)
                job_id = ""
                if existing and existing.get("job_id"):
                    job_id = str(existing["job_id"])
                    self.records.upsert(
                        cid,
                        name=name,
                        smiles=smiles,
                        job_id=job_id,
                        status="submitted",
                    )
                else:
                    job_id = submission.submit(smiles, organism=self.organism)
                    self.records.upsert(
                        cid,
                        name=name,
                        smiles=smiles,
                        job_id=job_id,
                        status="submitted",
                    )

                result_file = self.download_dir / f"{cid}_{name}.csv"
                if self.download_after_wait:
                    result_file = downloader.download(
                        job_id,
                        cid,
                        name,
                        wait_seconds=self.wait_seconds,
                        organism=self.organism,
                    )
                    self.records.upsert(
                        cid,
                        name=name,
                        smiles=smiles,
                        job_id=job_id,
                        status="completed",
                        result_file=result_file,
                    )
                else:
                    self.records.upsert(
                        cid,
                        name=name,
                        smiles=smiles,
                        job_id=job_id,
                        status="submitted",
                    )

                if result_file.exists():
                    result_files.append(result_file)
        finally:
            driver.quit()

        return result_files
