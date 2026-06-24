import pytest
from unittest.mock import patch
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test_key"
    with app.test_client() as client:
        yield client


@pytest.fixture
def mock_crawler_data():
    return {
        "revenue": 1000000.0,
        "net_income": 200000.0,
        "shares_outstanding": 50000,
        "stock_price": 150.0,
        "ttm_pe": 25.0,
        "long_name": "Apple Test Inc.",
    }


def test_index_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"<!DOCTYPE html>" in response.data


@patch("app.get_financial_data")
def test_results_route_success(mock_get_data, client, mock_crawler_data):
    mock_get_data.return_value = mock_crawler_data
    response = client.get("/results/AAPL/base")

    assert response.status_code == 200
    assert b"1000000" in response.data


@patch("app.get_financial_data")
def test_results_post_scenario(mock_get_data, client, mock_crawler_data):
    mock_get_data.return_value = mock_crawler_data

    form_data = {
        "rev_growth": ["10"] * 5,
        "pe_low": ["20"] * 5,
        "pe_high": ["30"] * 5,
        "net_inc_growth": ["15"] * 5,
        "current_pe_low": "25",
        "current_pe_high": "35",
    }

    response = client.post("/results/AAPL/base", data=form_data, follow_redirects=True)

    assert response.status_code == 200
    assert b"Base Case" in response.data


@patch("app.get_financial_data")
def test_compare_route(mock_get_data, client):
    mock_complet = {
        "revenue": 500000,
        "net_income": 50000,
        "shares_outstanding": 10000,
        "market_cap": 1000000,
        "stock_price": 100.0,
        "ttm_pe": 20.0,
        "forward_pe": 25.0,
        "net_margin": 0.1,
        "ttm_rev_growth": 0.1,
    }

    mock_get_data.return_value = mock_complet
    response = client.get("/compare?tickers=AAPL,MSFT")

    assert response.status_code == 200
    assert b"$1.0M" in response.data
