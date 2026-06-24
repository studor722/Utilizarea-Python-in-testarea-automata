from flask import render_template
import yfinance as yf
import pandas as pd
from typing import Optional, Dict, Any, List


def get_financial_data(ticker_symbol: str) -> Optional[Dict[str, Any]]:
    """
    Extrage date financiare extinse (TTM și dashboard) pentru proiecții.
    Prioritizează datele TTM calculate din trimestre.
    """
    try:
        stock = yf.Ticker(ticker_symbol)
        info = stock.info
        financials = stock.financials  # Date Anuale (rezervă)
        quarterly_financials = stock.quarterly_income_stmt  # Sursă primară TTM

        if not info or financials.empty:
            print(f"Nu s-au găsit date pentru {ticker_symbol}.")
            return None

        # 1. Metrice Dashboard (Preluate din .info)

        ttm_pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        stock_price = info.get("regularMarketPrice")
        market_cap = info.get("marketCap")
        long_name = info.get("longName")
        shares_outstanding = info.get("sharesOutstanding")

        ttm_ps_ratio = info.get("priceToSalesTrailing12Months")
        gross_margin = info.get("grossMargins")
        net_margin = info.get("profitMargins")

        ttm_rev_growth = info.get("revenueGrowth")
        ttm_eps_growth = info.get("earningsQuarterlyGrowth")

        # 2. Baza de pornire TTM (Venit & Profit Net)

        ttm_revenue = 0
        ttm_net_income = 0

        # Calculează TTM folosind ultimele 4 trimestre
        if (
            not quarterly_financials.empty
            and "Total Revenue" in quarterly_financials.index
        ):
            # Suma Veniturilor din ultimele 4 trimestre
            ttm_revenue = quarterly_financials.loc["Total Revenue"].iloc[:4].sum()

            # Suma Profitului Net din ultimele 4 trimestre
            if "Net Income" in quarterly_financials.index:
                ttm_net_income = quarterly_financials.loc["Net Income"].iloc[:4].sum()

        # Soluție de rezervă: revino la ultimul an fiscal (FY) dacă TTM lipsește
        if ttm_revenue == 0 and not financials.empty:
            latest_year_data = financials.iloc[:, 0]
            ttm_revenue = latest_year_data.get("Total Revenue", 0)
            ttm_net_income = latest_year_data.get("Net Income", 0)

        if ttm_revenue == 0 or ttm_net_income == 0 or shares_outstanding is None:

            return None

        return {
            # Date pentru Tabloul de Bord
            "ttm_pe": ttm_pe,
            "forward_pe": forward_pe,
            "stock_price": stock_price,
            "market_cap": market_cap,
            "long_name": long_name,
            "shares_outstanding": shares_outstanding,
            "ttm_ps_ratio": ttm_ps_ratio,
            "gross_margin": gross_margin,
            "net_margin": net_margin,
            "ttm_rev_growth": ttm_rev_growth,
            "ttm_eps_growth": ttm_eps_growth,
            # Date de Bază TTM pentru Proiecții
            "revenue": ttm_revenue,
            "net_income": ttm_net_income,
        }

    except Exception as e:
        return (
            render_template(
                "error.html",
                message=f"Eroare la extragerea datelor cu yfinance pentru {ticker_symbol}: {e}",
            ),
            404,
        )


def get_historical_financials(
    ticker_symbol: str, periods: int = 8
) -> Optional[List[Dict[str, Any]]]:
    """
    Extrage un set unificat de date financiare istorice (trimestriale/anuale)
    pentru vizualizare (grafice).
    """
    stock = yf.Ticker(ticker_symbol)
    data_map = {}
    quarterly_mode = True

    try:
        # Încercăm trimestrial
        data_map["income"] = stock.quarterly_income_stmt
        data_map["balance"] = stock.quarterly_balance_sheet
        data_map["cash"] = stock.quarterly_cash_flow
        if data_map["income"].empty:
            raise ValueError("Quarterly data is empty")
    except Exception:
        quarterly_mode = False
        # Trecem la anual
        data_map["income"] = stock.financials
        data_map["balance"] = stock.balance_sheet
        data_map["cash"] = stock.cash_flow

    final_data = []
    try:
        if data_map["income"].empty:
            return None

        # Luăm ultimele N perioade (trimestre sau ani)
        recent_periods = (
            data_map["income"].T.tail(periods if quarterly_mode else 5).index
        )

        for period in recent_periods:
            row = {"period": str(period).split()[0]}

            # --- DATE VENITURI (Income Statement) ---
            revenue = (
                data_map["income"].loc["Total Revenue", period]
                if "Total Revenue" in data_map["income"].index
                else 0
            )
            net_income = (
                data_map["income"].loc["Net Income", period]
                if "Net Income" in data_map["income"].index
                else 0
            )
            gross_profit = (
                data_map["income"].loc["Gross Profit", period]
                if "Gross Profit" in data_map["income"].index
                else 0
            )
            operating_income = (
                data_map["income"].loc["Operating Income", period]
                if "Operating Income" in data_map["income"].index
                else 0
            )

            # Calcule marje
            row["Revenue"] = revenue
            row["Operating Income"] = operating_income
            row["Net Margin"] = (net_income / revenue) * 100 if revenue else 0
            row["Gross Margin"] = (gross_profit / revenue) * 100 if revenue else 0

            # --- DATE BILANȚ (Balance Sheet) ---
            if "balance" in data_map and period in data_map["balance"]:
                row["Current Assets"] = (
                    data_map["balance"].loc["Current Assets", period]
                    if "Current Assets" in data_map["balance"].index
                    else 0
                )
                row["Current Liabilities"] = (
                    data_map["balance"].loc["Current Liabilities", period]
                    if "Current Liabilities" in data_map["balance"].index
                    else 0
                )
                row["Shareholder Equity"] = (
                    data_map["balance"].loc["Stockholders Equity", period]
                    if "Stockholders Equity" in data_map["balance"].index
                    else 0
                )
                row["Cash"] = (
                    data_map["balance"].loc["Cash And Cash Equivalents", period]
                    if "Cash And Cash Equivalents" in data_map["balance"].index
                    else 0
                )
                row["Marketable Securities"] = (
                    data_map["balance"].loc["Marketable Securities", period]
                    if "Marketable Securities" in data_map["balance"].index
                    else 0
                )

                # Total Datorii (Termen Scurt + Termen Lung)
                short_debt = (
                    data_map["balance"].loc["Short Term Debt", period]
                    if "Short Term Debt" in data_map["balance"].index
                    else 0
                )
                long_debt = (
                    data_map["balance"].loc["Long Term Debt", period]
                    if "Long Term Debt" in data_map["balance"].index
                    else 0
                )
                row["Total Debt"] = short_debt + long_debt

            # --- DATE CASH FLOW ---
            if "cash" in data_map and period in data_map["cash"]:
                row["Free Cash Flow"] = (
                    data_map["cash"].loc["Free Cash Flow", period]
                    if "Free Cash Flow" in data_map["cash"].index
                    else 0
                )
                row["Operating Cash Flow"] = (
                    data_map["cash"].loc["Operating Cash Flow", period]
                    if "Operating Cash Flow" in data_map["cash"].index
                    else 0
                )

            if stock.info.get("sharesOutstanding"):
                row["Shares Outstanding TTM"] = stock.info["sharesOutstanding"]

            final_data.append(row)

        return final_data

    except Exception as e:
        return (
            render_template(
                "error.html",
                message=f"Eroare la extragerea datelor financiare istorice: {e}",
            ),
            404,
        )


def clean_data_dict(data_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Curăță NaN/None/N/A din dicționar și convertește valorile la float.
    """
    cleaned_dict = {}
    for key, value in data_dict.items():
        # Curățăm explicit string-urile care înseamnă "lipsă date"
        if value in ["N/A", "-", "null", "None"]:
            value = None

        if value is not None and not isinstance(value, str):
            # Valoare validă numerică
            cleaned_dict[key] = float(value)
        elif key in ["shares_outstanding", "revenue", "net_income"] and (
            value is None or value == 0
        ):
            # Date esențiale setate la 0.0 dacă lipsesc
            cleaned_dict[key] = 0.0
        elif value is not None:
            # Păstrăm alte string-uri valide (ex: Numele companiei)
            cleaned_dict[key] = value

    return cleaned_dict
