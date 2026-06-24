import pytest
from unittest.mock import patch
from crawler import get_financial_data, clean_data_dict
import pandas as pd


# --- TEST CLEAN DATA ---
def test_clean_data_dict_logic():
    cleaned = clean_data_dict(
        {
            "revenue": None,
            "net_income": 0,
            "some_text": "N/A",
            "normal_val": 100,
        }
    )

    assert cleaned["revenue"] == 0.0
    assert cleaned["net_income"] == 0.0
    assert "some_text" not in cleaned or cleaned["some_text"] is None
    assert cleaned["normal_val"] == 100.0


@patch("crawler.yf.Ticker")
def test_get_financial_data(mock_ticker_class):
    """Verifică calculul TTM."""

    mock_stock = mock_ticker_class.return_value

    # Configurare date TTM pentru mock
    q_data = {"Total Revenue": [100, 100, 100, 100], "Net Income": [10, 10, 10, 10]}
    mock_stock.quarterly_income_stmt = pd.DataFrame(
        q_data, index=["Q1", "Q2", "Q3", "Q4"]
    ).T
    mock_stock.financials = pd.DataFrame({"Rev": [1]}, index=["2023"])

    mock_stock.info = {
        "trailingPE": 25.5,
        "sharesOutstanding": 1000,
        "regularMarketPrice": 150.0,
    }

    # Apelăm funcția reală
    data = get_financial_data("TEST")

    # Validăm rezultatele
    assert data is not None
    assert data["revenue"] == 400
    assert data["net_income"] == 40


@patch("crawler.yf.Ticker")
def test_get_financial_data_fallback_annual(mock_ticker_class):
    mock_stock = mock_ticker_class.return_value

    # Simulăm lipsa datelor trimestriale
    mock_stock.quarterly_income_stmt = pd.DataFrame()

    # Adăugăm date anuale
    annual_data = {"Total Revenue": [5000], "Net Income": [500]}
    mock_stock.financials = pd.DataFrame(annual_data).T
    mock_stock.info = {"sharesOutstanding": 100, "regularMarketPrice": 10}

    data = get_financial_data("FALLBACK")
    assert data["revenue"] == 5000


@patch("crawler.yf.Ticker")
def test_get_financial_data_not_found(mock_ticker_class):
    mock_stock = mock_ticker_class.return_value

    # Simulăm răspunsuri goale de la Yahoo Finance
    mock_stock.info = {}
    mock_stock.financials = pd.DataFrame()

    data = get_financial_data("INVALID")
    assert data is None
