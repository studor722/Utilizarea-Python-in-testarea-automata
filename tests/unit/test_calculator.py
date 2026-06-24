import pytest
from pytest import approx
from calculator import (
    calculate_cagr,
    calculate_pe_ratio,
    calculate_basic_ebitda_margin,
    calculate_projection_scenario,
)


# --- TESTE CAGR ---
@pytest.mark.parametrize(
    "start, end, years, expected",
    [
        (100, 200, 10, 7.177346253629313),  # Caz normal
        (100, 100, 5, 0.0),  # Nici o creștere
        (100, 50, 5, -12.944943670387588),  # Scădere
        (0, 100, 5, 0.0),  # Start 0
        (100, 200, 0, 0.0),  # Ani 0
        (None, 100, 5, 0.0),  # Input None
    ],
)
def test_calculate_cagr(start, end, years, expected):
    """Verifică formula de Rata Anuală Compusă de Creștere."""
    assert calculate_cagr(start, end, years) == expected


# --- TESTE PE RATIO ---
@pytest.mark.parametrize(
    "price, eps, expected",
    [
        (150, 5, 30.0), 
        (150.50, 3.2, 47.03), 
        (100, 0, float("inf")),  # EPS Zero
        (100, -5, -20.0),  
        (None, 5, None), 
        (100, None, None), 
    ],
)
def test_calculate_pe_ratio(price, eps, expected):
    """Verifică calculul raportului Preț/Venit."""
    assert calculate_pe_ratio(price, eps) == expected


def test_pe_ratio_type_error():
    """Verifică validarea tipurilor de date."""
    with pytest.raises(TypeError):
        calculate_pe_ratio("invalid", 10)


# --- TESTE EBITDA MARGIN ---
def test_ebitda_margin_calculation():
    assert calculate_basic_ebitda_margin(200, 1000) == 20.0
    assert calculate_basic_ebitda_margin(0, 1000) == 0.0
    assert calculate_basic_ebitda_margin(None, 1000) == 0.0
    # Caz diviziune la zero (Revenue 0)
    assert calculate_basic_ebitda_margin(100, 0) == 0.0


# --- TESTE PROIECȚII COMPLEXE ---
@pytest.fixture
def sample_initial_data():
    return {"revenue": 1000, "net_income": 100, "shares_outstanding": 50}


@pytest.fixture
def sample_assumptions():
    return {
        "rev_growth": [10, 10, 10, 10, 10],  # 10% creștere anuală
        "net_inc_growth": [20, 20, 20, 20, 20],  # 20% creștere profit
        "pe_low": [20] * 5,
        "pe_high": [30] * 5,
        "current_pe_low": 20,
        "current_pe_high": 30,
    }


def test_calculate_projection_flow(sample_initial_data, sample_assumptions):
    """Testează logica completă de proiecție pe 5 ani."""
    projections, cagr = calculate_projection_scenario(
        sample_initial_data, sample_assumptions
    )

    # 1. Verificăm structura
    assert len(projections) == 5
    assert "low" in cagr and "high" in cagr

    # 2. Verificăm calculele matematice pentru Anul 1
    # Venit: 1000 * 1.10 = 1100
    assert projections[0]["revenue"] == 1100
    # Profit: 100 * 1.20 = 120
    assert projections[0]["net_income"] == 120
    # EPS: 120 / 50 acțiuni = 2.4
    assert projections[0]["eps"] == 2.4
    # Preț Low: 2.4 * 20 PE = 48
    assert projections[0]["price_low"] == 48

    # 3. Verificăm propagarea (Anul 2 se bazează pe Anul 1)
    # Venit An 2: 1100 * 1.10 = 1210
    assert projections[1]["revenue"] == 1210


def test_projection_missing_data():
    """Verifică gestionarea erorilor când lipsesc date inițiale."""
    incomplete_data = {"revenue": 1000}  # Lipsesc net_income și shares
    dummy_assumptions = {}

    result = calculate_projection_scenario(incomplete_data, dummy_assumptions)
    assert "error" in result
