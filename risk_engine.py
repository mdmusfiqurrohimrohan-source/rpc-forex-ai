
def calculate_atr(candles, period=14):
    if len(candles) < period + 1:
        return None

    true_ranges = []

    for i in range(1, len(candles)):
        current = candles[i]
        previous = candles[i - 1]

        high = float(current["high"])
        low = float(current["low"])
        previous_close = float(previous["close"])

        true_range = max(
            high - low,
            abs(high - previous_close),
            abs(low - previous_close)
        )

        true_ranges.append(true_range)

    return sum(true_ranges[-period:]) / period


def analyze_risk(candles, signal, confirmation):
    if not candles or len(candles) < 20:
        return {
            "risk": "HIGH RISK",
            "risk_score": 100,
            "reason": "Not enough market data",
            "volatility_percent": 0,
            "trade_setup": None
        }

    current_price = float(candles[-1]["close"])
    atr = calculate_atr(candles)

    if current_price <= 0 or atr is None:
        return {
            "risk": "HIGH RISK",
            "risk_score": 100,
            "reason": "Invalid price or insufficient ATR data",
            "volatility_percent": 0,
            "trade_setup": None
        }

    atr_percent = (atr / current_price) * 100

    recent = candles[-20:]
    highs = [float(c["high"]) for c in recent]
    lows = [float(c["low"]) for c in recent]

    reasons = []
    risk_score = 20

    if atr_percent > 0.5:
        risk_score += 35
        reasons.append("Very high ATR volatility")
    elif atr_percent > 0.25:
        risk_score += 20
        reasons.append("Elevated ATR volatility")
    elif atr_percent > 0.10:
        risk_score += 10
        reasons.append("Moderate market volatility")

    if confirmation < 50:
        risk_score += 30
        reasons.append("Weak confirmation")
    elif confirmation < 70:
        risk_score += 15
        reasons.append("Moderate confirmation")

    if signal == "WAIT":
        risk_score += 20
        reasons.append("No clear trading direction")

    if len(candles) < 50:
        risk_score += 10
        reasons.append("Limited candle history")

    risk_score = min(risk_score, 100)

    if risk_score <= 35:
        risk = "LOW RISK"
    elif risk_score <= 65:
        risk = "MEDIUM RISK"
    else:
        risk = "HIGH RISK"

    trade_setup = None

    if signal in ("BUY", "SELL"):
        entry = current_price
        stop_distance = atr * 1.5

        if signal == "BUY":
            swing_low = min(lows[-10:])
            stop_loss = min(
                entry - stop_distance,
                swing_low - atr * 0.1
            )
            risk_distance = entry - stop_loss

            tp1 = entry + risk_distance
            tp2 = entry + risk_distance * 2
            tp3 = entry + risk_distance * 3

        else:
            swing_high = max(highs[-10:])
            stop_loss = max(
                entry + stop_distance,
                swing_high + atr * 0.1
            )
            risk_distance = stop_loss - entry

            tp1 = entry - risk_distance
            tp2 = entry - risk_distance * 2
            tp3 = entry - risk_distance * 3

        trade_setup = {
            "direction": signal,
            "entry": round(entry, 6),
            "stop_loss": round(stop_loss, 6),
            "take_profit_1": round(tp1, 6),
            "take_profit_2": round(tp2, 6),
            "take_profit_3": round(tp3, 6),
            "risk_reward": "1:1 / 1:2 / 1:3",
            "atr": round(atr, 6),
            "stop_distance": round(risk_distance, 6)
        }

    return {
        "risk": risk,
        "risk_score": risk_score,
        "volatility_percent": round(atr_percent, 4),
        "atr": round(atr, 6),
        "reason": (
            "; ".join(reasons)
            if reasons else
            "Normal volatility and confirmation conditions"
        ),
        "risk_factors": reasons,
        "trade_setup": trade_setup
    }

