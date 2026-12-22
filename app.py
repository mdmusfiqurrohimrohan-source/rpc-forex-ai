from flask import Flask, jsonify, render_template, request
from market_data import get_market_data
from smc_engine import analyze_smc
from ict_engine import analyze_ict
from technical_engine import analyze_technical
from risk_engine import analyze_risk

app = Flask(__name__)


@app.route("/sw.js")
def service_worker():
    response = app.send_static_file("sw.js")
    response.headers["Service-Worker-Allowed"] = "/"
    return response


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/analyze")
def analyze():
    symbol = request.args.get("symbol", "EUR/USD")
    timeframe = request.args.get("timeframe", "1min")

    allowed_timeframes = {
        "1min", "5min", "15min", "1h"
    }

    if timeframe not in allowed_timeframes:
        return jsonify({
            "success": False,
            "error": "Invalid timeframe"
        }), 400

    market = get_market_data(
        symbol=symbol,
        interval=timeframe,
        outputsize=200
    )

    if not market["success"]:
        return jsonify({
            "success": False,
            "error": market["error"]
        }), 400

    candles = market["candles"]

    smc = analyze_smc(candles)
    ict = analyze_ict(candles)
    technical = analyze_technical(candles)

    signals = [
        smc["signal"],
        ict["signal"],
        technical["signal"]
    ]

    buy_count = signals.count("BUY")
    sell_count = signals.count("SELL")

    final_signal = "WAIT"

    if buy_count >= 2 and sell_count == 0:
        final_signal = "BUY"

    elif sell_count >= 2 and buy_count == 0:
        final_signal = "SELL"

    confirmation = round(
        (
            smc.get("confirmation", 0)
            + ict.get("confirmation", 0)
            + technical.get("confirmation", 0)
        ) / 3
    )

    risk = analyze_risk(
        candles,
        final_signal,
        confirmation
    )

    return jsonify({
        "success": True,
        "symbol": symbol,
        "timeframe": timeframe,
        "signal": final_signal,
        "confirmation": confirmation,
        "risk": risk,
        "smc": smc,
        "ict": ict,
        "technical": technical,
        "latest_price": candles[-1]["close"],
        "candles_count": len(candles)
    })


@app.route("/api/status")
def status():
    return jsonify({
        "app": "RPC FOREX AI",
        "status": "online"
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
