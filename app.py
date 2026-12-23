
from flask import Flask, jsonify, render_template, request, send_file

from market_data import get_market_data
from smc_engine import analyze_smc
from ict_engine import analyze_ict
from technical_engine import analyze_technical
from risk_engine import analyze_risk
from decision_engine import analyze_decision
from binary_engine import analyze_binary
from advanced_smc_ict_engine import analyze_market_structure
from advanced_indicator_engine import analyze_indicators
from advanced_pattern_engine import analyze_patterns
from data_quality_engine import validate_market_data
from volatility_engine import analyze_forex_volatility


from visual_analysis_engine import analyze_visual_data
from chart_export_engine import export_chart
from screenshot_analyzer import prepare_screenshot_analysis
from backtesting_engine import backtest_forex, backtest_binary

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
    symbol = request.args.get("symbol", "EUR/USD").strip().upper()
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

    if not market.get("success"):
        return jsonify({
            "success": False,
            "error": market.get("error", "Market data unavailable")
        }), 400

    candles = market.get("candles", [])

    if len(candles) < 50:
        return jsonify({
            "success": False,
            "error": "At least 50 valid candles are required"
        }), 400

    try:
        smc = analyze_smc(candles)
        ict = analyze_ict(candles)
        technical = analyze_technical(candles)

        decision = analyze_decision(
            smc,
            ict,
            technical
        )

        final_signal = decision["signal"]
        confirmation = decision["confirmation"]

        risk = analyze_risk(
            candles,
            final_signal,
            confirmation
        )

        advanced_analysis = {
            "smc_ict": analyze_market_structure(candles),
            "indicators": analyze_indicators(candles),
            "patterns": analyze_patterns(candles),
            "data_quality": validate_market_data(candles, interval=timeframe),
            "volatility": analyze_forex_volatility(candles)
        }

        return jsonify({
            "success": True,
            "symbol": symbol,
            "timeframe": timeframe,

            "signal": final_signal,
            "confirmation": confirmation,

            "decision": decision,
            "risk": risk,

            "smc": smc,
            "ict": ict,
            "technical": technical,

            "latest_price": candles[-1]["close"],
            "candles_count": len(candles),

            "market_strength": decision["market_strength"],
            "directional_strength": decision["directional_strength"],

            "trade_setup": risk.get("trade_setup"),
            "advanced_analysis": advanced_analysis
        })

    except (ValueError, TypeError, KeyError) as error:
        app.logger.exception("Analysis calculation failed")

        return jsonify({
            "success": False,
            "error": "Analysis calculation failed",
            "details": str(error)
        }), 500



@app.route("/api/binary/analyze")
def analyze_binary_market():
    symbol = request.args.get("symbol", "EUR/USD").strip().upper()
    timeframe = request.args.get("timeframe", "1min").strip()
    try:
        expiry = int(request.args.get("expiry", "1"))
    except ValueError:
        return jsonify({"success": False, "signal": "WAIT", "error": "Invalid expiry"}), 400

    if expiry not in {1, 2, 3, 5, 10, 15}:
        return jsonify({"success": False, "signal": "WAIT", "error": "Expiry must be 1, 2, 3, 5, 10 or 15 minutes"}), 400
    market_type = request.args.get("market_type", "REGULAR").strip().upper()

    if market_type == "OTC" or "-OTC" in symbol:
        return jsonify({
            "success": False,
            "signal": "WAIT",
            "error": "OTC broker data is not connected. No signal generated."
        }), 400

    if timeframe not in {"1min", "5min", "15min"}:
        return jsonify({
            "success": False,
            "error": "Invalid Binary timeframe"
        }), 400

    try:
        market = get_market_data(
            symbol=symbol,
            interval=timeframe,
            outputsize=200,
            exclude_latest=True
        )

        if not market.get("success"):
            return jsonify({
                "success": False,
                "signal": "WAIT",
                "error": market.get("error", "Market data unavailable")
            }), 400

        candles = market.get("candles", [])

        if len(candles) < 50:
            return jsonify({
                "success": False,
                "signal": "WAIT",
                "error": "At least 50 valid candles are required"
            }), 400

        result = analyze_binary(candles, expiry=expiry, timeframe=timeframe)

        return jsonify({
            "success": True,
            "department": "BINARY",
            "symbol": symbol,
            "timeframe": timeframe,
            "data_source": "Twelve Data",
            "candles_count": len(candles),
            "latest_price": candles[-1]["close"],
            **result
        })

    except (ValueError, TypeError, KeyError) as error:
        app.logger.exception("Binary analysis failed")
        return jsonify({
            "success": False,
            "signal": "WAIT",
            "error": "Binary analysis calculation failed",
            "details": str(error)
        }), 500


@app.route("/api/status")
def status():
    return jsonify({
        "app": "RPC FOREX AI",
        "status": "online"
    })



@app.route("/api/visual/analyze")
def rpc_visual_analyze():
    symbol = request.args.get("symbol", "EUR/USD").strip().upper()
    timeframe = request.args.get("timeframe", "1min").strip()
    if timeframe not in {"1min", "5min", "15min", "1h"}:
        return jsonify({"success": False, "error": "Invalid timeframe"}), 400
    try:
        market = get_market_data(symbol=symbol, interval=timeframe, outputsize=200)
        if not market.get("success"):
            return jsonify({"success": False, "error": market.get("error", "Data unavailable")}), 400
        candles = market.get("candles", [])
        patterns = analyze_patterns(candles)
        visual = analyze_visual_data(candles, patterns=patterns)
        return jsonify({
            "success": visual.get("status") == "OK",
            "symbol": symbol,
            "timeframe": timeframe,
            "data_source": "Twelve Data",
            "visual_analysis": visual,
            "chart_export_url": f"/api/chart/export?symbol={symbol}&timeframe={timeframe}"
        })
    except Exception as error:
        app.logger.exception("Visual analysis failed")
        return jsonify({"success": False, "error": str(error)}), 500


@app.route("/api/chart/export")
def rpc_chart_export():
    symbol = request.args.get("symbol", "EUR/USD").strip().upper()
    timeframe = request.args.get("timeframe", "1min").strip()
    if timeframe not in {"1min", "5min", "15min", "1h"}:
        return jsonify({"success": False, "error": "Invalid timeframe"}), 400
    try:
        market = get_market_data(symbol=symbol, interval=timeframe, outputsize=200)
        if not market.get("success"):
            return jsonify({"success": False, "error": market.get("error", "Data unavailable")}), 400
        result = export_chart(
            market.get("candles", []),
            symbol=symbol,
            timeframe=timeframe,
            analysis={"signal": "WAIT", "risk_level": "UNASSESSED"}
        )
        if result.get("status") != "SUCCESS":
            return jsonify({"success": False, "error": result.get("error", "Chart export failed")}), 400
        return send_file(
            result["path"],
            mimetype="image/png",
            as_attachment=True,
            download_name=f"{symbol.replace('/', '-')}_{timeframe}_chart.png"
        )
    except Exception as error:
        app.logger.exception("Chart export failed")
        return jsonify({"success": False, "error": str(error)}), 500


@app.route("/api/screenshot/analyze", methods=["POST"])
def rpc_screenshot_analyze():
    uploaded = request.files.get("screenshot")
    if not uploaded:
        return jsonify({"success": False, "error": "Please select a chart image."}), 400
    result = prepare_screenshot_analysis(uploaded.read(), uploaded.filename or "chart.png")
    return jsonify({"success": result.get("status") == "READY_FOR_VISION", **result})


@app.route("/api/backtest")
def rpc_backtest():
    mode = request.args.get("mode", "forex").strip().lower()
    symbol = request.args.get("symbol", "EUR/USD").strip().upper()
    timeframe = request.args.get("timeframe", "1min").strip()
    if timeframe not in {"1min", "5min", "15min", "1h"}:
        return jsonify({"success": False, "error": "Invalid timeframe"}), 400
    if mode not in {"forex", "binary"}:
        return jsonify({"success": False, "error": "Mode must be forex or binary"}), 400
    if mode == "binary" and ("-OTC" in symbol or request.args.get("market_type", "REGULAR").upper() == "OTC"):
        return jsonify({"success": False, "error": "OTC backtesting is unavailable without genuine broker OTC candles."}), 400
    try:
        market = get_market_data(symbol=symbol, interval=timeframe, outputsize=500)
        if not market.get("success"):
            return jsonify({"success": False, "error": market.get("error", "Market data unavailable")}), 400
        candles = market.get("candles", [])
        if mode == "forex":
            def signal_function(history):
                smc_result = analyze_smc(history)
                ict_result = analyze_ict(history)
                technical_result = analyze_technical(history)
                decision_result = analyze_decision(smc_result, ict_result, technical_result)
                return decision_result.get("signal", "WAIT")
            result = backtest_forex(candles, signal_function)
        else:
            def signal_function(history):
                binary_result = analyze_binary(history, expiry=1, timeframe=timeframe)
                return binary_result.get("signal", "WAIT")
            result = backtest_binary(candles, signal_function, expiry_candles=1)
        return jsonify({
            "success": result.get("status") == "COMPLETED",
            "symbol": symbol,
            "timeframe": timeframe,
            "data_source": "Twelve Data REGULAR",
            "backtest": result
        })
    except Exception as error:
        app.logger.exception("Backtest failed")
        return jsonify({"success": False, "error": str(error)}), 500


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )

