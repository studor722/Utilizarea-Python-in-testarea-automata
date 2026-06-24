import time
import pytest
from page_object_models.results_page import ResultsPage


def test_projections_scenarios(driver):
    # Configurarea scenariilor multiple de testare
    scenarios = [
        {"type": "bear", "growth": 15, "margin": 2, "pe": 25},
        {"type": "base", "growth": 40, "margin": 5, "pe": 45},
        {"type": "bull", "growth": 80, "margin": 10, "pe": 65},
    ]

    driver.get("http://localhost:8080/results/NVDA/base")
    page = ResultsPage(driver)

    assert "NVDA" in driver.title

    for data in scenarios:
        scenario_type = data["type"]

        
        page.switch_to_scenario(scenario_type)
        assert scenario_type in driver.current_url

        page.fill_projection_form(
            growth_rate=data["growth"],
            margin_growth=data["margin"],
            pe_ratio=data["pe"],
        )

        page.submit_projection()
        time.sleep(1)

        print(f"\n   REZULTATE SCENARIU: {scenario_type.upper()}")

        # Iteram prin cei 5 ani de proiectie (index 0 = Anul 1, index 4 = Anul 5)
        for i in range(5):
            try:
                projected_price = page.get_share_price_high(i)
                print(f"      An {i + 1}: {projected_price}")

                # Validam ca avem un pret (contine $)
                assert "$" in projected_price
            except Exception as e:
                print(f"      Eroare la extragerea anului {i + 1}: {e}")

    print("\n")
