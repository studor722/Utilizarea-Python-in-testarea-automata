import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Folosim scope="session" pentru a inițializa driverul o singură dată pe sesiune, economisind timp la rularea testelor
@pytest.fixture(scope="session")
def driver():
    print("\n[Setup] Starting Headless Chrome Driver...")
    chrome_options = Options()

    chrome_options.add_argument("--start-maximized")

    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(10)

    yield driver

    print("\n[Teardown] Closing Driver...")
    driver.quit()


# Fixture pentru Date Mock (Backend Validation)
@pytest.fixture
def mock_financial_data():
    return {"revenue": 1000000, "net_income": 200000, "shares_outstanding": 50000}
