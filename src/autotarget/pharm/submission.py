"""PharmMapper browser submission."""

from __future__ import annotations

import time
from pathlib import Path

try:
    from selenium.common.exceptions import TimeoutException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:  # Selenium is only needed for browser automation.
    TimeoutException = RuntimeError
    By = EC = WebDriverWait = None

PHARM_URL = "https://www.lilab-ecust.cn/pharmmapper/"


class PharmMapperSubmission:
    """Submit one SDF file through the PharmMapper web form."""

    def __init__(self, driver, timeout: int = 30) -> None:
        self.driver = driver
        self.timeout = timeout

    def _wait(self, condition, timeout: int | None = None):
        return WebDriverWait(self.driver, timeout or self.timeout).until(condition)

    def submit(
        self,
        sdf_file: str | Path,
        email: str,
        description: str = "autotarget PharmMapper prediction",
    ) -> str:
        sdf_file = Path(sdf_file).resolve()
        if not sdf_file.exists():
            raise FileNotFoundError(f"SDF file does not exist: {sdf_file}")

        self.driver.get(PHARM_URL)
        self._wait(EC.presence_of_element_located((By.ID, "i0")))

        upload = self.driver.find_element(By.ID, "i0")
        upload.send_keys(str(sdf_file))

        # First submit moves to Step 2.
        first_submit = self._wait(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
        )
        first_submit.click()
        self._wait(
            EC.presence_of_element_located(
                (By.XPATH, "//h3[contains(text(), 'Step 2')]")
            )
        )

        email_input = self._wait(EC.presence_of_element_located((By.ID, "i1")))
        email_input.clear()
        email_input.send_keys(email)

        description_input = self._wait(EC.presence_of_element_located((By.ID, "i2")))
        description_input.clear()
        description_input.send_keys(description)

        # Human proteins are selected with #i10. JavaScript click is more
        # robust when the visible label overlays the checkbox.
        self.driver.execute_script(
            "const el=document.getElementById('i10');"
            "el.checked=true;"
            "el.dispatchEvent(new Event('change',{bubbles:true}));"
            "el.click();"
        )

        final_submit = self._wait(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='btn']"))
        )
        final_submit.click()

        # Job ID may appear in #mid immediately or after a short redirect.
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            try:
                mid = self.driver.find_element(By.ID, "mid")
                job_id = mid.get_attribute("value") or mid.text.strip()
                if job_id:
                    return job_id
            except Exception:
                pass
            time.sleep(1)

        raise TimeoutException("PharmMapper job ID was not found after submission")
