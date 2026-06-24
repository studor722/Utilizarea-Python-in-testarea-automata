from flask import Flask, render_template, request, redirect, url_for, session, send_file
from calculator import calculate_projection_scenario, calculate_cagr
from crawler import get_financial_data, get_historical_financials, clean_data_dict
import os
import copy

# Importuri pentru Grafice
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from io import BytesIO
import base64
import numpy as np

app = Flask(__name__)
app.secret_key = os.urandom(24)

YEARS_OF_PROJECTION = 5

# FUNCTII AJUTATOARE
def get_empty_scenario(years=YEARS_OF_PROJECTION):
    # Returnează un dicționar cu ipoteze goale
    return {
        "current_pe_low": "",
        "current_pe_high": "",
        "rev_growth": [""] * years,
        "net_inc_growth": [""] * years,
        "pe_low": [""] * years,
        "pe_high": [""] * years,
    }


def format_y_axis(value, pos):
    # Formatează axa Y (M, B, T)
    if value >= 1e12:
        return f"${value * 1e-12:.1f}T"
    if value >= 1e9:
        return f"${value * 1e-9:.1f}B"
    if value >= 1e6:
        return f"${value * 1e-6:.1f}M"
    return f"${value:.0f}"


def generate_chart_base64(
    data, metric_keys, title, y_label, chart_type="bar", is_percent=False
):
    # Generează graficul (linii sau bare) și îl encodează în base64 pentru HTML
    if not data or not metric_keys:
        return None

    fig, ax = plt.subplots(figsize=(10, 5))
    periods = [d["period"] for d in data][::-1]

    if chart_type == "line":
        for i, key in enumerate(metric_keys):
            values = [d.get(key, 0) for d in data][::-1]
            (line,) = ax.plot(periods, values, label=key, marker="o")
            for p, v in zip(periods, values):
                formatted_v = f"{v:.1f}%" if is_percent else format_y_axis(v, None)
                ax.annotate(
                    formatted_v.replace("$", ""),
                    (p, v),
                    textcoords="offset points",
                    xytext=(0, 10),
                    ha="center",
                    fontsize=8,
                    color=line.get_color(),
                )
        ax.legend(loc="upper left")

    elif chart_type == "bar":
        if len(metric_keys) == 1:
            key = metric_keys[0]
            values = [d.get(key, 0) for d in data][::-1]
            colors = ["red" if v < 0 else "green" for v in values]
            bars = ax.bar(periods, values, color=colors)
            for bar in bars:
                height = bar.get_height()
                formatted_h = (
                    f"{height:.1f}%"
                    if is_percent
                    else format_y_axis(height, None).replace("$", "")
                )
                ax.annotate(
                    formatted_h,
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3 if height >= 0 else -10),
                    textcoords="offset points",
                    ha="center",
                    va="bottom" if height >= 0 else "top",
                    fontsize=8,
                )
        else:
            width = 0.8 / len(metric_keys)
            x = np.arange(len(periods))

            for i, key in enumerate(metric_keys):
                values = [d.get(key, 0) for d in data][::-1]
                ax.bar(x + i * width, values, width, label=key)
            plt.xticks(x + (len(metric_keys) - 1) * width / 2, periods)
            ax.legend(loc="upper left")

    ax.set_title(title)
    ax.set_ylabel(y_label)
    plt.xticks(rotation=45, ha="right")

    if not is_percent:
        formatter = plt.FuncFormatter(format_y_axis)
        ax.yaxis.set_major_formatter(formatter)
    else:
        ax.set_ylim([-5, 105])

    plt.tight_layout()

    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.read()).decode("utf-8")
    return image_base64


# RUTARI PRINCIPALE
@app.route("/", methods=["GET"])
def index():
    """Ruta de căutare inițială."""
    return render_template("index.html")


@app.route("/charts/<ticker>")
def show_charts(ticker):
    """Ruta pentru vizualizarea grafică extinsă."""

    session["current_context_ticker"] = ticker.upper()

    try:
        raw_initial_data = get_financial_data(ticker)
    except Exception:
        return (
            render_template(
                "error.html",
                message=f"Eroare la extragerea datelor brute pentru {ticker}.",
            ),
            404,
        )

    initial_data = clean_data_dict(raw_initial_data)

    historical_data = get_historical_financials(ticker)

    if not historical_data:
        return render_template("charts.html", ticker=ticker, charts=[])

    charts_config = [
        {
            "title": "Revenue (Venituri Totale)",
            "metric": ["Revenue"],
            "y_label": "Venit ($)",
            "type": "bar",
            "is_percent": False,
        },
        {
            "title": "Operating Income (Venit Operațional)",
            "metric": ["Operating Income"],
            "y_label": "Venit Operațional ($)",
            "type": "bar",
            "is_percent": False,
        },
        {
            "title": "Gross Margin vs Net Margin",
            "metric": ["Gross Margin", "Net Margin"],
            "y_label": "Marjă (%)",
            "type": "line",
            "is_percent": True,
        },
        {
            "title": "Operating Cash Flow & Free Cash Flow",
            "metric": ["Operating Cash Flow", "Free Cash Flow"],
            "y_label": "Flux de Numerar ($)",
            "type": "bar",
            "is_percent": False,
        },
        {
            "title": "Current Assets vs Current Liabilities",
            "metric": ["Current Assets", "Current Liabilities"],
            "y_label": "Valoare ($)",
            "type": "line",
            "is_percent": False,
        },
        {
            "title": "Cash, Securities & Debt",
            "metric": ["Cash", "Marketable Securities", "Total Debt"],
            "y_label": "Valoare ($)",
            "type": "bar",
            "is_percent": False,
        },
        {
            "title": "Shareholder Equity (Capital Propriu)",
            "metric": ["Shareholder Equity"],
            "y_label": "Valoare ($)",
            "type": "bar",
            "is_percent": False,
        },
    ]

    charts_list = []
    for config in charts_config:
        try:
            chart_base64 = generate_chart_base64(
                historical_data,
                config["metric"],
                config["title"],
                config["y_label"],
                config["type"],
                config["is_percent"],
            )
            if chart_base64:
                charts_list.append({"title": config["title"], "image": chart_base64})
        except Exception as e:
            print(f"Eroare la generarea graficului {config['title']}: {e}")

    return render_template(
        "charts.html",
        ticker=ticker,
        charts=charts_list,
        historical_data=historical_data,
        initial_data=initial_data,
    )


@app.route("/results/<ticker>/<scenario>", methods=["GET", "POST"])
def show_results(ticker, scenario):
    """Ruta principală de proiecții (gestionează GET/POST și sesiunea)."""

    if scenario not in ["bear", "base", "bull"]:
        scenario = "base"

    session_key = f"{ticker}_{scenario}_assumptions"

    # 1. EXTRAGE ȘI CURĂȚĂ DATELE FINANCIARE BRUTE
    try:
        raw_initial_data = get_financial_data(ticker)
    except Exception:
        return (
            render_template(
                "error.html",
                message=f"Eroare la extragerea datelor brute pentru {ticker}.",
            ),
            404,
        )

    initial_data = clean_data_dict(raw_initial_data)
    dashboard_metrics = copy.deepcopy(initial_data)

    # 2. CALCULEAZĂ DATELE STATICE PENTRU ANUL CURENT
    current_year = {}
    current_year["revenue"] = initial_data.get("revenue", 0)
    current_year["net_income"] = initial_data.get("net_income", 0)

    current_year["net_margin"] = 0
    if current_year["revenue"] != 0:
        current_year["net_margin"] = (
            current_year["net_income"] / current_year["revenue"]
        ) * 100

    current_year["eps"] = 0
    if initial_data.get("shares_outstanding", 0) != 0:
        current_year["eps"] = current_year["net_income"] / initial_data.get(
            "shares_outstanding"
        )

    # 3. GESTIONARE INPUTURI
    assumptions = {}
    projections = []
    cagr_results = {"low": [], "high": []}

    if request.method == "POST":
        try:
            # Preluăm inputurile utilizatorului din formular
            assumptions = {
                "current_pe_low": float(request.form.get("current_pe_low") or 0.0),
                "current_pe_high": float(request.form.get("current_pe_high") or 0.0),
                "rev_growth": [
                    float(x or 0.0) for x in request.form.getlist("rev_growth")
                ],
                "net_inc_growth": [
                    float(x or 0.0) for x in request.form.getlist("net_inc_growth")
                ],
                "pe_low": [float(x or 0.0) for x in request.form.getlist("pe_low")],
                "pe_high": [float(x or 0.0) for x in request.form.getlist("pe_high")],
            }
            session[session_key] = assumptions
            projections, cagr_results = calculate_projection_scenario(
                initial_data, assumptions
            )

        except (ValueError, TypeError):
            # Dacă eșuează conversia (input invalid), reinițializăm cu ipoteze goale
            assumptions = get_empty_scenario()

    else:
        # La cerere GET, încărcăm din sesiune sau dăm ipoteze goale
        if session.get(session_key):
            assumptions = session[session_key]
            projections, cagr_results = calculate_projection_scenario(
                initial_data, assumptions
            )
        else:
            assumptions = get_empty_scenario()

    # 4. CALCULĂ PREȚUL CURENT
    current_pe_low = float(assumptions.get("current_pe_low") or 0.0)
    current_pe_high = float(assumptions.get("current_pe_high") or 0.0)

    current_year["price_low"] = current_year["eps"] * current_pe_low
    current_year["price_high"] = current_year["eps"] * current_pe_high

    # 5. AFIȘEAZĂ PAGINA
    return render_template(
        "results.html",
        ticker=ticker,
        dashboard=dashboard_metrics,
        current_year=current_year,
        projections=projections,
        assumptions=assumptions,
        cagr_results=cagr_results,
        years_of_projection=YEARS_OF_PROJECTION,
        active_scenario=scenario,
    )


@app.route("/compare", methods=["GET"])
def compare_stocks():
    """Ruta pentru comparația acțiunilor."""

    # Colectăm tickerele din input-urile formularului sau folosim default-ul
    tickers_from_form = []

    for i in range(1, 6):
        ticker_val = request.args.get(f"ticker_{i}")
        if ticker_val:
            tickers_from_form.append(ticker_val.upper())

    if tickers_from_form:
        tickers = tickers_from_form
    else:
        # Folosim tickerele din query string sau default
        tickers = request.args.get("tickers", "AAPL,MSFT,NVDA").upper().split(",")

    comparison_results = {}

    for ticker in tickers:
        if not ticker:
            continue

        try:
            initial_data = get_financial_data(ticker)
            comparison_results[ticker] = clean_data_dict(initial_data)
        except Exception:
            comparison_results[ticker] = None

    # Prioritizăm ticker-ul din Sesiune pentru navigație
    current_context_ticker = session.get("current_context_ticker")

    if not current_context_ticker and tickers and tickers[0]:
        # Dacă nu e în sesiune, folosim primul ticker din lista de comparație
        current_context_ticker = tickers[0]
    elif not current_context_ticker:
        # Fallback
        current_context_ticker = "AAPL"

    return render_template(
        "compare.html",
        tickers=tickers,
        results=comparison_results,
        current_context_ticker=current_context_ticker,
    )


if __name__ == "__main__":
    app.run(debug=True, port=8080)
