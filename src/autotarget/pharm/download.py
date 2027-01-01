"""PharmMapper result waiting and download."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

try:
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:
    By = EC = WebDriverWait = None

from ..utils import safe_filename


class PharmMapperDownloader:
    """Wait for a PharmMapper job and rename the downloaded CSV."""

    def __init__(
        self,
        driver,
        download_dir: str | Path,
        timeout: int = 30,
    ) -> None:
        self.driver = driver
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout

    def result_url(self, job_id: str) -> str:
        return (
            "https://www.lilab-ecust.cn/pharmmapper/"
            f"results/{job_id}.html"
        )

    def wait_for_completion(self, job_id: str, wait_seconds: int) -> None:
        """Wait the fixed amount of time used by the current workflow."""
        deadline = time.time() + max(0, wait_seconds)
        while time.time() < deadline:
            try:
                self.driver.get(self.result_url(job_id))
                WebDriverWait(self.driver, min(self.timeout, 10)).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
            except Exception:
                # A transient page/network error should not abort the wait.
                pass
            time.sleep(min(30, max(1, deadline - time.time())))

    def _stable_download(self, before: set[Path], timeout: int = 120) -> Path:
        deadline = time.time() + timeout
        last_size = -1
        stable_since: float | None = None

        while time.time() < deadline:
            current = {
                p
                for p in self.download_dir.iterdir()
                if p.is_file()
                and not p.name.endswith((".crdownload", ".part", ".tmp"))
            }
            new_files = current - before
            if new_files:
                candidate = max(new_files, key=lambda p: p.stat().st_mtime)
                size = candidate.stat().st_size
                if size > 0 and size == last_size:
                    if stable_since is None:
                        stable_since = time.time()
                    elif time.time() - stable_since >= 2:
                        return candidate
                else:
                    stable_since = None
                    last_size = size
            time.sleep(1)

        raise TimeoutError("PharmMapper result download did not stabilize")

    def download(
        self,
        job_id: str,
        sdf_file: str | Path,
        wait_seconds: int = 600,
    ) -> Path:
        """Open the result page, wait, trigger download and rename CSV."""
        self.wait_for_completion(job_id, wait_seconds)
        self.driver.get(self.result_url(job_id))

        before = {p for p in self.download_dir.iterdir() if p.is_file()}

        # The result page commonly exposes a download link/button. Try several
        # likely locators and fall back to browser save behavior.
        clicked = False
        for locator in [
            (By.CSS_SELECTOR, "a[href*='download']"),
            (By.CSS_SELECTOR, "a[href$='.csv']"),
            (By.XPATH, "//a[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'download')]"),
            (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'download')]"),
        ]:
            try:
                element = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable(locator)
                )
                element.click()
                clicked = True
                break
            except Exception:
                continue

        if not clicked:
            # Some deployments auto-download after opening the result page.
            pass

        downloaded = self._stable_download(before)
        stem = safe_filename(Path(sdf_file).stem)
        target = self.download_dir / f"{stem}.csv"
        if downloaded.resolve() != target.resolve():
            if target.exists():
                target.unlink()
            shutil.move(str(downloaded), str(target))
        return target
