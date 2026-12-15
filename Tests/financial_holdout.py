"""Deterministic synthetic financial tables, independent of the development set and OCR."""
from decimal import Decimal
from random import Random

# In each pair of rounds, every business scenario appears twice with new
# figures and different typography. No two rounds share an image.
STYLES = (
    ("Georgia", 20, "ledger"), ("ArialMT", 17, "compact"),
    ("Verdana", 18, "navy"), ("HelveticaNeue", 22, "bands"),
    ("TimesNewRomanPSMT", 19, "rules"), ("ArialMT", 16, "tilt"),
    ("HelveticaNeue", 17, "faded"), ("Georgia", 16, "jpeg"),
    ("Verdana", 16, "plain"), ("TimesNewRomanPSMT", 22, "ledger"),
    ("ArialMT", 21, "grid"), ("Georgia", 17, "navy"),
    ("HelveticaNeue", 19, "compact"), ("TimesNewRomanPSMT", 18, "copy"),
)

# Slug, first heading, row labels, schedule, and number convention.
SCENARIOS = (
    ("retail", "Net sales", "Stores|Web|Partners|Returns|Total sales", "net", "usd"),
    ("subscriptions", "USD millions", "Monthly|Annual|Enterprise|Services|Revenue", "rounded", "whole"),
    ("transport", "Freight", "Air|Sea|Road|Rail|Total", "sum", "gbp"),
    ("clinic", "Operating costs", "Payroll|Supplies|Rent|Payroll taxes|Utilities|Total", "sum", "usd"),
    ("workers", "Hours", "Regular|Overtime|Training|Leave|Total hours", "sparse", "tenth"),
    ("bank", "Loan book", "Residential|Commercial|Personal|Loss reserve|Net loans", "net", "whole"),
    ("fund", "Net return", "Domestic|International|Private credit|Real assets|Cash", "rate", "percent"),
    ("bonds", "Yield", "Government|Corporate|Municipal|High yield", "rate", "yield"),
    ("margins", "Results", "Revenue|Cost of goods|Gross profit|Gross margin", "margin", "usd"),
    ("credit", "Debt service", "Principal|Interest|Fees|Penalties|Total due", "sparse", "gbp"),
    ("factory", "Unit economics", "Retail price|Materials|Labour|Overhead|Unit profit", "profit", "usd"),
    ("contract", "In thousands", "New orders|Renewals|Cancellations|Net bookings", "net", "whole"),
    ("canada", "CAD", "Ontario|Quebec|Alberta|Manitoba|Nova Scotia|Total", "sum", "decimal"),
    ("uk", "GBP millions", "England|Wales|Scotland|Northern Ireland|Group", "rounded", "tenth"),
    ("italy", "Importi", "Consulenza|Servizi|Materiali|Sconti|Totale", "net", "euro"),
    ("france", "EUR", "Ventes|Licences|Services|Retours|Total", "net", "fr"),
    ("germany", "Umsatz", "Berlin|Bremen|Hamburg|Köln|München|Summe", "sum", "eu"),
    ("spain", "Resultado", "Ventas|Costes|Beneficio bruto|Margen bruto", "margin", "eu"),
    ("switzerland", "CHF", "Bern|Genève|Zürich|Lugano|Total", "sum", "ch"),
    ("portugal", "Custos", "Salários|Rendas|Viagens|Serviços|Total", "sparse", "fr"),
    ("japan", "JPY", "Tokyo|Osaka|Kyoto|Nagoya|Total", "sum", "yen"),
    ("australia", "AUD", "Sydney|Brisbane|Perth|Melbourne|Total", "sparse", "decimal"),
    ("brazil", "BRL", "Receita|Custos|Lucro bruto|Margem bruta", "margin", "eu"),
    ("nordic", "SEK", "Stockholm|Göteborg|Malmö|Uppsala|Totalt", "sum", "fr"),
    ("mexico", "MXN", "Ventas|Materiales|Salarios|Servicios|Beneficio", "profit", "decimal"),
)

PERIODS = (
    ("2025", "2024", "2023", "2022", "2021"),
    ("FY 2022", "FY 2023", "FY 2024", "FY 2025", "FY 2026"),
    ("Q1", "Q2", "Q3", "Q4", "Q1E"),
    ("Jan", "Feb", "Mar", "Apr", "May"),
    ("Actual", "Budget", "Prior", "Plan", "Forecast"),
    ("Jun 22", "Jun 23", "Jun 24", "Jun 25", "Jun 26"),
)


def figures(kind, count, fmt, rng):
    """Generate signed quantities in units of the last displayed digit."""
    parts = [rng.randint(1000, 980000) for _ in range(count-1)]
    if kind == "rate":
        return [(rng.randint(-1500, 3400) if fmt == "percent" else rng.randint(30, 9800), fmt)
                for _ in range(count)]
    if kind == "margin":
        sales, cost = parts[0] + parts[1], parts[1]
        profit = sales - cost
        return [(sales, fmt), (cost, fmt), (profit, fmt),
                (round(Decimal(profit) * 10000 / sales), "percent")]
    if kind == "net":
        parts[-1] = -rng.randint(1, min(parts[:-1]))
    if kind == "profit":
        parts = [rng.randint(250, 5500) for _ in parts]
        parts[0] = sum(parts[1:]) + rng.randint(-150, 500)
        parts[1:] = [-v for v in parts[1:]]
    if kind == "sparse":
        parts[-1] = rng.choice((None, 0, rng.randint(1, 100)))
    total = sum(x for x in parts if x is not None)
    if kind == "rounded":
        # Rounding each positive component up or down by 0.3 display units
        # creates a one-unit discrepancy when the unrounded total is rounded.
        total = round(Decimal(total) + rng.choice((-1, 1)) * Decimal("0.3") * len(parts))
    return [(value, fmt) for value in (*parts, total)]


def printed(units, fmt, minus):
    if units is None:
        return "", None
    places = {"whole": 0, "yen": 0, "tenth": 1, "yield": 3}.get(fmt, 2)
    amount = Decimal(units).scaleb(-places)
    text = format(abs(amount), f",.{places}f")
    if fmt in ("eu", "euro", "eu-percent"):
        text = text.translate(str.maketrans(".,", ",."))
    elif fmt == "fr":
        text = text.replace(",", "\u202f").replace(".", ",")
    elif fmt == "ch":
        text = text.replace(",", "’")
    prefix = {"usd": "$", "gbp": "£", "yen": "¥", "euro": "€"}.get(fmt, "")
    text = prefix + text
    if fmt in ("percent", "yield", "eu-percent"):
        amount /= 100
        text += "%"
    if units < 0:
        text = minus + text if minus else f"({text})"
    return text, str(amount)


def holdout_cases():
    for round_index in range(len(STYLES)):
        for index, (slug, heading, rows, kind, fmt) in enumerate(SCENARIOS):
            name = f"holdout-{round_index:02}-{slug}"
            rng = Random(name)
            labels = rows.split("|")
            font, size, effect = STYLES[(index + round_index) % len(STYLES)]
            width = 2 + (index + round_index) % 4
            periods = PERIODS[(index + 5*round_index) % len(PERIODS)][:width]
            cells = [[heading, *periods], *[[label] for label in labels]]
            targets = [[] for _ in labels]
            minus = ("", "-", "−")[round_index % 3]
            for _ in periods:
                amounts = figures(kind, len(labels), fmt, rng)
                for row, refs, (value, form) in zip(cells[1:], targets, amounts, strict=True):
                    if form == "percent" and fmt == "eu":
                        form = "eu-percent"
                    text, target = printed(value, form, minus)
                    row.append(text)
                    refs.append(target)
            yield name, dict(cells=cells, targets=targets, font=font, size=size, effect=effect)
