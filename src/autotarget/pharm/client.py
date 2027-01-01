"""High-level PharmMapper workflow."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from .download import PharmMapperDownloader
from .records import PharmRecordManager
from .submission import PharmMapperSubmission


class PharmMapperClient:
    """Coordinate PharmMapper submission, record keeping and download."""

    def __init__(
        self,
        download_dir: str | Path,
        job_csv: str | Path,
        *,
        email: str,
        description: str = "autotarget PharmMapper prediction",
        wait_seconds: int = 10 * 60,
        download_after_wait: bool = True,
        headless: bool = False,
        timeout: int = 30,
        browser: str = "chrome",
    ) -> None:
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.job_csv = Path(job_csv)
        self.email = email
        self.description = description
        self.wait_seconds = wait_seconds
        self.download_after_wait = download_after_wait
        self.headless = headless
        self.timeout = timeout
        self.browser = browser.lower()
        self.records = PharmRecordManager(self.job_csv)

    def _create_driver(self):
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options as ChromeOptions
            from selenium.webdriver.edge.options import Options as EdgeOptions
        except ImportError as exc:
            raise ImportError(
                "PharmMapper automation requires selenium. Install it with "
                "`python -m pip install selenium`."
            ) from exc

        download_path = str(self.download_dir.resolve())
        if self.browser == "edge":
            options = EdgeOptions()
            if self.headless:
                options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_experimental_option(
                "prefs",
                {
                    "download.default_directory": download_path,
                    "download.prompt_for_download": False,
                    "download.directory_upgrade": True,
                    "safebrowsing.enabled": True,
                },
            )
            return webdriver.Edge(options=options)

        options = ChromeOptions()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_experimental_option(
            "prefs",
            {
                "download.default_directory": download_path,
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True,
            },
        )
        return webdriver.Chrome(options=options)

    def run(self, sdf_files: Sequence[str | Path]) -> list[Path]:
        """Submit SDF files and optionally download their results."""
        files = [Path(item) for item in sdf_files]
        if not files:
            raise ValueError("No SDF files were provided")

        driver = self._create_driver()
        result_files: list[Path] = []
        try:
            submission = PharmMapperSubmission(driver, timeout=self.timeout)
            downloader = PharmMapperDownloader(
                driver, self.download_dir, timeout=self.timeout
            )

            for sdf_file in files:
                existing = self.records.existing_job(sdf_file)
                job_id = ""
                if existing and existing.get("job_id"):
                    job_id = str(existing["job_id"])
                    self.records.upsert(
                        sdf_file,
                        job_id=job_id,
                        email=self.email,
                        status="submitted",
                    )
                else:
                    job_id = submission.submit(
                        sdf_file,
                        email=self.email,
                        description=self.description,
                    )
                    self.records.upsert(
                        sdf_file,
                        job_id=job_id,
                        email=self.email,
                        status="submitted",
                    )

                result_file = self.download_dir / f"{sdf_file.stem}.csv"
                if self.download_after_wait:
                    result_file = downloader.download(
                        job_id,
                        sdf_file,
                        wait_seconds=self.wait_seconds,
                    )
                    self.records.upsert(
                        sdf_file,
                        job_id=job_id,
                        email=self.email,
                        status="completed",
                        result_file=result_file,
                    )
                else:
                    self.records.upsert(
                        sdf_file,
                        job_id=job_id,
                        email=self.email,
                        status="submitted",
                    )

                if result_file.exists():
                    result_files.append(result_file)
        finally:
            driver.quit()

        return result_files
