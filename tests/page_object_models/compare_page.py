from selenium.webdriver.common.by import By
from .base_page import BasePage


class ComparePage(BasePage):
    """
    Page Object Model pentru pagina de Comparație Acțiuni.
    """

    TICKER_INPUTS = (By.CSS_SELECTOR, ".ticker-input")
    COMPARE_BTN = (By.CSS_SELECTOR, "button.compare-button")

    def __init__(self, driver):
        super().__init__(driver)

    def fill_tickers(self, tickers):
        """
        Completează iterativ câmpurile formularului de comparație cu tickerele dorite.
        """
        inputs = self.find_all(self.TICKER_INPUTS)
        for i, ticker in enumerate(tickers):
            if i < len(inputs):
                inputs[i].clear()
                inputs[i].send_keys(ticker)

    def submit_comparison(self):
        """Apasă butonul pentru a genera comparația."""
        self.click(self.COMPARE_BTN)
