import json
import os
import time
from pathlib import Path

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

if os.environ.get("RUN_NHS_LOGIN_INTEGRATION") != "1":  # pragma: no cover - integration guard
    pytest.skip(
        "Skipping NHS Login integration tests; set RUN_NHS_LOGIN_INTEGRATION=1 to enable.",
        allow_module_level=True,
    )

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
if os.environ.get("DB_HOST") == "db":
    os.environ["DB_HOST"] = "localhost"

from main import app  # noqa: E402
from utils.base_config import config as settings  # noqa: E402

NHS_LOGIN_API = settings.test_nhs_login_api
TEST_NHS_EMAIL = settings.test_nhs_email
TEST_NHS_PASSWORD = settings.test_nhs_password
TEST_NHS_OTP = settings.test_nhs_otp


def _build_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--ignore-certificate-errors")
    options.add_experimental_option(
        "prefs",
        {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.password_manager_leak_detection": False,
        },
    )
    options.set_capability("goog:loggingPrefs", {"performance": "ALL"})
    return webdriver.Chrome(options=options)


def _submit(field: WebElement) -> None:
    # The cookie banner has its own submit buttons, so use the one in this field's form.
    field.find_element(By.XPATH, "./ancestor::form//button[@type='submit']").click()


def _fill(wait: WebDriverWait, selector: str, value: str) -> None:
    field = wait.until(ec.element_to_be_clickable((By.CSS_SELECTOR, selector)))
    field.clear()
    field.send_keys(value)
    _submit(field)


def _handle_trust_device(driver: webdriver.Chrome) -> None:
    form = driver.find_element(By.CSS_SELECTOR, "main form")
    labels = form.find_elements(By.CSS_SELECTOR, "label[for]")
    radio_labels = [
        label
        for label in labels
        if form.find_elements(By.CSS_SELECTOR, f"input[type='radio']#{label.get_attribute('for')}")
    ]
    if radio_labels:
        choice = next(
            (label for label in radio_labels if label.text.strip().lower().startswith("no")),
            radio_labels[0],
        )
        choice.click()
    form.find_element(By.CSS_SELECTOR, "button[type='submit']").click()


def _callback_location(driver: webdriver.Chrome) -> str | None:
    callback_ids = set()
    for entry in driver.get_log("performance"):
        message = json.loads(entry["message"])["message"]
        method, params = message.get("method"), message.get("params", {})

        if method == "Network.requestWillBeSent":
            redirect = params.get("redirectResponse")
            if redirect and "/callback" in redirect.get("url", ""):
                location = redirect.get("headers", {}).get("Location")
                if location:
                    return location
            if "/callback" in params.get("request", {}).get("url", ""):
                callback_ids.add(params.get("requestId"))

        elif method == "Network.responseReceivedExtraInfo":
            if params.get("requestId") in callback_ids:
                headers = {k.lower(): v for k, v in params.get("headers", {}).items()}
                if headers.get("location"):
                    return headers["location"]

    return None


def _login_and_capture_token() -> str:
    driver = _build_driver()
    try:
        wait = WebDriverWait(driver, 25)
        driver.get(NHS_LOGIN_API)

        _fill(wait, "#user-email", TEST_NHS_EMAIL)
        _fill(wait, "#password-input", TEST_NHS_PASSWORD)
        _fill(wait, "#otp-input", TEST_NHS_OTP)

        location = None
        trust_device_handled = False
        for _ in range(30):
            location = _callback_location(driver)
            if location:
                break
            if "trust-device" in driver.current_url and not trust_device_handled:
                _handle_trust_device(driver)
                trust_device_handled = True
            time.sleep(1)
        else:
            raise Exception(f"Callback redirect not captured, last page: {driver.current_url}")
    finally:
        driver.quit()

    token = location.split("=")[-1]
    if not token:
        raise Exception(f"Token not found in redirect URI: {location}")
    return token


@pytest.fixture(scope="module")
def nhs_token() -> str:
    return _login_and_capture_token()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_nhs_login_token(client: TestClient, nhs_token: str):
    response = client.get("/v1/users", headers={"Authorization": f"Bearer {nhs_token}"})

    assert response.status_code == 200  # noqa: PLR2004
    assert "email" in response.json()
