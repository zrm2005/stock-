from flask import Flask, render_template, request
import csv
import os
from datetime import datetime
import requests
import plotly.graph_objs as go
import plotly.io as pio

app = Flask(__name__)

API_KEY = "PUT_YOUR_ALPHA_VANTAGE_KEY_HERE"


def load_stock_symbols():
    symbols = []
    csv_path = "stocks.csv"

    if os.path.exists(csv_path):
        with open(csv_path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                symbol = row.get("Symbol")
                if symbol:
                    symbols.append(symbol.strip())
    return sorted(symbols)


def validate_inputs(symbol, chart_type, time_series, start_date, end_date, valid_symbols):
    errors = []

    if symbol not in valid_symbols:
        errors.append("Invalid stock symbol.")

    if chart_type not in ["line", "bar"]:
        errors.append("Invalid chart type.")

    valid_series = [
        "TIME_SERIES_DAILY",
        "TIME_SERIES_WEEKLY",
        "TIME_SERIES_MONTHLY"
    ]
    if time_series not in valid_series:
        errors.append("Invalid time series.")

    try:
        start_obj = datetime.strptime(start_date, "%Y-%m-%d")
    except ValueError:
        errors.append("Invalid start date format.")
        start_obj = None

    try:
        end_obj = datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        errors.append("Invalid end date format.")
        end_obj = None

    if start_obj and end_obj and end_obj < start_obj:
        errors.append("End date must be after start date.")

    return errors


def get_alpha_vantage_data(symbol, time_series):
    url = "https://www.alphavantage.co/query"
    params = {
        "function": time_series,
        "symbol": symbol,
        "apikey": API_KEY
    }

    response = requests.get(url, params=params)
    return response.json()


def extract_time_series_data(api_data, time_series, start_date, end_date):
    series_key_map = {
        "TIME_SERIES_DAILY": "Time Series (Daily)",
        "TIME_SERIES_WEEKLY": "Weekly Time Series",
        "TIME_SERIES_MONTHLY": "Monthly Time Series"
    }

    key = series_key_map.get(time_series)
    if key not in api_data:
        return [], []

    stock_data = api_data[key]
    dates = []
    prices = []

    start_obj = datetime.strptime(start_date, "%Y-%m-%d")
    end_obj = datetime.strptime(end_date, "%Y-%m-%d")

    for date_str in sorted(stock_data.keys()):
        current_date = datetime.strptime(date_str, "%Y-%m-%d")
        if start_obj <= current_date <= end_obj:
            dates.append(date_str)
            prices.append(float(stock_data[date_str]["4. close"]))

    return dates, prices


def create_chart(dates, prices, symbol, chart_type):
    if not dates or not prices:
        return None

    if chart_type == "line":
        fig = go.Figure(data=go.Scatter(x=dates, y=prices, mode="lines", name=symbol))
    else:
        fig = go.Figure(data=go.Bar(x=dates, y=prices, name=symbol))

    fig.update_layout(
        title=f"{symbol} Stock Data",
        xaxis_title="Date",
        yaxis_title="Closing Price",
        template="plotly_white"
    )

    return pio.to_html(fig, full_html=False)


@app.route("/", methods=["GET", "POST"])
def index():
    symbols = load_stock_symbols()
    chart_html = None
    errors = []

    if request.method == "POST":
        symbol = request.form.get("symbol", "").strip()
        chart_type = request.form.get("chart_type", "").strip()
        time_series = request.form.get("time_series", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()

        errors = validate_inputs(symbol, chart_type, time_series, start_date, end_date, symbols)

        if not errors:
            api_data = get_alpha_vantage_data(symbol, time_series)
            dates, prices = extract_time_series_data(api_data, time_series, start_date, end_date)

            if dates and prices:
                chart_html = create_chart(dates, prices, symbol, chart_type)
            else:
                errors.append("No stock data found for that date range.")

    return render_template("index.html", symbols=symbols, chart_html=chart_html, errors=errors)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)