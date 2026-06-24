import pytest
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from page_object_models.compare_page import ComparePage


def test_charts_scroll_and_compare_flow(driver):
    """Test E2E: cautare actiune, scroll grafice si comparatie multipla."""

    driver.get("http://localhost:8080/")

    search_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "ticker"))
    )
    search_input.clear()
    search_input.send_keys("AAPL")
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    WebDriverWait(driver, 10).until(EC.url_contains("/charts/AAPL"))

    charts = driver.find_elements(By.TAG_NAME, "img")

    # Scroll prin fiecare grafic
    for chart in charts:
        driver.execute_script(
            "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", chart
        )
        time.sleep(1)

    compare_link = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.LINK_TEXT, "Compare Stocks (Comparație)"))
    )
    driver.execute_script("arguments[0].click();", compare_link)

    print("Se introduc simbolurile acțiunilor.")

    WebDriverWait(driver, 10).until(EC.url_contains("/compare"))

    # Utilizare Page Object Model
    compare_page = ComparePage(driver)

    # Asteptam sa apara elementele pe ecran
    WebDriverWait(driver, 10).until(
        EC.presence_of_all_elements_located(ComparePage.TICKER_INPUTS)
    )

    # Completam formularele
    time.sleep(2)
    compare_page.fill_tickers(["AMD", "NVDA", "GOOGL"])
    compare_page.submit_comparison()

    # Verificam daca s-a incarcat coloana cu GOOGL
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'GOOGL')]"))
    )

    print("Comparatie generata cu succes.")
    time.sleep(5)
