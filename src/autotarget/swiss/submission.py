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
PAGE_LOAD_TIMEOUT = 45


class SwissSubmission:
    """Submit one SMILES record to SwissTargetPrediction."""

    def __init__(self, driver, timeout: int = 30) -> None:
        self.driver = driver
        self.timeout = timeout

    def _wait(self, condition, timeout: int | None = None):
        return WebDriverWait(self.driver, timeout or self.timeout).until(condition)

    def _open_page(self) -> None:
        """Open Swiss without waiting for every external resource.

        The page can keep a tracking, statistics, or Ketcher resource pending.
        Selenium's default ``normal`` page-load strategy therefore may time
        out even though the SMILES form is already available.
        """
        try:
            self.driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
        except Exception:
            pass

        try:
            self.driver.get(SWISS_URL)
        except TimeoutException:
            # A pending resource does not necessarily prevent interaction.
            # Stop loading and wait for the form element explicitly.
            try:
                self.driver.execute_script("window.stop();")
            except Exception:
                pass

        self._wait(
            EC.presence_of_element_located((By.ID, "smilesBox")),
            timeout=PAGE_LOAD_TIMEOUT,
        )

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

    def _select_organism(self, organism: str) -> None:
        """Select the Swiss organism radio button.

        Swiss uses underscores in values, for example ``Homo_sapiens``.
        """
        organism_radio = self.driver.find_elements(
            By.CSS_SELECTOR, "input[name='organism']"
        )
        wanted = organism.strip().lower().replace(" ", "_")

        selected = False
        for radio in organism_radio:
            value = (radio.get_attribute("value") or "").strip().lower()
            if value == wanted or wanted in value or value in wanted:
                self.driver.execute_script(
                    """
                    const radio = arguments[0];
                    radio.checked = true;
                    radio.dispatchEvent(new Event('change', {bubbles: true}));
                    radio.dispatchEvent(new Event('click', {bubbles: true}));
                    """,
                    radio,
                )
                selected = True
                break

        if not selected and organism_radio:
            self.driver.execute_script(
                "arguments[0].checked = true;"
                "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
                organism_radio[0],
            )

    def _set_smiles(self, smiles: str) -> None:
        """Set SMILES and trigger the page's validation logic.

        The Swiss page enables ``#submitButton`` in ``checkForm()`` after an
        ``input`` event.  Ketcher may also consume the input asynchronously, so
        the page function is called explicitly after dispatching events.
        """
        smiles_box = self._wait(
            EC.presence_of_element_located((By.ID, "smilesBox"))
        )

        # A real keyboard input is important because the page binds an input
        # listener to the text field and may synchronize Ketcher.
        smiles_box.clear()
        smiles_box.send_keys(smiles)

        self.driver.execute_script(
            """
            const el = document.getElementById('smilesBox');
            el.value = arguments[0];
            el.dispatchEvent(new Event('input', {bubbles: true}));
            el.dispatchEvent(new Event('change', {bubbles: true}));
            el.dispatchEvent(new Event('keyup', {bubbles: true}));
            if (typeof checkForm === 'function') {
                checkForm();
            }
            """,
            smiles,
        )

        # Ketcher's asynchronous SMILES parsing can briefly overwrite or delay
        # validation.  Re-check the button state for a short period.
        deadline = time.time() + min(self.timeout, 15)
        while time.time() < deadline:
            enabled = self.driver.execute_script(
                """
                const el = document.getElementById('smilesBox');
                const btn = document.getElementById('submitButton');
                if (!el || !btn) return false;
                if (el.value !== arguments[0]) {
                    el.value = arguments[0];
                    el.dispatchEvent(new Event('input', {bubbles: true}));
                }
                if (typeof checkForm === 'function') checkForm();
                return !btn.disabled && el.value.trim().length > 0;
                """,
                smiles,
            )
            if enabled:
                return
            time.sleep(0.5)

        # Do not silently continue with an empty or disabled field.
        state = self.driver.execute_script(
            """
            const el = document.getElementById('smilesBox');
            const btn = document.getElementById('submitButton');
            return {
                value: el ? el.value : null,
                disabled: btn ? btn.disabled : null,
                hasCheckForm: typeof checkForm === 'function',
                url: window.location.href
            };
            """
        )
        raise TimeoutException(
            "SwissTargetPrediction did not enable the submit button. "
            f"Page state: {state}"
        )

    def _submit_form(self) -> None:
        """Submit using the page's own form handler, with a safe fallback."""
        try:
            self._wait(
                EC.element_to_be_clickable((By.ID, "submitButton")),
                timeout=5,
            )
            self.driver.execute_script(
                """
                const btn = document.getElementById('submitButton');
                if (btn && !btn.disabled) {
                    btn.click();
                    return true;
                }
                return false;
                """
            )
            return
        except TimeoutException:
            pass

        # The page's formSubmit() sets ioi=2 and calls myForm.submit().
        # This fallback is useful if the button remains covered or its click
        # handler is intercepted by browser automation.
        submitted = self.driver.execute_script(
            """
            const form = document.getElementById('myForm') || document.forms[0];
            const smiles = document.getElementById('smilesBox');
            if (!form || !smiles || !smiles.value.trim()) return false;
            const ioi = form.querySelector('input[name="ioi"]');
            if (ioi) ioi.value = '2';
            if (typeof formSubmit === 'function') {
                formSubmit();
            } else {
                form.submit();
            }
            return true;
            """
        )
        if not submitted:
            raise TimeoutException(
                "SwissTargetPrediction form could not be submitted; "
                "the SMILES field or form was not found."
            )

    def submit(self, smiles: str, organism: str = "Homo sapiens") -> str:
        if not smiles or not smiles.strip():
            raise ValueError("SMILES is empty")

        self._open_page()

        self._select_organism(organism)
        self._set_smiles(smiles)
        self._submit_form()

        deadline = time.time() + self.timeout
        while time.time() < deadline:
            current_url = self.driver.current_url
            source = self.driver.page_source
            job_id = self._extract_job_id(current_url, source)
            if job_id:
                return job_id
            time.sleep(1)

        raise TimeoutException("SwissTargetPrediction job ID was not found")
