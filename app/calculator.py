def calculate_cagr(start_value, end_value, years):
    """Calculează Rata Anuală Compusă de Creștere (CAGR)."""
    if start_value is None or start_value <= 0 or end_value is None or years <= 0:
        return 0.0

    # Formula CAGR
    cagr = ((end_value / start_value) ** (1 / years)) - 1
    return cagr * 100  # Returnează ca procent


def calculate_pe_ratio(stock_price, eps):
    """
    Calculează raportul Preț/Venit (P/E Ratio).
    Returnează 'inf' dacă EPS este 0.
    """
    if stock_price is None or eps is None:
        return None

    if not isinstance(stock_price, (int, float)) or not isinstance(eps, (int, float)):
        
        raise TypeError("Prețul acțiunii și EPS trebuie să fie valori numerice.")

    if eps == 0:
        return float("inf")

    return round(stock_price / eps, 2)


def calculate_basic_ebitda_margin(ebitda, revenue):
    """
    Calculează Marja EBITDA: (EBITDA / Venituri) * 100.
    """
    if revenue is None or ebitda is None or revenue == 0:
        return 0.0

    if not isinstance(ebitda, (int, float)) or not isinstance(revenue, (int, float)):
        raise TypeError("EBITDA și Veniturile trebuie să fie valori numerice.")

    return round((ebitda / revenue) * 100, 2)


def calculate_projection_scenario(initial_data, user_assumptions):
    """
    Calculează proiecția pe 5 ani pe baza ipotezelor (creștere, marjă, P/E).
    """

    # Preluăm datele de start
    current_revenue = initial_data.get("revenue")
    current_net_income = initial_data.get("net_income")
    shares_outstanding = initial_data.get("shares_outstanding")

    if (
        current_revenue is None
        or current_net_income is None
        or shares_outstanding is None
    ):
        return {"error": "Date inițiale (Venit, Profit Net sau Acțiuni) lipsesc."}

    projections = []

    # Preluăm ipotezele utilizatorului
    rev_growth_rates = user_assumptions.get("rev_growth")
    net_inc_growth_rates = user_assumptions.get("net_inc_growth")
    pe_lows = user_assumptions.get("pe_low")
    pe_highs = user_assumptions.get("pe_high")

    if not all([rev_growth_rates, net_inc_growth_rates, pe_lows, pe_highs]):
        return {"error": "Lipsesc ipoteze din formular."}

    # Inițializăm variabilele
    last_year_revenue = current_revenue
    last_year_net_income = current_net_income

    # Iterăm pentru anii viitori
    for i in range(len(rev_growth_rates)):
        year_data = {}

        # 1. Venituri
        growth_rate_decimal = rev_growth_rates[i] / 100.0
        projected_revenue = last_year_revenue * (1 + growth_rate_decimal)
        year_data["revenue"] = projected_revenue

        # 2. Profit Net
        net_inc_growth_decimal = net_inc_growth_rates[i] / 100.0
        projected_net_income = last_year_net_income * (1 + net_inc_growth_decimal)
        year_data["net_income"] = projected_net_income

        # 3. Marjă Netă
        projected_net_margin = (
            (projected_net_income / projected_revenue) * 100
            if projected_revenue != 0
            else 0
        )
        year_data["net_margin"] = projected_net_margin

        # 4. EPS
        projected_eps = (
            projected_net_income / shares_outstanding if shares_outstanding != 0 else 0
        )
        year_data["eps"] = projected_eps

        # 5. Preț țintă (Low/High)
        year_data["price_low"] = projected_eps * pe_lows[i]
        year_data["price_high"] = projected_eps * pe_highs[i]

        # Pregătim pentru următoarea iterație
        last_year_revenue = projected_revenue
        last_year_net_income = projected_net_income
        projections.append(year_data)

    # Calculăm CAGR (începe din anul curent)
    current_eps = (
        current_net_income / shares_outstanding if shares_outstanding != 0 else 0
    )

    # Preluăm PE-urile pentru anul curent din formular
    current_pe_low = user_assumptions.get("current_pe_low", 20)
    current_pe_high = user_assumptions.get("current_pe_high", 30)

    start_price_low = current_eps * current_pe_low
    start_price_high = current_eps * current_pe_high

    cagr_results = {"low": [], "high": []}

    # Calculăm CAGR pentru fiecare an viitor (An 1, An 2, An 3, ...)
    for i in range(len(projections)):
        years = i + 1
        end_price_low = projections[i]["price_low"]
        end_price_high = projections[i]["price_high"]

        cagr_low = calculate_cagr(start_price_low, end_price_low, years)
        cagr_high = calculate_cagr(start_price_high, end_price_high, years)

        cagr_results["low"].append(cagr_low)
        cagr_results["high"].append(cagr_high)

    # Returnăm proiecțiile pe ani și CAGR-urile
    return projections, cagr_results
