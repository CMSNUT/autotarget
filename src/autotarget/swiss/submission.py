"""SwissTargetPrediction browser submission."""

from __future__ import annotations

import re
import time
from urllib.parse import parse_qs, urlparse

try:
    from selenium.common.exceptions import TimeoutException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:
    TimeoutException = RuntimeError
    By = EC = WebDriverWait = None

SWISS_URL = "https://www.swisstargetprediction.ch/"


class SwissSubmission:
    """Submit one SMILES record to SwissTargetPrediction."""

    def __init__(self, driver, timeout: int = 30) -> None:
        self.driver = driver
        self.timeout = timeout

    def _wait(self, condition, timeout: int | None = None):
        return WebDriverWait(self.driver, timeout or self.timeout).until(condition)

    @staticmethod
    def _extract_job_id(url: str, page_source: str = "") -> str:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        for key in ("job", "jobid", "job_id"):
            if key in query and query[key]:
                return str(query[key][0])

        match = re.search(r"/results?/([A-Za-z0-9_-]+)", url)
        if match:
            return match.group(1)

        match = re.search(r"job(?:id)?=([A-Za-z0-9_-]+)", page_source, re.I)
        if match:
            return match.group(1)
        return ""

    def submit(self, smiles: str, organism: str = "Homo sapiens") -> str:
        if not smiles or not smiles.strip():
            raise ValueError("SMILES is empty")

        self.driver.get(SWISS_URL)
        self._wait(EC.presence_of_element_located((By.ID, "smilesBox")))

        smiles_box = self.driver.find_element(By.ID, "smilesBox")
        smiles_box.clear()
        smiles_box.send_keys(smiles)

        # Ketcher/JavaScript listeners may not react to plain send_keys.
        self.driver.execute_script(
            """
            const el = document.getElementById('smilesBox');
            el.value = arguments[0];
            el.dispatchEvent(new Event('input', {bubbles: true}));
            el.dispatchEvent(new Event('change', {bubbles: true}));
            """,
            smiles,
        )

        organism_radio = self.driver.find_elements(
            By.CSS_SELECTOR, "input[name='organism']"
        )
        selected = False
        for radio in organism_radio:
            value = (radio.get_attribute("value") or "").strip()
            if value.lower() == organism.lower() or organism.lower() in value.lower():
                self.driver.execute_script(
                    "arguments[0].checked=true;"
                    "arguments[0].dispatchEvent(new Event('change',{bubbles:true}));",
                    radio,
                )
                selected = True
                break
        if not selected and organism_radio:
            self.driver.execute_script(
                "arguments[0].checked=true;", organism_radio[0]
            )

        submit = self._wait(
            EC.element_to_be_clickable((By.ID, "submitButton"))
        )
        submit.click()

        deadline = time.time() + self.timeout
        while time.time() < deadline:
            current_url = self.driver.current_url
            source = self.driver.page_source
            job_id = self._extract_job_id(current_url, source)
            if job_id:
                return job_id
            time.sleep(1)

        raise TimeoutException("SwissTargetPrediction job ID was not found")
