from selenium.webdriver.common.by import By
from .base_page import BasePage
import time


class ResultsPage(BasePage):

    # --- LOCATORI NOI PENTRU TAB-URI ---
    # Folosim CSS Selector pentru că e precis: a.btn-bear, a.btn-base, etc.
    BTN_BEAR = (By.CSS_SELECTOR, "a.btn-bear")
    BTN_BASE = (By.CSS_SELECTOR, "a.btn-base")
    BTN_BULL = (By.CSS_SELECTOR, "a.btn-bull")

    # Mapez string-urile la locatori pentru a fi ușor de folosit în test
    SCENARIO_MAP = {"bear": BTN_BEAR, "base": BTN_BASE, "bull": BTN_BULL}

    def switch_to_scenario(self, scenario_name: str):
        """
        Dă click pe tab-ul scenariului dorit (bear, base, bull).
        """
        scenario_name = scenario_name.lower()
        if scenario_name not in self.SCENARIO_MAP:
            raise ValueError(f"Eroare: {scenario_name} nu există!")

        print(f"\nSe completează scenariul: {scenario_name.upper()}...")
        self.click(self.SCENARIO_MAP[scenario_name])

    # Acestea returnează o LISTĂ de elemente (pentru fiecare an proiectat)
    REV_GROWTH_INPUTS = (By.NAME, "rev_growth")
    NET_INC_GROWTH_INPUTS = (By.NAME, "net_inc_growth")

    # Input-uri pentru anii viitori (listă)
    PE_LOW_INPUTS = (By.NAME, "pe_low")
    PE_HIGH_INPUTS = (By.NAME, "pe_high")

    # Input-uri pentru anul curent (input-uri unice)
    CURRENT_PE_LOW = (By.NAME, "current_pe_low")
    CURRENT_PE_HIGH = (By.NAME, "current_pe_high")

    CALCULATE_BTN = (By.ID, "calculate_button")

    def _fill_input_list(self, locator, value):
        """Completează o listă de input-uri (ex: pentru Anul 1, Anul 2...)"""
        inputs = self.driver.find_elements(*locator)
        for input_field in inputs:
            input_field.clear()
            input_field.send_keys(str(value))

    def fill_projection_form(self, growth_rate, margin_growth, pe_ratio):
        """Completează formularul complex din HTML"""

        # 1. Completăm listele pentru anii viitori (An 1 - An 5)
        self._fill_input_list(self.REV_GROWTH_INPUTS, growth_rate)
        self._fill_input_list(self.NET_INC_GROWTH_INPUTS, margin_growth)
        self._fill_input_list(self.PE_LOW_INPUTS, pe_ratio)
        self._fill_input_list(self.PE_HIGH_INPUTS, pe_ratio + 5)

        # 2. Completăm și câmpurile pentru "Anul Curent" (Current Year PE)
        curr_pe_low = self.driver.find_element(*self.CURRENT_PE_LOW)
        curr_pe_low.clear()
        curr_pe_low.send_keys(str(pe_ratio))

        curr_pe_high = self.driver.find_element(*self.CURRENT_PE_HIGH)
        curr_pe_high.clear()
        curr_pe_high.send_keys(str(pe_ratio + 5))

    def submit_projection(self):
        # Scroll până la buton și click
        btn = self.driver.find_element(*self.CALCULATE_BTN)
        self.driver.execute_script("arguments[0].scrollIntoView();", btn)
        time.sleep(0.5)
        btn.click()

    def get_share_price_high(self, year_index):
        """
        Extrage prețul estimat.
        HTML-ul tău: <td class="result-cell price-high"><strong>$150.00</strong></td>
        """
        # Căutăm celulele care au clasa 'price-high' și un tag 'strong' înăuntru
        price_cells = self.driver.find_elements(By.CSS_SELECTOR, ".price-high strong")

        # Debugging
        if not price_cells:
            time.sleep(1)
            price_cells = self.driver.find_elements(
                By.CSS_SELECTOR, ".price-high strong"
            )

        # Logica indexării:
        # Elementul 0 din listă = Anul Curent (FY)
        # Elementul 1 din listă = Anul 1 (Proiecție)
        target_index = year_index + 1

        if len(price_cells) > target_index:
            return price_cells[target_index].text

        return "Not Found"
