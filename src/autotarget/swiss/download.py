"""SwissTargetPrediction result parsing and downloading."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pandas as pd
try:
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import Select, WebDriverWait
except ImportError:
    By = EC = Select = WebDriverWait = None

from ..utils import safe_filename

SWISS_COLUMNS = [
    "Target",
    "Common name",
    "Uniprot ID",
    "ChEMBL ID",
    "Target Class",
    "Probability",
    "Known actives (3D/2D)",
]


def set_all_entries(driver, timeout: int = 30) -> None:
    """Set a DataTables length selector to ``All`` when available."""
    wait = WebDriverWait(driver, timeout)
    try:
        length_select = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "#resultTable_length select")
            )
        )
        Select(length_select).select_by_visible_text("All")
        time.sleep(1.5)
    except Exception:
        # Some Swiss pages render all rows without a length selector.
        pass


def parse_swiss_table(driver) -> pd.DataFrame:
    """Parse the visible Swiss result table into a DataFrame."""
    set_all_entries(driver)
    table = WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.ID, "resultTable"))
    )

    rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
    records: list[dict[str, str]] = []

    for row in rows:
        cells = row.find_elements(By.TAG_NAME, "td")
        if len(cells) < 7:
            continue

        values: list[str] = []
        for index, cell in enumerate(cells[:7]):
            if index == 5:
                # The displayed probability may be rounded. The hidden span
                # contains the more precise value when present.
                spans = cell.find_elements(By.TAG_NAME, "span")
                hidden = [
                    span.text.strip()
                    for span in spans
                    if span.text.strip()
                ]
                values.append(hidden[0] if hidden else cell.text.strip())
            elif index == 6:
                links = cell.find_elements(By.TAG_NAME, "a")
                if links:
                    values.append(";".join(link.text.strip() for link in links))
                else:
                    values.append(cell.text.strip())
            else:
                values.append(cell.text.strip())

        records.append(dict(zip(SWISS_COLUMNS, values)))

    return pd.DataFrame(records, columns=SWISS_COLUMNS)


def save_swiss_results(
    df: pd.DataFrame,
    output_file: str | Path,
) -> Path:
    """Save parsed Swiss results as UTF-8-SIG CSV."""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False, encoding="utf-8-sig")
    return output_file


class SwissDownloader:
    """Wait for Swiss results, export CSV and rename it."""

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

    def result_url(self, job_id: str, organism: str = "Homo sapiens") -> str:
        return (
            "https://www.swisstargetprediction.ch/result.php"
            f"?job={job_id}&organism={organism}"
        )

    def wait_for_completion(self, job_id: str, wait_seconds: int) -> None:
        deadline = time.time() + max(0, wait_seconds)
        while time.time() < deadline:
            try:
                self.driver.get(self.result_url(job_id))
                WebDriverWait(self.driver, min(self.timeout, 10)).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                if self.driver.find_elements(By.ID, "resultTable"):
                    return
            except Exception:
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

        raise TimeoutError("Swiss result download did not stabilize")

    def download(
        self,
        job_id: str,
        cid: str,
        name: str,
        wait_seconds: int = 600,
        organism: str = "Homo sapiens",
    ) -> Path:
        """Wait, export the result table and rename the CSV."""
        self.wait_for_completion(job_id, wait_seconds)
        self.driver.get(self.result_url(job_id, organism))
        WebDriverWait(self.driver, self.timeout).until(
            EC.presence_of_element_located((By.ID, "resultTable"))
        )

        before = {p for p in self.download_dir.iterdir() if p.is_file()}
        export_button = self.driver.find_elements(
            By.CSS_SELECTOR, ".buttons-csv"
        )
        if export_button:
            export_button[0].click()
            downloaded = self._stable_download(before)
        else:
            # Fallback: parse the table directly when CSV export is absent.
            df = parse_swiss_table(self.driver)
            # downloaded = self.download_dir / f"{safe_filename(cid)}_parsed.csv"
            downloaded = self.download_dir / f"{safe_filename(cid)}.csv"
            save_swiss_results(df, downloaded)

        # stem = safe_filename(f"{cid}_{name}")
        stem = safe_filename(f"{cid}")
        target = self.download_dir / f"{stem}.csv"
        if downloaded.resolve() != target.resolve():
            if target.exists():
                target.unlink()
            shutil.move(str(downloaded), str(target))
        return target
